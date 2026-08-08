"""Curated dictionary of Eleven v3 audio tags.

Audio tags are inline stage directions in square brackets (``[whispers]``,
``[laughs]``, ``[curious]``) that shape v3's delivery at the line level. There
is no machine-readable spec for them, so this dictionary is hand-curated from
the ElevenLabs v3 prompting guide and grouped by function. It is the single
source of truth for both the linter (what counts as a *known* tag) and the
frontend palette.

Tags are matched case-insensitively but are canonically lowercase — v3 expects
lowercase tags, and the linter flags uppercase variants against these entries.
"""

from __future__ import annotations

# category -> ordered list of canonical (lowercase) tags.
TAG_CATEGORIES: dict[str, list[str]] = {
    "emotion": [
        "happy",
        "cheerful",
        "excited",
        "curious",
        "sarcastic",
        "mischievously",
        "nervous",
        "anxious",
        "angry",
        "annoyed",
        "sad",
        "sorrowful",
        "regretful",
        "calm",
        "tired",
        "bored",
        "confused",
        "surprised",
        "elated",
    ],
    "reaction": [
        "laughs",
        "laughs harder",
        "starts laughing",
        "chuckles",
        "giggles",
        "sighs",
        "exhales",
        "gasps",
        "gulps",
        "groans",
        "sniffs",
        "clears throat",
        "crying",
        "sobbing",
        "snorts",
        "yawns",
    ],
    "delivery": [
        "whispers",
        "whispering",
        "shouts",
        "shouting",
        "yelling",
        "pause",
        "long pause",
        "short pause",
        "rushed",
        "slowly",
        "drawn out",
        "deadpan",
        "dramatically",
        "singing",
        "stammers",
        "stuttering",
        "muttering",
    ],
    "sfx": [
        "applause",
        "clapping",
        "gunshot",
        "explosion",
        "footsteps",
        "door slams",
        "thunder",
        "wind",
        "static",
    ],
}

# Flat set of every known canonical tag, lowercase.
KNOWN_TAGS: frozenset[str] = frozenset(
    tag for tags in TAG_CATEGORIES.values() for tag in tags
)

# Reverse lookup: tag -> category.
TAG_CATEGORY: dict[str, str] = {
    tag: category for category, tags in TAG_CATEGORIES.items() for tag in tags
}

# Mutually-antagonistic tag groups. Two tags drawn from *different* members of
# the same axis on one line pull the delivery in opposite directions, which v3
# tends to average into something muddy. The linter flags such pairs.
CONFLICT_AXES: dict[str, list[set[str]]] = {
    "volume": [
        {"whispers", "whispering", "muttering"},
        {"shouts", "shouting", "yelling"},
    ],
    "valence": [
        {"happy", "cheerful", "excited", "elated", "laughs", "giggles", "chuckles"},
        {"sad", "sorrowful", "regretful", "crying", "sobbing"},
    ],
    "pace": [
        {"rushed"},
        {"slowly", "drawn out", "long pause"},
    ],
    "energy": [
        {"calm", "deadpan", "bored", "tired"},
        {"angry", "excited", "dramatically", "elated"},
    ],
}
