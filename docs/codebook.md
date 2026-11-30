# Codebook

All times are in seconds from the start of the analysed clip. `UNATTRIBUTED` marks speech that could not be assigned to one speaker with enough certainty (best speaker overlaps less than 30% of the segment); such speech is kept in the transcript but excluded from the speaker indicators.

## segments_original.csv / segments_english.csv
One row per Whisper segment (original language / English translation).

| Variable | Type | Definition |
|---|---|---|
| start, end | float | Segment start and end time |
| text | string | Transcribed (or translated) text |
| avg_logprob | float | Whisper's average log-probability of the segment's tokens; closer to 0 = more confident |
| no_speech_prob | float | Whisper's probability that the segment contains no speech |
| speaker | string | Anonymous speaker label from diarization (SPEAKER_00, SPEAKER_01, ...) or UNATTRIBUTED |
| speaker_overlap_share | float | Share of the segment's duration covered by the assigned speaker's diarization turns |

## speaker_turns.csv
Consecutive segments of the same speaker merged into one speaking turn.

| Variable | Type | Definition |
|---|---|---|
| turn_id | int | Order of the turn in the meeting |
| speaker | string | Speaker label |
| start, end, duration | float | Turn timing |
| n_words | int | Words in the turn (whitespace tokens) |
| text | string | Full text of the turn |

## speaker_summary.csv
One row per attributed speaker.

| Variable | Definition |
|---|---|
| speaking_time_s | Total duration of the speaker's segments |
| share_of_speech | speaking_time_s / total attributed speaking time |
| n_turns | Number of speaking turns |
| n_words | Number of words spoken |
| mean_turn_s | speaking_time_s / n_turns |

## meeting_indicators.json

**Participation**

| Indicator | Definition |
|---|---|
| n_speakers | Number of distinct attributed speakers |
| n_turns | Number of attributed speaking turns |
| top_speaker_share | Largest share_of_speech (dominance of the most active speaker) |
| speaking_time_hhi | Herfindahl-Hirschman index of speaking-time shares (sum of squared shares). 1/n_speakers = perfectly equal, 1 = one speaker only |

**Data quality (completeness and accuracy of the machine record)**

| Indicator | Definition |
|---|---|
| audio_duration_s | Length of the analysed clip |
| transcribed_speech_s | Total duration of transcribed segments |
| transcript_coverage | transcribed_speech_s / audio_duration_s |
| attribution_rate | Share of transcribed speech assigned to a speaker |
| low_confidence_share | Share of transcribed speech in segments with avg_logprob < -1.0 (to be checked by hand) |

## Distress language (distress_by_turn.csv, distress_by_speaker.csv, `distress` in meeting_indicators.json)

A transparent dictionary of terms that signal fiscal strain or political instability in Italian municipalities. Matching is case- and accent-insensitive, on whole words, and includes plural forms. The Italian lexicon is applied to Italian transcripts; otherwise the English lexicon is applied to the English text.

| Term (Italian) | English | Category |
|---|---|---|
| debito/debiti fuori bilancio | off-budget debt | fiscal |
| disavanzo | deficit (budget shortfall) | fiscal |
| dissesto, predissesto | municipal financial default / pre-default | fiscal |
| riequilibrio | financial rebalancing (plan) | fiscal |
| squilibrio | imbalance | fiscal |
| deficit | deficit | fiscal |
| anticipazione di tesoreria | treasury cash advance | fiscal |
| sentenza sfavorevole | unfavourable court ruling (a common source of off-budget debt) | fiscal |
| sfiducia | no confidence | political |
| dimissioni | resignation | political |
| commissariamento | appointment of a state commissioner | political |
| scioglimento | dissolution (of the council) | political |
| crisi | crisis | political |

| Variable | Definition |
|---|---|
| one column per term | Number of matches in the turn |
| fiscal_terms, political_terms | Sum of matches by category |
| distress_terms | fiscal_terms + political_terms |
| distress_per_1000_words | 1000 x distress_terms / n_words (per speaker or meeting) |
| turns_with_distress_terms | Number of turns with at least one match |
| term_counts | Matches per term in the meeting (terms with zero matches omitted) |

Limitations: a dictionary counts mentions, not meaning. Negations ("non c'è disavanzo") and procedural uses (e.g. the routine approval of an off-budget debt) are counted too, so counts should be read together with the turn text. The measure is a baseline for, not a substitute for, supervised text models.

## run_metadata.json
Source URL, clip start and length, run time (UTC), pipeline version, model names, detected language and its probability, and the number of diarization turns, so that every run can be reproduced and audited.

## Notes on use
- Speaker labels are anonymous. Linking them to named council members requires a manual step (e.g. matching with the official minutes and the order of speakers called by the President).
- Indicators describe the analysed clip only, not the whole session, unless the full recording is processed.
