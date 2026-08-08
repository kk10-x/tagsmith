"""Unit tests for the lint engine — the core of the tool."""

from __future__ import annotations

from app.linter import lint


def _rules(script: str) -> list[str]:
    return [f.rule for f in lint(script).findings]


def test_clean_line_has_no_findings():
    res = lint("[whispers] a quiet little secret to share")
    assert res.findings == []
    assert res.stats["tags"] == 1
    assert res.stats["known_tags"] == 1


def test_unknown_tag_flagged_with_suggestion():
    res = lint("[laughts] that is a typo")
    unknown = [f for f in res.findings if f.rule == "unknown-tag"]
    assert len(unknown) == 1
    # Close enough to "laughs" to suggest it.
    assert unknown[0].fix == "[laughs]"
    assert "laughs" in (unknown[0].suggestion or "")


def test_unknown_tag_without_close_match_has_no_fix():
    res = lint("[xyzzy] nothing like this exists")
    unknown = [f for f in res.findings if f.rule == "unknown-tag"]
    assert len(unknown) == 1
    assert unknown[0].fix is None


def test_uppercase_tag_flagged_and_fixable():
    res = lint("[WHISPERS] too loud a tag")
    upper = [f for f in res.findings if f.rule == "uppercase-tag"]
    assert len(upper) == 1
    assert upper[0].fix == "[whispers]"


def test_empty_and_unclosed_brackets():
    assert "empty-tag" in _rules("[] hello there")
    assert "unclosed-bracket" in _rules("[whispers oops no closing bracket")


def test_conflicting_volume_tags():
    rules = _rules("[whispers] so quiet and then [shouts] SO LOUD")
    assert "conflicting-tags" in rules


def test_conflicting_valence_tags():
    assert "conflicting-tags" in _rules("[happy] I'm thrilled [sad] and devastated")


def test_no_conflict_for_same_pole():
    # Two tags from the *same* side of an axis should not conflict.
    assert "conflicting-tags" not in _rules("[happy] and [cheerful] all good news")


def test_tag_density():
    rules = _rules("[happy] [excited] [dramatically] [slowly] way too many here")
    assert "tag-density" in rules


def test_trailing_tag():
    res = lint("The scene finally ends here. [sighs]")
    trailing = [f for f in res.findings if f.rule == "trailing-tag"]
    assert len(trailing) == 1


def test_standalone_sfx_line_is_not_trailing():
    # A line that is only a tag is a standalone directive (e.g. a sound effect),
    # not a trailing tag — it should not be flagged.
    res = lint("[applause]")
    assert [f for f in res.findings if f.rule == "trailing-tag"] == []


def test_positions_point_at_the_tag():
    # "[WHISPERS]" starts at column 0.
    res = lint("[WHISPERS] hello")
    upper = next(f for f in res.findings if f.rule == "uppercase-tag")
    assert upper.line == 1
    assert upper.col_start == 0
    assert upper.col_end == len("[WHISPERS]")


def test_stats_counts():
    res = lint("[happy] one\n[laughts] two\n[] three")
    stats = res.stats
    assert stats["lines"] == 3
    assert stats["errors"] >= 2  # unknown-tag + empty-tag
    assert "emotion" in stats["categories"]
