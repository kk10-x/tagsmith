"""FastAPI entrypoint: health, config, tag dictionary, lint, and synth."""

from __future__ import annotations

import os

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import __version__
from .config import settings
from .linter import lint
from .samples import SAMPLE_SCRIPT
from .schemas import LintRequest, SynthRequest
from .tags import TAG_CATEGORIES
from .upstream import ElevenLabsSynth, MockSynth

app = FastAPI(
    title="tagsmith",
    version=__version__,
    summary="Linter and prompt studio for ElevenLabs v3 audio tags",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _make_synth():
    """Pick the real client or the offline mock based on runtime config."""
    return MockSynth() if settings.use_mock else ElevenLabsSynth()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.get("/api/config")
def config() -> dict:
    """Non-secret config the frontend needs to render sensible defaults."""
    return {
        "live_enabled": settings.live_enabled,
        "mock": settings.use_mock,
        "model_id": settings.model_id,
        "default_voice_id": settings.default_voice_id,
        "sample_script": SAMPLE_SCRIPT,
    }


@app.get("/api/tags")
def tags() -> dict:
    """The curated v3 tag dictionary, grouped by category (powers the palette)."""
    return {"categories": TAG_CATEGORIES}


@app.post("/api/lint")
def lint_script(req: LintRequest) -> dict:
    return lint(req.script).to_dict()


@app.post("/api/synth")
async def synth(req: SynthRequest) -> Response:
    audio, media_type = await _make_synth().synthesize(req.text, req.voice_id)
    headers = {"X-Tagsmith-Live": "false" if settings.use_mock else "true"}
    if req.variant:
        headers["X-Tagsmith-Variant"] = req.variant
    return Response(content=audio, media_type=media_type, headers=headers)


# Serve the built SPA when present (container image). Mounted last so the API
# routes above always win; html=True serves index.html at the mount root.
# Absent in local dev / tests, where the app is API-only.
if os.path.isdir(settings.static_dir):
    app.mount("/", StaticFiles(directory=settings.static_dir, html=True), name="spa")
