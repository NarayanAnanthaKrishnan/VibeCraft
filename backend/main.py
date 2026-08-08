"""FastAPI app for the Game Music Generator.

Exposes an async job API: POST /generate starts a generation, the client polls
GET /status/{job_id} until it is ``done``, then fetches GET /result/{job_id}.
Every real generation call is appended to ``runs/call_log.jsonl`` so spend can
be tracked (line count * $0.04).
"""
import datetime
import json
import os
import uuid

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from lyria import USE_MOCK, generate_track
from presets import THEME_PRESETS, build_prompt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RUNS_DIR = os.path.join(BASE_DIR, "runs")
CALL_LOG = os.path.join(RUNS_DIR, "call_log.jsonl")
os.makedirs(RUNS_DIR, exist_ok=True)

app = FastAPI(title="Game Music Generator")
jobs: dict[str, dict] = {}


class GenerateRequest(BaseModel):
    preset: str | None = None
    prompt: str | None = None
    genre: str | None = None
    instruments: list[str] | None = None
    mood: str | None = None


def log_call(job_id: str, preset: str, prompt: str) -> None:
    entry = {
        "job_id": job_id,
        "preset": preset,
        "prompt": prompt,
        "time": datetime.datetime.utcnow().isoformat(),
    }
    with open(CALL_LOG, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")


def run_job(job_id: str, preset: str, prompt: str) -> None:
    jobs[job_id] = {"state": "generating"}
    try:
        # Only real API calls count toward spend; mock runs never log.
        if not USE_MOCK:
            log_call(job_id, preset, prompt)
        audio, ext = generate_track(prompt)
        filename = f"{job_id}.{ext}"
        path = os.path.join(RUNS_DIR, filename)
        with open(path, "wb") as fh:
            fh.write(audio)
        jobs[job_id] = {"state": "done", "path": path}
    except Exception as exc:  # pragma: no cover - surfaced to the client
        jobs[job_id] = {"state": "error", "error": str(exc)}


MAX_PROMPT_LENGTH = 1000
MAX_GENRE_LENGTH = 100
MAX_MOOD_LENGTH = 200
MAX_ITEM_LENGTH = 40
MAX_INSTRUMENTS = 8


def _guard(value: str, limit: int, label: str) -> str:
    cleaned = value.strip()
    if len(cleaned) > limit:
        raise HTTPException(status_code=422, detail=f"{label} exceeds {limit} characters")
    return cleaned


def _resolve_builder(req: GenerateRequest) -> tuple[str, str]:
    """Build a prompt from ``genre`` / ``instruments`` / ``mood`` inputs."""
    if not req.genre or not req.genre.strip():
        raise HTTPException(status_code=422, detail="Provide a genre")
    genre = _guard(req.genre, MAX_GENRE_LENGTH, "Genre")

    instruments = []
    for item in req.instruments or []:
        cleaned = item.strip()
        if not cleaned:
            continue
        if len(cleaned) > MAX_ITEM_LENGTH:
            raise HTTPException(
                status_code=422,
                detail=f"Instrument exceeds {MAX_ITEM_LENGTH} characters",
            )
        instruments.append(cleaned)
    if not instruments:
        raise HTTPException(status_code=422, detail="Provide at least one instrument")
    if len(instruments) > MAX_INSTRUMENTS:
        raise HTTPException(status_code=422, detail=f"At most {MAX_INSTRUMENTS} instruments allowed")

    mood: str | None = None
    if req.mood:
        mood = _guard(req.mood, MAX_MOOD_LENGTH, "Mood") or None
    return build_prompt(genre, instruments, mood), "builder"


def resolve_prompt(req: GenerateRequest) -> tuple[str, str]:
    """Return ``(effective_prompt, label)`` for the selected input mode.

    Priority: freeform ``prompt``, then the ``genre``/``instruments`` builder,
    then a named ``preset``.
    """
    if req.prompt and req.prompt.strip():
        return _guard(req.prompt, MAX_PROMPT_LENGTH, "Prompt"), "custom"

    if req.genre is not None or req.instruments is not None:
        return _resolve_builder(req)

    if not req.preset:
        raise HTTPException(status_code=422, detail="Provide either 'preset', 'prompt' or 'genre'")

    if req.preset not in THEME_PRESETS:
        raise HTTPException(status_code=404, detail=f"Unknown preset: {req.preset}")
    return THEME_PRESETS[req.preset], req.preset


@app.post("/generate")
def generate(req: GenerateRequest, background_tasks: BackgroundTasks):
    prompt, label = resolve_prompt(req)
    job_id = str(uuid.uuid4())
    jobs[job_id] = {"state": "queued"}
    background_tasks.add_task(run_job, job_id, label, prompt)
    return {"job_id": job_id}


@app.get("/status/{job_id}")
def status(job_id: str):
    job = jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Unknown job")
    return job


@app.get("/result/{job_id}")
def result(job_id: str):
    job = jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Unknown job")
    if job.get("state") != "done":
        raise HTTPException(status_code=409, detail="Result not ready")
    media_type = "audio/wav" if job["path"].endswith(".wav") else "audio/mpeg"
    return FileResponse(job["path"], media_type=media_type)


FRONTEND_DIST = os.environ.get(
    "FRONTEND_DIST", os.path.normpath(os.path.join(BASE_DIR, "..", "frontend", "dist"))
)

# Serve the built React app so `uvicorn main:app --port 8000` runs the whole
# project. Registered after the API routes, which therefore keep priority.
if os.path.isdir(FRONTEND_DIST):
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")