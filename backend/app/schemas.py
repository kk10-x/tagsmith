"""Pydantic models for the HTTP API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class LintRequest(BaseModel):
    script: str = Field(default="", description="The v3 script to lint.")


class SynthRequest(BaseModel):
    """One line to synthesize. A/B compare simply issues two of these."""

    text: str = Field(min_length=1, max_length=1000)
    voice_id: str | None = None
    variant: str | None = None  # optional label, echoed back for the UI
