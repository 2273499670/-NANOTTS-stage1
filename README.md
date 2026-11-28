> **Status (2026-11-28):** The Stage-1 data pipeline is on the **actual-pinyin
> (pinyin-mode)** path. See `HANDOFF.md` and `data/reports/PIPELINE_STATUS.md`.
> The M4-P1 1,000-utterance validation is complete; full 88,030 alignment and
> training have not been started. Sections below are the original setup and may
> describe the earlier char-mode / standard-pypinyin flow.

# NANOTTS

Non-autoregressive, multi-speaker Chinese TTS. Trained in WSL2 Ubuntu + PyTorch,
exported to ONNX, and integrated into the UE 5.9 plugin at a later stage.

## Pipeline

```
text -> NanoTextFrontend -> NanoProsody (+ NanoSpeakerEncoder)
     -> NanoAcoustic (mel) -> NanoVocoder (24kHz PCM) -> ONNX -> UE NNE
```

## Layout

```
training/        data prep, datasets, losses, training loops, configs
models/          model architectures (nano_text/speaker/prosody/acoustic/vocoder)
checkpoints/     trained state dicts (not tracked)
export/onnx/     exported graphs (not tracked)
export/validation/  ONNX vs PyTorch validation artifacts
inference/       PyTorch-side synthesis entry
evaluation/      metrics (MCD, RTF, speaker similarity)
```

The C# `NANO_TTS` project in this solution is the existing console host. The UE
plugin is modified only after models are trained and exported.

## Setup (WSL2 Ubuntu)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Datasets

Recommended multi-speaker Mandarin corpus:

| Corpus | Speakers | Hours | Sample rate | License | Use |
|--------|----------|-------|-------------|---------|-----|
| AISHELL-3 (SLR93) | 218 | ~85 | 44.1 kHz | Apache-2.0 | primary, commercial OK |
| AISHELL-1 (SLR33) | 400 | ~178 | 16 kHz | Apache-2.0 (description says academic) | optional, more speakers |

Download AISHELL-3 (19 GB) and convert:

```bash
bash scripts/download_datasets.sh          # -> data/raw/data_aishell3
python -m training.preprocessing.import_aishell3 \
    --root data/raw/data_aishell3 --out data/manifest.jsonl

# quick smoke test: 5 utts per speaker
python -m training.preprocessing.import_aishell3 \
    --root data/raw/data_aishell3 --out data/manifest_small.jsonl \
    --limit-per-speaker 5
```

AISHELL-3 transcripts are emotion-neutral; emotion conditioning (stage 04)
needs an additional labeled corpus. The pipeline resamples the 44.1 kHz source
to 24 kHz at load time.

## Audit before training

Never feed a corpus to training before auditing it. Run a full manifest audit
first and review `data/reports/audit_report.md`:

```bash
# full audit incl. decoded peak/clipping/silence stats (slower, ~19 GB decode)
python -m training.preprocessing.audit_dataset \
    --manifest data/manifest.jsonl --out-dir data/reports --audio-stats \
    --expected-sample-rate 44100 --min-sec 0.5 --max-sec 30 \
    --min-utt-per-speaker 20

# optional: speaker-leakage check against a split json
#   {"speaker": {"SSB0001": "train", ...}, "utterance": {"id": "val", ...}}
python -m training.preprocessing.audit_dataset \
    --manifest data/manifest.jsonl --out-dir data/reports \
    --split data/splits/speaker_split.json --expect-speaker-disjoint
# or propose a speaker-disjoint split: --propose-split --val-speaker-count 20
```

The report covers: total + effective hours (anomalies excluded), actual speaker
count, per-speaker utterance/hour distribution and imbalance ratio, duration
p50/p95/p99, sample-rate/channel histograms, text missing rate and char/phoneme
lengths, audio peak / RMS-dBFS / silence / clipping, duplicate ids and texts,
speaker-leakage between splits, and flagged outliers. `--expected-sample-rate
44100` is only an audit parameter: source audio stays at its native rate and is
resampled to 24 kHz for training/vocoder/UE. Training parameters and the
train/val split are chosen only after this report is reviewed.

## Stage-1 scope

Stage 1 (AISHELL-3) targets: Chinese pronunciation naturalness, multi-speaker
timbre separation, prosody/pauses, and long-sentence stability. It is
**emotion-neutral** and does not demonstrate emotion cloning; emotion is a
separate corpus + stage 04 effort.

## Stage-1 pipeline

Training does not start until the four gates below pass: (1) alignment scripts,
(2) speaker split, (3) seen-speaker eval set, (4) 200-sample alignment check.

```bash
# 1. Build a manifest (AISHELL-3 importer above, or generic CSV)
python -m training.preprocessing.prepare_manifest \
    --metadata data/metadata.csv --wav-dir data/wavs --out data/manifest.jsonl

# 2. Audit and review data/reports/audit_report.md
python -m training.preprocessing.audit_dataset \
    --manifest data/manifest.jsonl --out-dir data/reports \
    --expected-sample-rate 44100 --audio-stats

# 3. Normalize: resample to 24k + capped loudness gain, keep internal silence
python -m training.preprocessing.normalize_audio \
    --manifest data/manifest.jsonl --out-manifest data/processed/manifest_norm.jsonl \
    --out-wav-dir data/processed/wavs --remove-clipped --trim --target-dbfs -27
# -> writes orig_sr / orig_peak / orig_rms_dbfs / applied_gain_db / trim offsets / duration

# 4. Speaker-disjoint split (178/20/20) + seen-speaker 5% + unseen-text ids
python -m training.preprocessing.split_dataset \
    --manifest data/processed/manifest_norm.jsonl \
    --out data/splits/stage1_split.json --seed 2026 \
    --n-train 178 --n-val 20 --n-test 20 --seen-val-ratio 0.05

# 5. Build an MFA corpus (pinyin or char), then run MFA with a Mandarin model
python -m training.alignment.prepare_mfa \
    --manifest data/processed/manifest_norm.jsonl --out-dir data/mfa/corpus --text-mode pinyin
mfa align data/mfa/corpus <mandarin_dictionary> <mandarin_acoustic_model> data/mfa/aligned

# 6. Validate alignment (random 200) + phone-set compatibility, then durations
python -m training.alignment.validate_alignment \
    --textgrid-dir data/mfa/aligned --manifest data/processed/manifest_norm.jsonl \
    --sample 200 --out data/reports/alignment_report.json
python -m training.alignment.convert_duration \
    --textgrid-dir data/mfa/aligned --manifest data/processed/manifest_norm.jsonl \
    --out data/alignment.jsonl --fps 93.75

# 7. Train stage 01 (acoustic)
python -m training.train --stage acoustic --config training/configs/acoustic_v1.yaml

# 8. Train stage 02 (vocoder) - only after the acoustic mel is stable
python -m training.train --stage vocoder --config training/configs/vocoder_v1.yaml

# 9. Export + validate ONNX
python -m export.onnx.export --config export/config.yaml
python -m export.validation.validate_onnx --onnx export/onnx/nano_acoustic.onnx
```

## Evaluation

Three separate reports, never mixed:

```bash
python -m training.evaluation.seen_speaker   --set seenval --checkpoint checkpoints/acoustic_v1.pt
python -m training.evaluation.unseen_text    --checkpoint checkpoints/acoustic_v1.pt
python -m training.evaluation.unseen_speaker            # reserved for Base 0.2
```

`unseen_speaker` is reserved: the learnable speaker-embedding table has no
vector for unseen speakers, so its results must not judge Stage-1 timbre.

## Data notes

- Audio timeline is preserved: internal silence stays, only capped leading/trailing
  trim; offsets are recorded in the manifest. Loudness uses one capped gain per
  utterance (not peak-normalize to 0.95) to keep dynamics and avoid lifting noise.
- `training/alignment/validate_alignment.py` also prints the MFA-vs-NanoG2P phone
  inventory diff (`mfa_only` / `nano_only`). The phone-set mapping must be settled
  there (initials, finals, tones, erhua, neutral tone, sil) before trusting
  duration alignment.
- Duration frames use boundary rounding at FPS = sample_rate / hop_length = 93.75
  so the per-phoneme frame sum always equals the mel frame count.
- The acoustic trainer currently derives durations from mel length as a
  placeholder; the output of `convert_duration.py` replaces this once the
  MFA-to-NanoG2P phone mapping is confirmed.
- Multi-speaker from day one: the acoustic path conditions on a speaker embedding.
  Stage-1 uses a learnable table; zero-shot cloning arrives with NanoSpeakerEncoder.
- Emotion tags are optional per-utterance (`emotion` field) and only feed
  `NanoProsody` once stage 04 data exists.
