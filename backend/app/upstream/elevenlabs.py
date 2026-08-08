"""Real Eleven v3 text-to-speech client.

Calls the ElevenLabs REST TTS endpoint with the API key held server-side (never
exposed to the browser) and returns the audio bytes verbatim. v3 is selected
via ``model_id``; the inline audio tags travel in the text unchanged — the
whole point of the tool is authoring that text well.
"""

from __future__ import annotations

import httpx

from ..config import settings


class ElevenLabsSynth:
    live = True

    async def synthesize(self, text: str, voice_id: str | None = None) -> tuple[bytes, str]:
        if not settings.elevenlabs_api_key:
            raise RuntimeError("TAGSMITH_ELEVENLABS_API_KEY is not set")
        vid = voice_id or settings.default_voice_id
        url = f"{settings.elevenlabs_base_url}/v1/text-to-speech/{vid}"
        payload = {
            "text": text,
            "model_id": settings.model_id,
            "output_format": "mp3_44100_128",
        }
        headers = {
            "xi-api-key": settings.elevenlabs_api_key,
            "accept": "audio/mpeg",
            "content-type": "application/json",
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            return resp.content, "audio/mpeg"
