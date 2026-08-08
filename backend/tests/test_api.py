"""Mock-based API tests. Running this file NEVER hits the real Lyria API.

``MOCK=1`` is set before the app is imported so every generation returns a local
WAV tone and no call is appended to ``runs/call_log.jsonl``.
"""
import io
import os
import time
import wave

os.environ["MOCK"] = "1"

from fastapi.testclient import TestClient  # noqa: E402

import pytest  # noqa: E402

import lyria  # noqa: E402
import main  # noqa: E402

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def _clear_mock_outputs():
    yield
    for name in os.listdir(main.RUNS_DIR):
        if name.endswith(".wav"):
            os.remove(os.path.join(main.RUNS_DIR, name))


def _generate(payload, retries=50):
    response = client.post("/generate", json=payload)
    assert response.status_code == 200, response.text
    job_id = response.json()["job_id"]
    for _ in range(retries):
        status = client.get(f"/status/{job_id}").json()
        if status["state"] in {"done", "error"}:
            return job_id, status
        time.sleep(0.01)
    raise AssertionError("job did not finish")


def _result(job_id):
    response = client.get(f"/result/{job_id}")
    assert response.status_code == 200, response.text
    return response


def _log_lines():
    if not os.path.exists(main.CALL_LOG):
        return 0
    with open(main.CALL_LOG, encoding="utf-8") as handle:
        return sum(1 for _ in handle)


def test_preset_flow_saves_wav():
    job_id, status = _generate({"preset": "fantasy_battle"})
    assert status["state"] == "done"
    response = _result(job_id)
    assert response.headers["content-type"] == "audio/wav"
    assert response.content[:4] == b"RIFF"


def test_custom_prompt_flow():
    job_id, status = _generate({"prompt": "an underwater fast cavern theme"})
    assert status["state"] == "done"
    assert _result(job_id).content[:4] == b"RIFF"


def test_builder_flow():
    job_id, status = _generate(
        {"genre": "boss fight metal", "instruments": ["guitar", "drums"], "mood": "fierce"}
    )
    assert status["state"] == "done"
    assert _result(job_id).status_code == 200


def test_mock_wav_is_playable():
    audio, ext = lyria.generate_track("anything")
    assert ext == "wav"
    with wave.open(io.BytesIO(audio)) as wav:
        assert wav.getnchannels() == 1
        assert wav.getframerate() == 44100
        assert wav.getnframes() > 0


def test_validation_errors():
    cases = [
        ({}, 422),
        ({"prompt": "   "}, 422),
        ({"preset": "nope"}, 404),
        ({"prompt": "x" * 1001}, 422),
        ({"genre": "jazz"}, 422),
        ({"genre": "  ", "instruments": ["piano"]}, 422),
        ({"genre": "x", "instruments": ["a"] * 9}, 422),
        ({"genre": "x", "instruments": ["a"], "mood": "m" * 201}, 422),
        ({"genre": "x", "instruments": ["a" * 41]}, 422),
    ]
    for payload, expected in cases:
        response = client.post("/generate", json=payload)
        assert response.status_code == expected, (payload, response.status_code)


def test_unknown_job_returns_404():
    assert client.get("/status/does-not-exist").status_code == 404
    assert client.get("/result/does-not-exist").status_code == 404


def test_mock_generations_are_not_logged():
    before = _log_lines()
    _generate({"preset": "scifi_exploration"})
    _generate({"prompt": "a rainy forest theme"})
    assert _log_lines() == before


def test_spa_served_at_root():
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "GAME MUSIC" in response.text.upper() or "root" in response.text