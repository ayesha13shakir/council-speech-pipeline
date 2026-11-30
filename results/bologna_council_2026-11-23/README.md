# Pilot run: Bologna City Council, 23 November 2026

- **Source:** official recording on the City Council's Digital for Democracy platform:
  https://www.digital4democracy.com/seduteonline/bologna/play.php?flv=BLGN_121214_142557_001_20261123
- **Excerpt:** 20 minutes, from 00:01:10 to 00:21:10 of the official recording (cut before the run, so `run_metadata.json` shows a clip start of 0).
- **Content:** opening of a solemn session dedicated to the International Day for the Rights of Childhood and Adolescence (President of the Council, an Assessore, an invited speaker, the Mayor).
- **Models:** Whisper large-v3 (faster-whisper), pyannote speaker diarization; Google Colab, T4 GPU.

| File | Content |
|---|---|
| `meeting_indicators.json` | Participation, distress-language and data-quality indicators |
| `speaker_summary.csv`, `speaker_turns.csv` | Speaking time and turns per (anonymous) speaker |
| `segments_original.csv`, `segments_english.csv` | Time-stamped Italian transcript and English translation |
| `distress_by_speaker.csv` | Distress-term counts per speaker (all zero in this excerpt) |
| `official_outline.csv` | The council's published list of speeches for this excerpt (start, length, speaker) |
| `validation_overlap_seconds.csv` | Seconds of overlap between each pipeline label and each official speaker |

Reproduce the validation:

```bash
python validate_outline.py --segments results/bologna_council_2026-11-23/segments_original.csv \
    --outline results/bologna_council_2026-11-23/official_outline.csv --clip-start 70 --clip-length 1200
```
