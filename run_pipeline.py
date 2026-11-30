"""Run the full pipeline on one council meeting recording.

Example (Google Colab, GPU runtime):
    python run_pipeline.py --input meeting.mp4 --meeting-id bologna_2026-11-17 \
        --source-url "https://..." --start 600 --duration 1200 --translate
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from council_pipeline import __version__, align, audio, diarize, distress, export, indicators, transcribe  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--input", type=Path, help="local audio/video file")
    src.add_argument("--url", help="public recording URL (downloaded with yt-dlp)")
    p.add_argument("--meeting-id", required=True, help="short id, e.g. bologna_2026-11-17")
    p.add_argument("--source-url", default="", help="official page of the recording (for the metadata)")
    p.add_argument("--start", type=float, default=0, help="clip start in seconds")
    p.add_argument("--duration", type=float, default=None, help="clip length in seconds")
    p.add_argument("--language", default=None, help="e.g. 'it'; default = auto-detect")
    p.add_argument("--whisper-model", default="large-v3")
    p.add_argument("--num-speakers", type=int, default=None)
    p.add_argument("--translate", action="store_true", help="also produce an English transcript")
    p.add_argument("--out", type=Path, default=Path("output"))
    args = p.parse_args()

    hf_token = os.environ.get("HF_TOKEN")
    if not hf_token:
        sys.exit("Set the HF_TOKEN environment variable (free Hugging Face token).")

    work = args.out / args.meeting_id
    raw = audio.download(args.url, work / "raw") if args.url else args.input
    wav = audio.to_wav(raw, work / "audio_16k.wav", args.start, args.duration)
    audio_len = audio.duration_seconds(wav)

    print("1/4 Transcribing ...")
    model = transcribe.load_model(args.whisper_model)
    seg, tmeta = transcribe.run(model, wav, task="transcribe", language=args.language)

    print("2/4 Identifying speakers ...")
    dia = diarize.run(wav, hf_token, num_speakers=args.num_speakers)
    seg = align.assign_speakers(seg, dia)

    seg_en, emeta = None, None
    if args.translate:
        print("3/4 Translating to English ...")
        seg_en, emeta = transcribe.run(model, wav, task="translate", language=args.language)
        seg_en = align.assign_speakers(seg_en, dia)

    print("4/4 Computing indicators ...")
    turns = align.build_turns(seg)
    speakers = indicators.speaker_table(seg, turns)
    ind = indicators.meeting_indicators(seg, turns, speakers, audio_len)

    # Distress language: Italian lexicon on the original text, otherwise the
    # English lexicon on the English text (original or translation).
    lang = tmeta["detected_language"]
    if lang == "it":
        lex_lang, lex_turns = "it", turns
    elif lang == "en":
        lex_lang, lex_turns = "en", turns
    elif seg_en is not None:
        lex_lang, lex_turns = "en", align.build_turns(seg_en)
    else:
        lex_lang, lex_turns = None, None
    if lex_lang:
        d_turns = distress.by_turn(lex_turns, lex_lang)
        d_speakers, ind["distress"] = distress.summary(d_turns, lex_lang)

    meta = {
        "meeting_id": args.meeting_id,
        "source_url": args.source_url or args.url or str(args.input),
        "clip_start_s": args.start,
        "clip_duration_s": args.duration,
        "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "pipeline_version": __version__,
        "whisper_model": args.whisper_model,
        "diarization_model": diarize.DEFAULT_MODEL,
        "transcription": tmeta,
        "translation": emeta,
        "n_diarization_turns": len(dia),
        "distress_lexicon": lex_lang,
    }
    export.write_all(work, segments=seg, segments_en=seg_en, turns=turns,
                     speakers=speakers, indicators=ind, metadata=meta)
    if lex_lang:
        d_turns.to_csv(work / "distress_by_turn.csv", index=False)
        d_speakers.to_csv(work / "distress_by_speaker.csv", index=False)
    print(f"Done. Outputs in {work}")
    print(speakers.to_string(index=False))
    print(ind)


if __name__ == "__main__":
    main()
