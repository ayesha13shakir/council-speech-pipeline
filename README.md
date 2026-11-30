# City Council Speech Pipeline

A small, reproducible pipeline that turns the public audio recording of a city council meeting into a **speaker-attributed, translated, machine-readable transcript**, together with **participation**, **distress-language** and **data-quality** indicators.

Author: **Ayesha Shakir** - [LinkedIn](https://www.linkedin.com/in/ayesha-shakir)

## Why

City council meetings are often published only as long audio or video recordings. That makes what was said, and by whom, hard to search, compare or measure. This project converts such recordings into structured data that can be used in empirical research on the accountability and transparency of local political institutions: what is discussed in council, who speaks, and whether the language signals fiscal or political distress.

## What it does

```
recording (official council page)
   -> 1. audio preparation        ffmpeg: 16 kHz mono WAV, optional clip
   -> 2. speech-to-text           Whisper large-v3 (faster-whisper), original language
   -> 3. speaker diarization      pyannote/speaker-diarization-3.1 ("who spoke when")
   -> 4. speaker attribution      each segment -> speaker with the largest time overlap
   -> 5. translation              Whisper translate task -> English transcript
   -> 6. distress language        dictionary of fiscal / political distress terms per turn and speaker
   -> 7. indicators + export      CSV, SRT subtitles, JSON indicators, run metadata
```

## Outputs (per meeting)

| File | Content |
|---|---|
| `segments_original.csv` | Time-stamped segments in the original language with speaker labels and confidence scores |
| `segments_english.csv` | Same, translated to English |
| `speaker_turns.csv` | Consecutive segments merged into speaking turns |
| `speaker_summary.csv` | Speaking time, share of speech, turns and words per speaker |
| `meeting_indicators.json` | Participation (number of speakers, top-speaker share, Herfindahl index of speaking time) and data quality (transcript coverage, attribution rate, low-confidence share) |
| `distress_by_turn.csv`, `distress_by_speaker.csv` | Mentions of fiscal-distress terms (e.g. *debito fuori bilancio*, *disavanzo*, *dissesto*) and political-instability terms (e.g. *sfiducia*, *dimissioni*) per turn and per speaker |
| `transcript_*.srt` | Subtitles with speaker labels, for checking the output against the recording |
| `run_metadata.json` | Source, clip, models, language detection, run time - for reproducibility |

All variables are defined in [docs/codebook.md](docs/codebook.md).

## How to run

The easiest way is the Google Colab notebook (free GPU): [notebooks/council_pipeline_colab.ipynb](notebooks/council_pipeline_colab.ipynb). Step-by-step instructions: [docs/HOW_TO_RUN.md](docs/HOW_TO_RUN.md).

Command line:

```bash
pip install -r requirements.txt
export HF_TOKEN=...          # free Hugging Face token
python run_pipeline.py --input meeting.mp4 --meeting-id city_YYYY-MM-DD \
    --source-url "https://official-page" --start 0 --duration 1200 --language it --translate
```

Tests for the attribution, turn-building, indicator, distress-lexicon and export logic:

```bash
pip install pytest && pytest -q
```

## Results

<!-- Fill in after the first run -->
Pilot run on a 20-minute excerpt of the [city] City Council session of [date] ([official recording](URL)):

| Indicator | Value |
|---|---|
| Speakers identified | |
| Speaking turns | |
| Top-speaker share | |
| Speaking-time HHI | |
| Transcript coverage | |
| Attribution rate | |
| Low-confidence share | |
| Distress terms per 1,000 words | |
| Most frequent distress terms | |

## Limitations

- Speaker labels are anonymous; matching them to named council members needs a manual step (official minutes, the President's calls to speak).
- Diarization can split one person into two labels or merge similar voices; segments with weak overlap are marked `UNATTRIBUTED` rather than guessed.
- Whisper can make errors on names, numbers and overlapping speech; `low_confidence_share` flags the passages to check by hand.
- The distress dictionary counts mentions, not meaning: negations and routine procedural uses are counted too.
- The pilot covers one excerpt; indicators are descriptive, not causal.

## Data and ethics

Only recordings that councils publish themselves are used. Audio files are not stored in this repository (see `.gitignore`); only derived, time-stamped text and indicators are shared, with the source of each recording recorded in `run_metadata.json`.

## License

MIT
