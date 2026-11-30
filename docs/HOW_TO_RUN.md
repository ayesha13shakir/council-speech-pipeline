# How to run the pipeline (Google Colab, free)

Total time: about 1 hour the first time.

## A. One-time setup (15 minutes)

1. **GitHub**: sign in at github.com (create a free account if needed). Click **New repository**, name it `council-speech-pipeline`, choose **Public**, and create it. Click **uploading an existing file** and drag in all the files and folders of this project. Click **Commit changes**.
2. **Hugging Face**: create a free account at huggingface.co.
   - Open https://huggingface.co/pyannote/segmentation-3.0 and click **Agree and access**.
   - Open https://huggingface.co/pyannote/speaker-diarization-3.1 and click **Agree and access**.
   - Open https://huggingface.co/pyannote/speaker-diarization-community-1 and click **Agree and access** (newer pyannote versions need it).
   - Go to https://huggingface.co/settings/tokens, click **Create new token**, type **Read**, and copy it. Keep it private.

## B. Get a recording (10 minutes)

Use a recording the council publishes itself.

- **Bologna:** sessions are on the City Council's Digital for Democracy platform (https://www.digital4democracy.com/seduteonline/bologna/), with an **Outline** tab listing every speech (start time, length, speaker). The notebook is already set to the 23 November 2026 session; for another session, open its page, view the page source, and copy the `.m3u8` or `.mp4` link into `VIDEO` in cell 4.
- **YouTube:** YouTube blocks downloads from Colab ("Sign in to confirm you're not a bot"), so use the council's own platform, or download the file from the council's official page and upload it (leave `VIDEO` empty).
- Choose a part where several people speak, and note where it starts in the full recording (`START`, in seconds).
- If the platform has a speaker outline, save it as `official_outline.csv` (columns `start,length,speaker`) to validate the speaker labels with `validate_outline.py`.

## C. Run it (20-30 minutes)

1. Open https://colab.research.google.com, choose **GitHub**, paste your repository link, and open `notebooks/council_pipeline_colab.ipynb`.
2. **Runtime > Change runtime type > T4 GPU > Save.**
3. Cell 2 already points to github.com/ayesha13shakir/council-speech-pipeline.
4. Run the cells one by one (click the play button on each):
   - cell 3 asks for your Hugging Face token: paste it and press Enter;
   - cell 4: fill in `MEETING_ID` (e.g. `bologna_council_2026-11-17`), `SOURCE_URL`, and either `RECORDING_URL` or leave it empty and upload the file in the next cell;
   - `START_SECONDS`: skip the opening formalities if needed (e.g. 600 = start at minute 10).
5. Cell 5 runs everything. Cell 6 shows the tables. Cell 7 downloads a zip of the results.

## D. Check and publish (15 minutes)

1. Open `transcript_english.srt` next to the recording for a couple of minutes and check that the speaker changes look right.
2. Open `distress_by_turn.csv` and read the turns where `distress_terms` is above 0: check that each match really is about debt, deficit or political crisis (negations like "non c'è disavanzo" also count).
3. Fill in the **Results** table in `README.md` with the numbers from `meeting_indicators.json` (including the `distress` part) and the session's city, date and link. Commit the change on GitHub.
4. Optionally upload `speaker_summary.csv`, `distress_by_speaker.csv`, `meeting_indicators.json` and the first 50 rows of `speaker_turns.csv` to a `results/` folder (no audio).

## If something goes wrong

| Message | Fix |
|---|---|
| `Could not load pyannote/...` or 401/403 | Accept both model pages (step A2) and check the token |
| `CUDA out of memory` | Use a shorter `DURATION_SECONDS` (e.g. 600) |
| `libcublas.so.12 is not found` | Run cell 2 again (it installs the CUDA 12 libraries Whisper needs) |
| `GatedRepoError` / `403` | Accept the conditions on all three pyannote model pages (step A2) |
| "Sign in to confirm you're not a bot" | YouTube blocks Colab: use the council's own platform or upload a file |
| yt-dlp download error | Download the recording yourself and upload the file instead |
| Very slow | Check that the runtime is **T4 GPU**, not CPU |
