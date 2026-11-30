"""Tests for the model-free parts of the pipeline (run with: pytest)."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from council_pipeline import align, export, indicators  # noqa: E402


@pytest.fixture
def segments():
    return pd.DataFrame({
        "start": [0.0, 5.0, 9.0, 14.0, 20.0],
        "end":   [5.0, 9.0, 14.0, 20.0, 22.0],
        "text":  ["Buongiorno a tutti", "apriamo la seduta", "grazie presidente",
                  "intervengo sul bilancio comunale", "rumore"],
        "avg_logprob": [-0.2, -0.3, -0.4, -1.5, -0.5],
        "no_speech_prob": [0.01] * 5,
    })


@pytest.fixture
def diarization():
    return pd.DataFrame({
        "start": [0.0, 9.0],
        "end":   [9.2, 20.0],
        "speaker": ["SPEAKER_00", "SPEAKER_01"],
    })


def test_assign_speakers(segments, diarization):
    out = align.assign_speakers(segments, diarization)
    assert list(out["speaker"]) == ["SPEAKER_00", "SPEAKER_00", "SPEAKER_01",
                                    "SPEAKER_01", align.UNKNOWN]
    assert out["speaker_overlap_share"].iloc[0] == 1.0


def test_low_overlap_is_not_guessed():
    seg = pd.DataFrame({"start": [0.0], "end": [10.0], "text": ["x"],
                        "avg_logprob": [0.0], "no_speech_prob": [0.0]})
    dia = pd.DataFrame({"start": [9.0], "end": [10.0], "speaker": ["SPEAKER_00"]})
    assert align.assign_speakers(seg, dia)["speaker"].iloc[0] == align.UNKNOWN


def test_turns_merge_consecutive_segments(segments, diarization):
    turns = align.build_turns(align.assign_speakers(segments, diarization))
    assert list(turns["speaker"]) == ["SPEAKER_00", "SPEAKER_01", align.UNKNOWN]
    assert turns["text"].iloc[0] == "Buongiorno a tutti apriamo la seduta"
    assert turns["n_words"].iloc[1] == 6


def test_indicators(segments, diarization):
    seg = align.assign_speakers(segments, diarization)
    turns = align.build_turns(seg)
    spk = indicators.speaker_table(seg, turns)
    assert spk["share_of_speech"].sum() == pytest.approx(1.0, abs=1e-3)
    assert spk.iloc[0]["speaker"] == "SPEAKER_01"           # 11 s vs 9 s
    ind = indicators.meeting_indicators(seg, turns, spk, audio_duration_s=30.0)
    assert ind["n_speakers"] == 2
    assert ind["n_turns"] == 2
    assert ind["transcript_coverage"] == pytest.approx(22 / 30, abs=1e-3)
    assert ind["attribution_rate"] == pytest.approx(20 / 22, abs=1e-3)
    assert ind["low_confidence_share"] == pytest.approx(6 / 22, abs=1e-3)
    assert ind["speaking_time_hhi"] == pytest.approx((9/20) ** 2 + (11/20) ** 2, abs=1e-3)


def test_srt_format(tmp_path, segments, diarization):
    seg = align.assign_speakers(segments, diarization)
    export.write_srt(seg, tmp_path / "t.srt")
    text = (tmp_path / "t.srt").read_text(encoding="utf-8")
    assert "00:00:05,000 --> 00:00:09,000" in text
    assert "[SPEAKER_00] apriamo la seduta" in text


# ---- distress lexicon -------------------------------------------------------
from council_pipeline import distress  # noqa: E402


def test_italian_terms_counted_with_plurals_and_accents():
    text = ("Riconosciamo due debiti fuori bilancio per sentenze sfavorevoli; "
            "non c'è DISAVANZO, nessun predissesto. Le dimissioni? No. Crisi.")
    c = distress.count_terms(text, "it")
    assert c["debito fuori bilancio"] == 1
    assert c["sentenza sfavorevole"] == 1
    assert c["disavanzo"] == 1
    assert c["dissesto"] == 1          # predissesto
    assert c["dimissioni"] == 1
    assert c["crisi"] == 1
    assert c["deficit"] == 0


def test_no_partial_word_matches():
    c = distress.count_terms("La crisalide e il deficitario", "it")
    assert c["crisi"] == 0 and c["deficit"] == 0


def test_english_terms():
    c = distress.count_terms("Two off-budget debts and a deficit; the mayor resigned.", "en")
    assert c["off-budget debt"] == 1 and c["deficit"] == 1 and c["resignation"] == 1


def test_distress_by_turn_and_summary():
    turns = pd.DataFrame({
        "turn_id": [1, 2, 3], "speaker": ["SPEAKER_00", "SPEAKER_01", align.UNKNOWN],
        "start": [0, 10, 20], "end": [10, 20, 25], "duration": [10, 10, 5],
        "n_words": [10, 5, 2],
        "text": ["debito fuori bilancio e disavanzo", "mozione di sfiducia", "crisi"],
    })
    d = distress.by_turn(turns, "it")
    assert list(d["fiscal_terms"]) == [2, 0, 0]
    assert list(d["political_terms"]) == [0, 1, 1]
    spk, meeting = distress.summary(d, "it")
    assert set(spk["speaker"]) == {"SPEAKER_00", "SPEAKER_01"}      # unattributed excluded
    assert spk.set_index("speaker").loc["SPEAKER_00", "distress_per_1000_words"] == 200.0
    assert meeting["fiscal_terms"] == 2 and meeting["political_terms"] == 2
    assert meeting["turns_with_distress_terms"] == 3
    assert meeting["term_counts"] == {"debito fuori bilancio": 1, "disavanzo": 1, "sfiducia": 1, "crisi": 1}


# ---- validation against an official outline ---------------------------------
import validate_outline  # noqa: E402


def test_validate_outline(tmp_path):
    outline = tmp_path / "o.csv"
    outline.write_text("start,length,speaker\n00:00:10,00:00:20,A\n00:00:30,00:00:20,B\n")
    o = validate_outline.load_outline(outline, clip_start=10, clip_length=40)
    assert list(o["start_s"]) == [0, 20] and list(o["end_s"]) == [20, 40]
    seg = pd.DataFrame({"start": [0, 20, 30], "end": [20, 30, 40],
                        "speaker": ["SPEAKER_00", "SPEAKER_01", "SPEAKER_00"]})
    summary, table, mapping = validate_outline.validate(seg, o)
    assert mapping == {"SPEAKER_00": "A", "SPEAKER_01": "B"}
    assert summary["speaker_agreement"] == 0.75   # 30 of 40 s agree
