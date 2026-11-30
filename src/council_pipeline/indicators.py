"""Step 5 - meeting-level indicators.

Two families:
  * participation: who speaks, how much, and how concentrated speaking time is;
  * data quality: how complete and reliable the machine transcript is.
Definitions are documented in docs/codebook.md.
"""

from __future__ import annotations

import pandas as pd

from .align import UNKNOWN

LOW_CONFIDENCE_LOGPROB = -1.0


def speaker_table(segments: pd.DataFrame, turns: pd.DataFrame) -> pd.DataFrame:
    """One row per speaker: speaking time, share, turns, words."""
    cols = ["speaker", "speaking_time_s", "share_of_speech", "n_turns", "n_words", "mean_turn_s"]
    attributed = segments[segments["speaker"] != UNKNOWN]
    if attributed.empty:
        return pd.DataFrame(columns=cols)
    seg = attributed.assign(
        duration=attributed["end"] - attributed["start"],
        n_words=attributed["text"].str.split().str.len(),
    )
    g = seg.groupby("speaker").agg(speaking_time_s=("duration", "sum"), n_words=("n_words", "sum"))
    g["n_turns"] = turns[turns["speaker"] != UNKNOWN].groupby("speaker").size()
    g["n_turns"] = g["n_turns"].fillna(0).astype(int)
    g["share_of_speech"] = g["speaking_time_s"] / g["speaking_time_s"].sum()
    g["mean_turn_s"] = g["speaking_time_s"] / g["n_turns"].where(g["n_turns"] > 0)
    g = g.reset_index().sort_values("speaking_time_s", ascending=False)
    return g[cols].round({"speaking_time_s": 1, "share_of_speech": 3, "mean_turn_s": 1})


def meeting_indicators(segments: pd.DataFrame, turns: pd.DataFrame, speakers: pd.DataFrame,
                       audio_duration_s: float) -> dict:
    seg_dur = (segments["end"] - segments["start"])
    speech_s = float(seg_dur.sum())
    attributed_s = float(seg_dur[segments["speaker"] != UNKNOWN].sum())
    low_conf_s = float(seg_dur[segments["avg_logprob"] < LOW_CONFIDENCE_LOGPROB].sum())
    shares = speakers["share_of_speech"] if not speakers.empty else pd.Series(dtype=float)
    return {
        # participation
        "n_speakers": int(len(speakers)),
        "n_turns": int((turns["speaker"] != UNKNOWN).sum()),
        "top_speaker_share": round(float(shares.max()), 3) if len(shares) else None,
        "speaking_time_hhi": round(float((shares ** 2).sum()), 3) if len(shares) else None,
        # data quality
        "audio_duration_s": round(audio_duration_s, 1),
        "transcribed_speech_s": round(speech_s, 1),
        "transcript_coverage": round(speech_s / audio_duration_s, 3) if audio_duration_s else None,
        "attribution_rate": round(attributed_s / speech_s, 3) if speech_s else None,
        "low_confidence_share": round(low_conf_s / speech_s, 3) if speech_s else None,
    }
