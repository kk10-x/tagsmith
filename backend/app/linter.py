"""The lint engine: tokenize a v3 script, then run rules over it.

This is a pure module — no I/O, no framework — so it is trivially unit-testable
and is the same code path the API and the tests exercise. Findings carry
1-based line / 0-based column spans so the frontend can underline the exact
offending characters, plus an optional ``fix`` (a straight text replacement for
the flagged span) that powers one-click fixes in the UI.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from .tags import CONFLICT_AXES, KNOWN_TAGS, TAG_CATEGORY

# A bracketed tag: an opening "[", everything up to the next "]". Kept loose on
# purpose so we can lint the *contents* (empty, uppercase, unknown) rather than
# only matching well-formed tags.
_TAG_RE = re.compile(r"\[([^\[\]]*)\]")
# An unclosed "[" — a bracket with no "]" before end-of-line.
_UNCLOSED_RE = re.compile(r"\[[^\]\n]*$")
_SENTENCE_END = frozenset(".!?")

# Over-tagging threshold: more tags than this on one line and v3's delivery
# starts to blur. Matches the "use tags sparingly" guidance.
MAX_TAGS_PER_LINE = 3


@dataclass(frozen=True)
class Tag:
    """One bracketed tag occurrence, located in the source."""

    raw: str  # contents between the brackets, verbatim
    line: int  # 1-based
    col_start: int  # 0-based, at the "["
    col_end: int  # 0-based, just past the "]"

    @property
    def normalized(self) -> str:
        return self.raw.strip().lower()


@dataclass
class Finding:
    rule: str
    severity: str  # "error" | "warning" | "info"
    message: str
    line: int
    col_start: int
    col_end: int
    suggestion: str | None = None  # human-readable hint
    fix: str | None = None  # replacement text for [col_start, col_end)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class LintResult:
    findings: list[Finding] = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "findings": [f.to_dict() for f in self.findings],
            "stats": self.stats,
        }


def _levenshtein(a: str, b: str) -> int:
    """Classic edit distance, used for 'did you mean' suggestions."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(
                min(
                    prev[j] + 1,
                    cur[j - 1] + 1,
                    prev[j - 1] + (ca != cb),
                )
            )
        prev = cur
    return prev[-1]


def _nearest_known(tag: str) -> str | None:
    """Closest known tag within a small edit distance, or None."""
    best: str | None = None
    best_dist = 3  # only suggest for genuinely close typos
    for known in KNOWN_TAGS:
        dist = _levenshtein(tag, known)
        if dist < best_dist:
            best, best_dist = known, dist
    return best


def _tokenize(script: str) -> list[Tag]:
    tags: list[Tag] = []
    for lineno, raw_line in enumerate(script.splitlines(), start=1):
        for m in _TAG_RE.finditer(raw_line):
            tags.append(
                Tag(
                    raw=m.group(1),
                    line=lineno,
                    col_start=m.start(),
                    col_end=m.end(),
                )
            )
    return tags


# --- individual rules --------------------------------------------------------
# Each rule appends Finding objects. Rules are intentionally small and
# independent so the set is easy to extend.


def _rule_bracket_hygiene(script: str, findings: list[Finding]) -> None:
    """empty-tag + unclosed-bracket: structural problems with the brackets."""
    for lineno, raw_line in enumerate(script.splitlines(), start=1):
        for m in _TAG_RE.finditer(raw_line):
            if m.group(1).strip() == "":
                findings.append(
                    Finding(
                        rule="empty-tag",
                        severity="error",
                        message="Empty tag — '[]' has no directive and is read as literal text.",
                        line=lineno,
                        col_start=m.start(),
                        col_end=m.end(),
                        fix="",
                    )
                )
        unclosed = _UNCLOSED_RE.search(raw_line)
        if unclosed:
            findings.append(
                Finding(
                    rule="unclosed-bracket",
                    severity="error",
                    message="Unclosed '[' — v3 speaks the bracket and what follows literally.",
                    line=lineno,
                    col_start=unclosed.start(),
                    col_end=len(raw_line),
                )
            )


def _rule_tag_content(tags: list[Tag], findings: list[Finding]) -> None:
    """uppercase-tag + unknown-tag: lint the contents of each well-formed tag."""
    for tag in tags:
        norm = tag.normalized
        if norm == "":
            continue  # handled by bracket-hygiene
        # Uppercase: v3 expects lowercase tags.
        stripped = tag.raw.strip()
        if stripped != norm and stripped.lower() == norm:
            findings.append(
                Finding(
                    rule="uppercase-tag",
                    severity="warning",
                    message=f"Tag '[{stripped}]' should be lowercase; v3 tags are case-sensitive.",
                    line=tag.line,
                    col_start=tag.col_start,
                    col_end=tag.col_end,
                    suggestion=f"[{norm}]",
                    fix=f"[{norm}]",
                )
            )
        # Unknown: not in the curated dictionary.
        if norm not in KNOWN_TAGS:
            near = _nearest_known(norm)
            msg = f"Unknown tag '[{norm}]' — not a recognized v3 audio tag; may be read aloud."
            findings.append(
                Finding(
                    rule="unknown-tag",
                    severity="error",
                    message=msg,
                    line=tag.line,
                    col_start=tag.col_start,
                    col_end=tag.col_end,
                    suggestion=(f"Did you mean [{near}]?" if near else None),
                    fix=(f"[{near}]" if near else None),
                )
            )


def _rule_conflicts(tags: list[Tag], findings: list[Finding]) -> None:
    """conflicting-tags: opposing directions on the same line blur delivery."""
    by_line: dict[int, list[Tag]] = {}
    for tag in tags:
        if tag.normalized in KNOWN_TAGS:
            by_line.setdefault(tag.line, []).append(tag)

    for line_tags in by_line.values():
        norms = {t.normalized for t in line_tags}
        for axis, poles in CONFLICT_AXES.items():
            hit = [pole for pole in poles if norms & pole]
            if len(hit) >= 2:
                # Report on the last tag of the line so the marker sits at the
                # point the conflict becomes unavoidable.
                anchor = line_tags[-1]
                a = sorted(norms & hit[0])[0]
                b = sorted(norms & hit[1])[0]
                findings.append(
                    Finding(
                        rule="conflicting-tags",
                        severity="warning",
                        message=(
                            f"Conflicting {axis} tags on one line: "
                            f"[{a}] vs [{b}] pull the delivery in opposite directions."
                        ),
                        line=anchor.line,
                        col_start=anchor.col_start,
                        col_end=anchor.col_end,
                    )
                )


def _rule_density(tags: list[Tag], findings: list[Finding]) -> None:
    """tag-density: too many tags on one line dilutes each one."""
    by_line: dict[int, list[Tag]] = {}
    for tag in tags:
        by_line.setdefault(tag.line, []).append(tag)
    for line_tags in by_line.values():
        if len(line_tags) > MAX_TAGS_PER_LINE:
            anchor = line_tags[-1]
            findings.append(
                Finding(
                    rule="tag-density",
                    severity="warning",
                    message=(
                        f"{len(line_tags)} tags on one line (max recommended "
                        f"{MAX_TAGS_PER_LINE}). Over-tagging makes v3 ignore or average them."
                    ),
                    line=anchor.line,
                    col_start=anchor.col_start,
                    col_end=anchor.col_end,
                )
            )


def _rule_trailing(script: str, tags: list[Tag], findings: list[Finding]) -> None:
    """trailing-tag: a tag after the last words modifies nothing."""
    lines = script.splitlines()
    by_line: dict[int, list[Tag]] = {}
    for tag in tags:
        by_line.setdefault(tag.line, []).append(tag)
    for lineno, line_tags in by_line.items():
        raw_line = lines[lineno - 1]
        # A line that is *only* tags (no spoken words) is a standalone directive
        # — e.g. "[applause]" or "[gunshot]" triggering a sound effect — not a
        # trailing tag. Skip it so those legitimate lines aren't flagged.
        if not any(ch.isalnum() for ch in _TAG_RE.sub(" ", raw_line)):
            continue
        last = max(line_tags, key=lambda t: t.col_end)
        trailing = raw_line[last.col_end :].strip()
        # A tag is "trailing" if nothing but whitespace / terminal punctuation
        # follows it — there is no speech left for it to shape.
        if trailing == "" or all(ch in _SENTENCE_END for ch in trailing):
            if last.normalized in KNOWN_TAGS:
                findings.append(
                    Finding(
                        rule="trailing-tag",
                        severity="info",
                        message=(
                            f"[{last.normalized}] sits at the end of the line with no text after "
                            "it — it shapes nothing. Move it before the words it should affect."
                        ),
                        line=last.line,
                        col_start=last.col_start,
                        col_end=last.col_end,
                    )
                )


def lint(script: str) -> LintResult:
    """Run every rule over ``script`` and return findings + summary stats."""
    tags = _tokenize(script)
    findings: list[Finding] = []

    _rule_bracket_hygiene(script, findings)
    _rule_tag_content(tags, findings)
    _rule_conflicts(tags, findings)
    _rule_density(tags, findings)
    _rule_trailing(script, tags, findings)

    # Stable ordering: by position, then rule name.
    findings.sort(key=lambda f: (f.line, f.col_start, f.rule))

    known = sum(1 for t in tags if t.normalized in KNOWN_TAGS)
    stats = {
        "lines": len(script.splitlines()),
        "tags": len(tags),
        "known_tags": known,
        "unknown_tags": len(tags) - known,
        "errors": sum(1 for f in findings if f.severity == "error"),
        "warnings": sum(1 for f in findings if f.severity == "warning"),
        "info": sum(1 for f in findings if f.severity == "info"),
        "categories": sorted(
            {TAG_CATEGORY[t.normalized] for t in tags if t.normalized in TAG_CATEGORY}
        ),
    }
    return LintResult(findings=findings, stats=stats)
