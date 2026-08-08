# Tagsmith

**A linter and A/B studio for [ElevenLabs v3](https://elevenlabs.io/v3) audio tags — ESLint for your voice scripts.**

Eleven v3 shapes delivery through inline *audio tags* like `[whispers]`, `[laughs]`, and `[curious]`. They're powerful but unforgiving: a misspelled tag gets read aloud, conflicting tags muddy the delivery, and over-tagging makes the model ignore them. There's a prose "best practices" page — but no tooling. Tagsmith is that tooling: it lints a v3 script as you type, explains each problem, offers one-click fixes, and lets you **A/B two tagged takes of the same line** and hear the difference.

![Tagsmith linting a v3 script](assets/hero.png)

> Runs fully offline in **mock mode** with no API key — the synthesizer is a deterministic, tag-aware tone generator, so the whole studio (and this screenshot) works with zero setup. Drop in an ElevenLabs key to synthesize real v3 audio.

## Why I built this

I wanted a developer tool on an ElevenLabs surface that didn't exist yet. v3 is their most expressive model and its audio-tag syntax is the part developers most often get wrong, but there's no linter, validator, or authoring aid for it anywhere. Tagsmith treats a voice script the way ESLint treats code: a rule engine with positions, severities, and fixes.

## Tech stack

- **Backend** — Python 3.11+, FastAPI, Pydantic. The lint engine is a dependency-free pure module.
- **Frontend** — React 18 + Vite, plain CSS (dark developer-tool theme), [WaveSurfer.js](https://wavesurfer.xyz/) for waveforms.
- **Audio** — ElevenLabs v3 text-to-speech (`eleven_v3`) via `httpx`, with a deterministic offline mock built on the Python stdlib (`wave`).
- **Tooling** — ruff + pytest, ESLint, GitHub Actions CI, single-image Docker build.

## Architecture

```
 React SPA ──HTTP──> FastAPI
  editor              /api/lint   -> lint engine (pure, tokenizer + rules)  -> findings + fixes
  problems panel      /api/tags   -> curated v3 tag dictionary
  A/B studio          /api/synth  -> Synth upstream ─┬─ ElevenLabsSynth (eleven_v3, real key)
                                                     └─ MockSynth (deterministic, tag-aware, offline)
```

Two design choices carry the project:

- **The lint engine is a pure function** (`backend/app/linter.py`) — no framework, no I/O. It tokenizes the script into tags with line/column spans, then runs independent rules that each emit findings with a severity and an optional text-replacement fix. That makes it exhaustively unit-testable, and the API, tests, and UI all exercise the exact same code path.
- **A single `Synth` interface with a real and a mock implementation.** The FastAPI route can't tell them apart, so the app is fully usable — and screenshottable, and CI-testable — with no API key. The mock doesn't just return silence: it *reads the audio tags* and modulates the waveform (whisper → quieter, excited → higher pitch, `[pause]` → silence, `[laughs]` → warble), so the A/B panel still demonstrates that tags change the delivery.

## Lint rules

| Rule | Severity | What it catches |
|------|----------|-----------------|
| `unknown-tag` | error | Tag not in the v3 dictionary; suggests the nearest match via edit distance (`[laughts]` → `[laughs]`) |
| `empty-tag` | error | `[]` — no directive, read as literal text |
| `unclosed-bracket` | error | A `[` with no closing `]` on the line |
| `uppercase-tag` | warning | Tags are case-sensitive and should be lowercase (`[WHISPERS]` → `[whispers]`) |
| `conflicting-tags` | warning | Two tags pulling opposite ways on one line (volume/valence/pace/energy), e.g. `[whispers]` + `[shouts]` |
| `tag-density` | warning | More than 3 tags on a line — over-tagging dilutes each one |
| `trailing-tag` | info | A tag at the end of a line with no text after it shapes nothing |

## Key features

- **Live linting** with squiggle underlines in the editor, color-coded by severity, and a ranked Problems panel.
- **One-click fixes** for the rules that have a safe replacement (unknown-tag suggestion, lowercase, empty-tag removal).
- **A/B studio** — synthesize two tagged variants of a line side by side and compare the waveforms and playback.

![A/B studio comparing two takes](assets/studio.png)

- **Tag palette** — the curated v3 dictionary, grouped by category, click to insert.
- **No key required** — deterministic offline mock synth for local dev, demos, and hermetic CI.

## Run it

Two terminals for local dev:

```bash
# backend (mock mode — no API key needed)
cd backend
python -m venv .venv && . .venv/Scripts/activate   # or source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

```bash
# frontend
cd frontend
npm install
npm run dev
```

Open the Vite URL (default `http://localhost:5173`). To synthesize **real** v3 audio, copy `backend/.env.example` to `backend/.env` and set `TAGSMITH_ELEVENLABS_API_KEY`.

Or run the whole thing as one container:

```bash
docker compose up --build   # serves the SPA + API on http://127.0.0.1:8150
```

## Tests

```bash
cd backend && pytest -q        # lint-engine + API + mock-synth tests
cd frontend && npm run lint && npm run build
```

## License

MIT
