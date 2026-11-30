"""Step 6 - write the outputs (CSV, SRT subtitles, JSON)."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def _srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(segments: pd.DataFrame, path: Path) -> None:
    lines = []
    for i, row in enumerate(segments.itertuples(index=False), start=1):
        lines += [str(i), f"{_srt_time(row.start)} --> {_srt_time(row.end)}",
                  f"[{row.speaker}] {row.text}", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def write_all(out_dir: Path, *, segments: pd.DataFrame, segments_en: pd.DataFrame | None,
              turns: pd.DataFrame, speakers: pd.DataFrame, indicators: dict, metadata: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    segments.to_csv(out_dir / "segments_original.csv", index=False)
    write_srt(segments, out_dir / "transcript_original.srt")
    if segments_en is not None:
        segments_en.to_csv(out_dir / "segments_english.csv", index=False)
        write_srt(segments_en, out_dir / "transcript_english.srt")
    turns.to_csv(out_dir / "speaker_turns.csv", index=False)
    speakers.to_csv(out_dir / "speaker_summary.csv", index=False)
    (out_dir / "meeting_indicators.json").write_text(json.dumps(indicators, indent=2), encoding="utf-8")
    (out_dir / "run_metadata.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
