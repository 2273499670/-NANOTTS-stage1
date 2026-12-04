# MFA Prep (20-utterance check)

- `environment_report.md` — MFA version, acoustic model, dictionary, lexicon decision
- `phone_diff_report.md` / `.json` — MFA IPA vs NanoG2P pinyin tokens, semantic mapping
- `corpus20_report.md` / `.json` — 20 real corpus alignment, duration, strict checks
- `selection_20.md` / `.json` — chosen utterances and why
- `aligned_24k/` — 20 TextGrids; `sample_alignment/` — copies
- `alignment20_24k.jsonl` — duration records; `quarantine_24k.jsonl` — empty
- `corpus_24k/` — 20 hardlinked 24k wavs + pinyin labs
- `subset_manifest_24k.jsonl` — 20 rows with actual corpus pinyin

Note: the `corpus/` + `aligned/` 44.1 kHz attempt is retained for the pipeline lesson; do not use it for duration.
