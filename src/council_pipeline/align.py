"""Step 4 - attribute each transcript segment to a speaker and build speaker turns."""

from __future__ import annotations

import pandas as pd

UNKNOWN = "UNATTRIBUTED"


def _overlap(a_start: float, a_end: float, b_start: float, b_end: float) -> float:
    return max(0.0, min(a_end, b_end) - max(a_start, b_start))


def assign_speakers(segments: pd.DataFrame, diarization: pd.DataFrame,
                    min_share: float = 0.3) -> pd.DataFrame:
    """Give every segment the speaker whose diarization turns overlap it most.

    If the best speaker covers less than `min_share` of the segment, the
    segment is marked UNATTRIBUTED instead of guessing.
    """
    out = segments.copy()
    speakers, shares = [], []
    for seg in out.itertuples(index=False):
        length = max(seg.end - seg.start, 1e-6)
        totals: dict[str, float] = {}
        for turn in diarization.itertuples(index=False):
            ov = _overlap(seg.start, seg.end, turn.start, turn.end)
            if ov > 0:
                totals[turn.speaker] = totals.get(turn.speaker, 0.0) + ov
        if totals:
            best = max(totals, key=totals.get)
            share = totals[best] / length
        else:
            best, share = UNKNOWN, 0.0
        if share < min_share:
            best = UNKNOWN
        speakers.append(best)
        shares.append(round(min(share, 1.0), 3))
    out["speaker"] = speakers
    out["speaker_overlap_share"] = shares
    return out


def build_turns(segments: pd.DataFrame) -> pd.DataFrame:
    """Merge consecutive segments of the same speaker into speaking turns."""
    cols = ["turn_id", "speaker", "start", "end", "duration", "n_words", "text"]
    if segments.empty:
        return pd.DataFrame(columns=cols)
    seg = segments.sort_values("start").reset_index(drop=True)
    turns, current = [], None
    for row in seg.itertuples(index=False):
        if current is not None and row.speaker == current["speaker"]:
            current["end"] = row.end
            current["text"] += " " + row.text
        else:
            if current is not None:
                turns.append(current)
            current = {"speaker": row.speaker, "start": row.start, "end": row.end, "text": row.text}
    turns.append(current)
    df = pd.DataFrame(turns)
    df.insert(0, "turn_id", range(1, len(df) + 1))
    df["duration"] = (df["end"] - df["start"]).round(2)
    df["n_words"] = df["text"].str.split().str.len()
    return df[cols]
