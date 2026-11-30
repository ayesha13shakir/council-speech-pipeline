"""Step 3 - speaker diarization ("who spoke when") with pyannote.audio.

The pyannote model is free but gated: accept its conditions on Hugging Face
and pass a free access token (see docs/HOW_TO_RUN.md).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

DEFAULT_MODEL = "pyannote/speaker-diarization-3.1"


def run(wav: Path, hf_token: str, model: str = DEFAULT_MODEL,
        num_speakers: int | None = None) -> pd.DataFrame:
    from pyannote.audio import Pipeline

    # pyannote 4.x uses `token=`, 3.x uses `use_auth_token=`
    try:
        pipeline = Pipeline.from_pretrained(model, token=hf_token)
    except TypeError:
        pipeline = Pipeline.from_pretrained(model, use_auth_token=hf_token)
    if pipeline is None:
        raise RuntimeError(f"Could not load {model}: accept its conditions on Hugging Face "
                           "and check that HF_TOKEN is valid.")
    try:
        import torch
        if torch.cuda.is_available():
            pipeline.to(torch.device("cuda"))
    except ImportError:
        pass

    # Pass the audio in memory rather than as a file path, so pyannote does not
    # need its own audio decoder (which can fail on some Python versions).
    import torch
    from .transcribe import load_wav
    audio = {"waveform": torch.from_numpy(load_wav(wav).copy()).unsqueeze(0), "sample_rate": 16000}

    kwargs = {"num_speakers": num_speakers} if num_speakers else {}
    output = pipeline(audio, **kwargs)
    annotation = getattr(output, "speaker_diarization", output)  # 4.x vs 3.x

    rows = [
        {"start": round(turn.start, 2), "end": round(turn.end, 2), "speaker": speaker}
        for turn, _, speaker in annotation.itertracks(yield_label=True)
    ]
    return pd.DataFrame(rows, columns=["start", "end", "speaker"])
