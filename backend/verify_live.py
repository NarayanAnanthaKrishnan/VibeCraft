"""One-shot live verification against Lyria 3.

Runs a single real generation (costs $0.04) to confirm the API call works and
that the credits actually bill to Gemini API usage. Refuses to run in mock mode.

Usage:  .venv\\Scripts\\python.exe verify_live.py
"""
import os

from lyria import USE_MOCK, generate_track
from main import log_call
from presets import THEME_PRESETS

RUNS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs")
JOB_ID = "verify_live"


def main() -> None:
    if USE_MOCK:
        raise SystemExit(
            "Refusing to run: mock mode is active. Ensure GEMINI_API_KEY is loaded "
            "and MOCK is not set, then retry."
        )
    os.makedirs(RUNS_DIR, exist_ok=True)

    prompt = THEME_PRESETS["fantasy_battle"]
    log_call(JOB_ID, "fantasy_battle", prompt)
    print("Generating one clip via Lyria 3 (costs $0.04)...")

    audio, ext = generate_track(prompt)
    path = os.path.join(RUNS_DIR, f"{JOB_ID}.{ext}")
    with open(path, "wb") as fh:
        fh.write(audio)

    print(f"Saved {len(audio)} bytes -> {os.path.abspath(path)}")
    print(
        "Verify spend: open Google AI Studio -> API keys -> billing and confirm a "
        "$0.04 charge for this call."
    )


if __name__ == "__main__":
    main()