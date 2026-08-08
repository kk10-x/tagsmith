"""Runtime configuration, loaded from environment / .env."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="TAGSMITH_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Upstream Eleven v3 text-to-speech.
    elevenlabs_api_key: str = ""
    elevenlabs_base_url: str = "https://api.elevenlabs.io"
    model_id: str = "eleven_v3"
    default_voice_id: str = "21m00Tcm4TlvDq8ikWAM"  # public "Rachel" voice

    # When true the app never contacts ElevenLabs — it synthesizes a
    # deterministic offline waveform instead. Lets the whole studio run (and
    # screenshot) with no API key, and keeps CI hermetic.
    mock: bool = False

    # Dev CORS origins for the Vite frontend.
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Directory of a built frontend to serve (populated in the container image).
    # Empty / missing -> API-only, which is how local dev + tests run.
    static_dir: str = "static"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def use_mock(self) -> bool:
        """Mock when explicitly forced or when no API key is configured."""
        return self.mock or not self.elevenlabs_api_key

    @property
    def live_enabled(self) -> bool:
        return bool(self.elevenlabs_api_key) and not self.mock


settings = Settings()
