"""Common interface for a v3 text-to-speech upstream.

The real ElevenLabs client and the offline mock expose the same surface and
both return ``(audio_bytes, media_type)``. That keeps a single synthesis path
in the API — the route can't tell the two apart, which is what makes the mock a
faithful stand-in and lets the whole app run with no API key.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class Synth(Protocol):
    #: False for the mock; surfaced to the client so the UI can badge "demo".
    live: bool

    async def synthesize(self, text: str, voice_id: str | None = None) -> tuple[bytes, str]:
        """Render ``text`` to audio, returning (bytes, media_type)."""
        ...
