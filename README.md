# Game Music Generator

Generates 30-second instrumental, genre/theme-based background music for game
scenes using **Google Lyria 3** (`lyria-3-clip-preview`) behind a FastAPI backend
and a React (Vite) frontend. Pick a themed preset, type a free-form scene, or
engineer a track from genre + instruments + mood — Lyria composes a matching
30-second loop.

## Architecture

```
React (Vite) ── POST /generate ──▶ FastAPI ──background task──▶ Lyria 3 (Gemini API)
                 │                          │
                 │     polls status           ▼ saves audio + logs paid call
                 ▼                          │
             GET /status/{id} ◀── done ─────┘
                 └──▶ GET /result/{id} ──▶ <audio> player
```

Jobs are held in an in-memory dict — no database. Generated files land in
`backend/runs/`.

## Layout

```
backend/
├── main.py          # FastAPI app: /generate, /status/{id}, /result/{id}, SPA mount
├── lyria.py         # Lyria 3 call (base64 decode, mock mode) + API client
├── presets.py       # 5 themed prompt templates + build_prompt()
├── tests/           # mock-based pytest suite (never touches the real API)
├── verify_live.py   # one-shot real API call to prove billing (costs $0.04)
├── requirements.txt
└── runs/            # generated audio + call_log.jsonl (spend tracker)
```
frontend/
├── src/             # App.jsx (3 input modes), useGeneration poll hook, CSS
└── vite.config.js   # dev proxy /generate | /status | /result -> :8000

## Requirements

- Python 3.12+ (tested with 3.12)
- Node 20+ / npm (tested with Node 24)

## Setup

1. Backend

   ```powershell
   cd backend
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. API key — copy your key into `backend/.env` (it is auto-loaded by
   `python-dotenv`; do **not** commit it):

   ```
   GEMINI_API_KEY=AIza...
   ```

   Optional hard guardrails in [Google AI Studio](https://aistudio.google.com):
   set a $4 spend cap and a $2 alert on the API key. Every paid call is logged
   in `backend/runs/call_log.jsonl` so you can always compute spend:
   `(Get-Content runs/call_log.jsonl | Measure-Object -Line).Lines` × $0.04.

3. Frontend

   ```powershell
   cd frontend
   npm install
   ```

## Running

**One-command demo** (production build, single process): build the frontend once,
then start just the backend — it serves the React app at `:8000`.

```powershell
cd frontend
npm run build                 # produces frontend/dist once (or after UI changes)
cd ..\backend
.venv\Scripts\python.exe -m uvicorn main:app --port 8000
```

Open http://localhost:8000.

**Development workflow** (hot reload: two processes):

```powershell
# terminal 1
cd backend
.venv\Scripts\python.exe -m uvicorn main:app --port 8000 --reload
```

```powershell
# terminal 2
cd frontend
npm run dev      # proxies /generate, /status, /result to :8000
```

Open http://localhost:5173. Pick a preset, describe a scene, or use the Composer
(genre + instruments + mood), press **COMPOSE TRACK**, and wait ~30 s for the
audio player.

## Mock mode (zero spend)

If `GEMINI_API_KEY` is not set — or you export `MOCK=1` — the backend never
touches the network: `generate_track` returns a small generated WAV tone and no
call is appended to `call_log.jsonl`. This is the safe way to develop and
demonstrate without credits. All automated checks must run in mock mode.

## One-time live verification

`verify_live.py` performs the first real generation (exactly **$0.04**), writes
`runs/verify_live.mp3`, logs the call, then you confirm the charge appears in
the AI Studio billing page:

```powershell
cd backend
.venv\Scripts\python.exe verify_live.py
```

It refuses to run while mock mode is active, so it cannot be started by accident
without a key.

## API

`POST /generate` accepts one of three input modes in the JSON body
(priority: `prompt` → builder → `preset`):

- `{"preset": "fantasy_battle"}` — one of the 5 shipped themes.
- `{"prompt": "a calm beach resort bossa nova"}` — free-form scene (≤ 1000 chars).
- `{"genre": "boss fight metal", "instruments": ["guitar", "drums"], "mood": "fierce"}`
  — Composer mode (≤ 8 instruments, each ≤ 40 chars; `mood` ≤ 200 chars,
  optional).

Returns `{"job_id": "..."}`. Then:

- `GET /status/{job_id}` — `{"state": "queued|generating|done|error"}`.
- `GET /result/{job_id}` — the audio file (MP3 for live, WAV in mock mode).

## Tests

Mock-based pytest suite (`backend/tests/test_api.py`) — forces `MOCK=1` before
importing the app, so running it never costs credits. It covers all three input
modes, validation errors, call-log gating, and the SPA mount.

```powershell
cd backend
.venv\Scripts\python.exe -m pytest tests -q
```

## Notes

- **SDK version:** the Gemini API retired the pre-2.0 `interactions` schema in
  2026, so `google-genai==2.17.0` is pinned (older 1.75 in earlier drafts now
  gets a 400). See `runs/call_log.jsonl`—it only logs *real, paid* generations.
- **No seed:** Lyria is non-deterministic; reuse the same prompt and you get a
  different take. For reproducible demo audio, cache the best take per theme and
  rebuild only on demand.
- Requests/demos that don’t need live generation use mock mode so you never
  spend accidentally. Leave `response_modalities=["audio"]` in the request; the
  response returns audio as base64 text, which `lyria.py` decodes before saving.