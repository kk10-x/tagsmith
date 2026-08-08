"""v3 text-to-speech upstreams (real + mock)."""

from .base import Synth
from .elevenlabs import ElevenLabsSynth
from .mock import MockSynth

__all__ = ["Synth", "ElevenLabsSynth", "MockSynth"]
