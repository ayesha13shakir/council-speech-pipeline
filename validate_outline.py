"""Compare the pipeline's speaker attribution with an official speaker outline.

The outline is the list of speeches (start time, length, speaker name) that
some councils publish next to the recording. Each anonymous label
(SPEAKER_00, ...) is matched to the official speaker it overlaps most; the
script then reports the share of attributed speech time whose label agrees
with the outline.

Example:
    python validate_outline.py --segments results/<id>/segments_original.csv \
        --outline results/<id>/official_outline.csv --clip-start 70 --clip-length 1200
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent / "src"))
from council_pipeline.align import UNKNOWN  # noqa: E402


def to_seconds(hms: str) -> int:
    h, m, s = (int(x) for x in hms.split(":"))
    return 3600 * h + 60 * m + s


def load_outline(path: Path, clip_start: float, clip_length: float) -> pd.DataFrame:
    """Outline times are in the full recording; convert them to clip time."""
    o = pd.read_csv(path)
    o["start_s"] = o["start"].map(to_seconds) - clip_start
    o["end_s"] = o["start_s"] + o["length"].map(to_seconds)
    o["end_s"] = o["end_s"].clip(upper=clip_length)
    o["start_s"] = o["start_s"].clip(lower=0)
    return o[o["end_s"] > o["start_s"]][["start_s", "end_s", "speaker"]].rename(columns={"speaker": "official"})


def overlap_table(segments: pd.DataFrame, outline: pd.DataFrame) -> pd.DataFrame:
    """Seconds of overlap between each pipeline label and each official speaker."""
    rows = []
    for s in segments.itertuples(index=False):
        for o in outline.itertuples(index=False):
            ov = min(s.end, o.end_s) - max(s.start, o.start_s)
            if ov > 0:
                rows.append({"label": s.speaker, "official": o.official, "seconds": ov})
    return pd.DataFrame(rows).groupby(["official", "label"])["seconds"].sum().unstack(fill_value=0.0)


def validate(segments: pd.DataFrame, outline: pd.DataFrame) -> tuple[dict, pd.DataFrame, dict]:
    table = overlap_table(segments, outline)
    labels = [c for c in table.columns if c != UNKNOWN]
    mapping = {lab: table[lab].idxmax() for lab in labels}
    total = table[labels].to_numpy().sum()
    correct = sum(table.loc[mapping[lab], lab] for lab in labels)
    summary = {
        "attributed_seconds_compared": round(float(total), 1),
        "seconds_consistent_with_outline": round(float(correct), 1),
        "speaker_agreement": round(float(correct / total), 3) if total else None,
        "unattributed_seconds": round(float(table[UNKNOWN].sum()), 1) if UNKNOWN in table else 0.0,
    }
    return summary, table.round(1), mapping


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--segments", type=Path, required=True)
    p.add_argument("--outline", type=Path, required=True)
    p.add_argument("--clip-start", type=float, required=True, help="clip start in the full recording (s)")
    p.add_argument("--clip-length", type=float, required=True)
    p.add_argument("--out", type=Path, default=None, help="optional CSV for the overlap table")
    a = p.parse_args()
    seg = pd.read_csv(a.segments)
    summary, table, mapping = validate(seg, load_outline(a.outline, a.clip_start, a.clip_length))
    print("Label mapping:", mapping)
    print(table.to_string())
    print(summary)
    if a.out:
        table.to_csv(a.out)


if __name__ == "__main__":
    main()
