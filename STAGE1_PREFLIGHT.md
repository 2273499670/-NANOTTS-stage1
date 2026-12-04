# NANOTTS Base 0.1: preflight and training gates

## Decisions for this preparation pass

- Acoustic baseline: hidden dimension 256, four text encoder blocks and four acoustic decoder blocks.
- Audio target: mono 24 kHz, 80 log-mel bins, FFT/window 1024, hop 256 (93.75 frames/s).
- Speaker table is trained only on the 178 training speakers. The 20 validation and 20 test speakers are reserved unseen-speaker cohorts, not valid Stage-1 timbre-quality scores.
- Seen-speaker validation is held out from the 178 training speakers. Normalized text groups are assigned as a whole so duplicates do not cross train / seenval / unseen_text.
- Source corpus pronunciation is retained in the manifest. MFA labels come from pinyin_tokens, never standard pypinyin.
- Acoustic training requires an MFA phone-duration manifest. There is no equal-duration or pypinyin fallback.
- Original WAVs and manifests remain immutable. Normalized 24 kHz WAVs are a separate training copy. Internal pauses are retained; only bounded leading/trailing trim is allowed.
- Clipped files are excluded by the existing normalization command when --remove-clipped is supplied. Original quality metadata remains in the derived manifest.

## Current implementation boundary

The M4-P1 1,000-utterance pinyin-mode alignment is a pilot only. The full 88k alignment and duration conversion have not been executed by this repository change. The user-provided full-dataset audit is an external execution report; raw WAVs and the normalized manifest are not tracked in GitHub, so this pass cannot independently re-decode those files.

The Acoustic trainer consumes MFA phone IDs and durations, and validation evaluates a real seenval loader. Duration prediction receives a log-duration regression loss. Pitch and energy have no verified phone-/frame-level target labels in the checked-in data, so this iteration does not claim supervised pitch/energy losses.

The 500-step benchmark is a bounded throughput measurement, not the 5k or 30k experiment. It does not write checkpoints. Run it on the user's WSL2 RTX A4000 environment after preflight succeeds.

## Commands

1. Import AISHELL-3 while retaining actual corpus pinyin:
   python -m training.preprocessing.import_aishell3 --root data/raw --out data/manifest_corpus_pinyin.jsonl
2. Produce normalized 24 kHz training copies:
   python -m training.preprocessing.normalize_audio --manifest data/manifest_corpus_pinyin.jsonl --out-manifest data/processed/manifest_norm.jsonl --out-wav-dir data/processed/wavs --sample-rate 24000 --remove-clipped --trim --target-dbfs -27
3. Make speaker/text-disjoint split:
   python -m training.preprocessing.split_dataset --manifest data/processed/manifest_norm.jsonl --out data/splits/stage1_split_v2.json --seed 2026 --n-train 178 --n-val 20 --n-test 20 --seen-val-ratio 0.05 --unseen-text-ratio 0.05
4. Build pinyin-mode MFA corpus:
   python -m training.alignment.prepare_mfa --manifest data/processed/manifest_norm.jsonl --out-dir data/mfa/corpus_pinyin --text-mode corpus_pinyin
5. Run MFA in WSL2 with the curated lexicon:
   mfa align data/mfa/corpus_pinyin data/mfa/m4_p1/lexicon/corpus_pinyin_ipa.dict mandarin_mfa data/mfa/aligned --ignore_oovs --no_tokenization --num_jobs 2
6. Validate 200 sampled TextGrids:
   python -m training.alignment.validate_alignment --textgrid-dir data/mfa/aligned --manifest data/processed/manifest_norm.jsonl --lexicon data/mfa/m4_p1/lexicon/corpus_pinyin_ipa.dict --sample 200 --seed 2026
7. Convert TextGrids to mel-frame durations and quarantine failures:
   python -m training.alignment.convert_duration --textgrid-dir data/mfa/aligned --manifest data/processed/manifest_norm.jsonl --out data/alignment.jsonl --sample-rate 24000 --hop-length 256
8. Read-only preflight:
   python -m training.preflight --config training/configs/acoustic_v1.yaml
9. Run a 500-step throughput benchmark after all preflight checks pass:
   python -m training.benchmark --config training/configs/acoustic_v1.yaml --steps 500

## Training stages

- Smoke test: 100 optimizer steps.
- Initial convergence check: 5,000 optimizer steps.
- Baseline run: 30,000 optimizer steps.
- Vocoder is trained separately after the acoustic mel output is usable.

Do not infer training speed before measuring steady-state steps/s on the target GPU. Do not run full MFA alignment or formal training as part of this preparation pass.
