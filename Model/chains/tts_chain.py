"""
Text-to-speech helpers using Hugging Face Inference Providers.
"""

from __future__ import annotations

import os
import platform
import subprocess
import tempfile

from dotenv import load_dotenv
from huggingface_hub import InferenceClient


MODEL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(MODEL_DIR, ".env"))

DEFAULT_TTS_MODEL = os.getenv("TTS_MODEL", "hexgrad/Kokoro-82M")
DEFAULT_TTS_PROVIDER = os.getenv("TTS_PROVIDER", "fal-ai")
FALLBACK_TTS_MODELS = ["ResembleAI/chatterbox"]


def hf_tts_is_configured() -> bool:
    return bool(_hf_token())


def _hf_token() -> str:
    return (
        os.getenv("HF_TOKEN", "").strip()
        or os.getenv("HUGGINGFACEHUB_API_TOKEN", "").strip()
    )


def text_to_speech(text: str, model: str | None = None) -> bytes:
    text = text.strip()
    if not text:
        raise ValueError("No text provided for text-to-speech.")

    token = _hf_token()
    if not token:
        if platform.system().lower() == "windows":
            return _windows_text_to_speech(text)
        raise RuntimeError("HF_TOKEN or HUGGINGFACEHUB_API_TOKEN is not set.")

    errors = []
    for model_id in [model or DEFAULT_TTS_MODEL, *FALLBACK_TTS_MODELS]:
        try:
            client = InferenceClient(
                provider=DEFAULT_TTS_PROVIDER,
                api_key=token,
            )
            return client.text_to_speech(
                text[:3500],
                model=model_id,
            )
        except Exception as exc:
            errors.append(str(exc))

    if platform.system().lower() == "windows":
        return _windows_text_to_speech(text)

    raise RuntimeError("Text-to-speech failed. " + " | ".join(errors))


def _windows_text_to_speech(text: str) -> bytes:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".txt", mode="w", encoding="utf-8") as text_file:
        text_path = text_file.name
        text_file.write(text[:3500])

    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as audio_file:
        audio_path = audio_file.name

    script = f"""
Add-Type -AssemblyName System.Speech
$speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer
$speaker.Rate = 0
$speaker.Volume = 100
$speaker.SetOutputToWaveFile('{audio_path}')
$text = Get-Content -Raw -LiteralPath '{text_path}'
$speaker.Speak($text)
$speaker.Dispose()
"""

    with tempfile.NamedTemporaryFile(delete=False, suffix=".ps1", mode="w", encoding="utf-8") as ps_file:
        ps_path = ps_file.name
        ps_file.write(script)

    try:
        subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                ps_path,
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=90,
        )
        with open(audio_path, "rb") as audio:
            return audio.read()
    finally:
        for path in (text_path, audio_path, ps_path):
            try:
                os.unlink(path)
            except OSError:
                pass
