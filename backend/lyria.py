"""Lyria 3 clip generation behind the Gemini API.

An offline mock mode is active whenever ``GEMINI_API_KEY`` is not set (or
``MOCK=1`` is forced), so the whole pipeline runs with zero API spend. ``MOCK=0``
can force the real API when a key is present.
"""
import base64
import io
import math
import os
import struct
import wave

from dotenv import load_dotenv
from google import genai

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

MODEL = "lyria-3-clip-preview"

_MOCK_FLAG = os.environ.get("MOCK")
USE_MOCK = (
    _MOCK_FLAG in {"1", "true", "True"}
    if _MOCK_FLAG is not None
    else not bool(os.environ.get("GEMINI_API_KEY"))
)

_client: genai.Client | None = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client()
    return _client


def _mock_wav() -> bytes:
    rate = 44100
    notes = [(392.0, 0.6), (523.25, 0.6), (440.0, 0.6), (587.33, 0.9)]
    frames = bytearray()
    for freq, dur in notes:
        count = int(rate * dur)
        for i in range(count):
            sample = int(32767 * 0.25 * math.sin(2 * math.pi * freq * i / rate))
            frames += struct.pack("<h", sample)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(bytes(frames))
    return buffer.getvalue()


def generate_track(prompt: str) -> tuple[bytes, str]:
    """Generate a 30-second instrumental clip for ``prompt``.

    Returns ``(audio_bytes, extension)``. When running against the real API the
    clip is an MP3; in mock mode it is a short generated WAV tone.
    """
    if USE_MOCK:
        return _mock_wav(), "wav"

    # Reuse one client: creating it inline and dropping it closes the shared
    # httpx client before the request is sent.
    interaction = _get_client().interactions.create(
        model=MODEL, input=prompt, response_modalities=["audio"]
    )
    audio = interaction.output_audio
    if audio and audio.data:
        data = audio.data
        if isinstance(data, str):
            data = base64.b64decode(data)
        ext = "mp3" if audio.mime_type in {"audio/mpeg", "audio/mp3"} else "wav"
        return data, ext
    raise RuntimeError("No audio returned by Lyria 3")