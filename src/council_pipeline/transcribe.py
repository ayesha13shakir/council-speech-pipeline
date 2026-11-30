"""Step 2 - speech-to-text and translation with Whisper (faster-whisper)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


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
        str(wav), task=task, language=language, beam_size=5, vad_filter=True,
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
