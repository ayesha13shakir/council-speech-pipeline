"""Step 1 - get the recording and convert it to a standard audio format."""

from __future__ import annotations

import subprocess
from pathlib import Path


def download(url: str, out_dir: Path) -> Path:
    """Download the audio track of a public recording with yt-dlp.

    Only use recordings that the council itself publishes.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    template = str(out_dir / "source.%(ext)s")
    subprocess.run(
        ["yt-dlp", "-f", "bestaudio/best", "-o", template, url],
        check=True,
    )
    files = sorted(out_dir.glob("source.*"))
    if not files:
        raise FileNotFoundError("yt-dlp did not produce a file")
    return files[0]


def to_wav(src: Path, dst: Path, start: float = 0.0, duration: float | None = None) -> Path:
    """Convert any audio/video file to 16 kHz mono WAV (what both models expect).

    `start` and `duration` (seconds) let you cut a clip, e.g. the first 20 minutes.
    """
    dst.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", str(start), "-i", str(src)]
    if duration:
        cmd += ["-t", str(duration)]
    cmd += ["-ac", "1", "-ar", "16000", "-vn", str(dst)]
    subprocess.run(cmd, check=True)
    return dst


def duration_seconds(path: Path) -> float:
    """Length of an audio file in seconds (via ffprobe)."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True,
    )
    return float(out.stdout.strip())
