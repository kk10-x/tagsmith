"""Deterministic offline stand-in for Eleven v3 synthesis.

The mock renders a short, tag-aware WAV so the studio is fully usable with no
API key: it does not reproduce speech, but it *does* read the audio tags and
modulate the waveform the way v3 would modulate delivery — whispering drops the
amplitude, shouting/excitement raises pitch, [pause] inserts silence, [laughs]
adds a warble. That makes the A/B panel demonstrate the whole point of the tool
(tags change the delivery) while staying fully offline and deterministic: the
same text always yields the same audio, which also keeps CI hermetic.
"""

from __future__ import annotations

import hashlib
import io
import math
import re
import struct
import wave

_SAMPLE_RATE = 22050
_TAG_RE = re.compile(r"\[([^\[\]]*)\]")

# tag -> (freq multiplier, amplitude multiplier, duration multiplier)
_MODIFIERS: dict[str, tuple[float, float, float]] = {
    "whispers": (1.0, 0.30, 1.0),
    "whispering": (1.0, 0.30, 1.0),
    "muttering": (0.95, 0.40, 1.0),
    "shouts": (1.18, 1.0, 0.9),
    "shouting": (1.18, 1.0, 0.9),
    "yelling": (1.20, 1.0, 0.9),
    "excited": (1.15, 0.95, 0.95),
    "happy": (1.10, 0.9, 1.0),
    "elated": (1.18, 0.95, 0.95),
    "cheerful": (1.08, 0.9, 1.0),
    "sad": (0.85, 0.7, 1.15),
    "sorrowful": (0.82, 0.65, 1.2),
    "crying": (0.80, 0.7, 1.2),
    "tired": (0.88, 0.65, 1.2),
    "calm": (0.95, 0.75, 1.1),
    "angry": (1.12, 1.0, 0.95),
    "slowly": (1.0, 0.85, 1.5),
    "drawn out": (1.0, 0.85, 1.6),
    "rushed": (1.0, 0.9, 0.65),
}
# Tags that inject a beat of silence where they appear.
_PAUSE_TAGS = {"pause", "short pause", "long pause"}
# Tags that add a laughing warble to the whole line.
_LAUGH_TAGS = {"laughs", "laughs harder", "starts laughing", "giggles", "chuckles"}


def _seeded_base_freq(text: str) -> float:
    """Stable base pitch in ~180-260 Hz derived from the text."""
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return 180.0 + (digest[0] / 255.0) * 80.0


def _apply_modifiers(tags: list[str]) -> tuple[float, float, float, bool]:
    freq_mul = amp_mul = dur_mul = 1.0
    laugh = False
    for tag in tags:
        if tag in _LAUGH_TAGS:
            laugh = True
        f, a, d = _MODIFIERS.get(tag, (1.0, 1.0, 1.0))
        freq_mul *= f
        amp_mul *= a
        dur_mul *= d
    return freq_mul, amp_mul, dur_mul, laugh


def _tone(
    samples: list[float], freq: float, amp: float, seconds: float, laugh: bool
) -> None:
    n = int(_SAMPLE_RATE * seconds)
    for i in range(n):
        t = i / _SAMPLE_RATE
        # Gentle vibrato so it reads as prosody, not a flat beep.
        vibrato = 1.0 + 0.02 * math.sin(2 * math.pi * 5.5 * t)
        value = math.sin(2 * math.pi * freq * vibrato * t)
        if laugh:
            # "ha-ha-ha" amplitude chop.
            value *= 0.5 + 0.5 * (math.sin(2 * math.pi * 7.0 * t) > 0)
        # Per-tone attack/decay envelope to avoid clicks.
        env = min(1.0, i / (0.01 * _SAMPLE_RATE), (n - i) / (0.01 * _SAMPLE_RATE))
        samples.append(value * amp * env)


def _render(text: str) -> bytes:
    tags = [m.group(1).strip().lower() for m in _TAG_RE.finditer(text)]
    spoken = _TAG_RE.sub(" ", text)
    words = [w for w in re.split(r"\s+", spoken) if w]

    base_freq = _seeded_base_freq(text)
    freq_mul, amp_mul, dur_mul, laugh = _apply_modifiers(tags)
    base_freq *= freq_mul
    amp = max(0.05, min(1.0, 0.6 * amp_mul))

    samples: list[float] = []
    if _PAUSE_TAGS & set(tags):
        _tone(samples, 0.0, 0.0, 0.35, False)  # leading silence for [pause]
    # One short tone per word, pitch wandering a little for a spoken cadence.
    for idx, _word in enumerate(words[:24] or ["_"]):
        wobble = 1.0 + 0.06 * math.sin(idx * 1.3)
        _tone(samples, base_freq * wobble, amp, 0.16 * dur_mul, laugh)
        _tone(samples, 0.0, 0.0, 0.05, False)  # inter-word gap

    frames = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)) for s in samples)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(_SAMPLE_RATE)
        wav.writeframes(frames)
    return buf.getvalue()


class MockSynth:
    live = False

    async def synthesize(self, text: str, voice_id: str | None = None) -> tuple[bytes, str]:
        return _render(text), "audio/wav"
