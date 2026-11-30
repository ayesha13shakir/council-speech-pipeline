"""Step 2 - speech-to-text and translation with Whisper (faster-whisper)."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np
import pandas as pd


def load_wav(path: Path) -> np.ndarray:
    """Read the 16 kHz mono 16-bit WAV made in step 1 as float32 samples.

    Passing the samples (not the file path) to Whisper avoids its own audio
    decoder, which can fail on some Python versions.
    """
    with wave.open(str(path), "rb") as w:
        if w.getframerate() != 16000 or w.getnchannels() != 1 or w.getsampwidth() != 2:
            raise ValueError(f"{path} must be 16 kHz mono 16-bit WAV")
        frames = w.readframes(w.getnframes())
    return np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0


def load_model(size: str = "large-v3", device: str = "auto"):
    from faster_whisper import WhisperModel

    if device == "auto":
        try:
            import torch
            device = "cuda" if torch.cuda.is_available() else "cpu"
        except ImportError:
            device = "cpu"
    compute_type = "float16" if device == "cuda" else "int8"
    return WhisperModel(size, device=device, compute_type=compute_type)


def run(model, wav: Path, task: str = "transcribe", language: str | None = None) -> tuple[pd.DataFrame, dict]:
    """Return one row per Whisper segment.

    task="transcribe" keeps the original language; task="translate" outputs English.
    """
    segments, info = model.transcribe(
        load_wav(wav), task=task, language=language, beam_size=5, vad_filter=True,
    )
    rows = [
        {
            "start": round(s.start, 2),
            "end": round(s.end, 2),
            "text": s.text.strip(),
            "avg_logprob": round(s.avg_logprob, 3),
            "no_speech_prob": round(s.no_speech_prob, 3),
        }
        for s in segments
    ]
    meta = {
        "task": task,
        "detected_language": info.language,
        "language_probability": round(info.language_probability, 3),
    }
    return pd.DataFrame(rows, columns=["start", "end", "text", "avg_logprob", "no_speech_prob"]), meta
