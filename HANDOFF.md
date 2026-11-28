# NANOTTS — Project Handoff

Last updated: 2026-11-28

## What this is

NANOTTS is a non-autoregressive, multi-speaker Mandarin TTS project:

```
text -> NanoTextFrontend -> NanoProsody (+ NanoSpeakerEncoder)
     -> NanoAcoustic (mel) -> NanoVocoder (24 kHz PCM) -> ONNX -> UE NNE
```

The repo contains the Python training/preprocessing/alignment code, the model
definitions, the evaluation/export code, the small C# console host, and the
curated reports/lexicons from the Stage-1 data work. **No audio, raw corpora,
checkpoints or ONNX models are included.**

## Current status (important)

The Stage-1 data pipeline has moved from **standard pypinyin + char-mode MFA**
to **AISHELL-3 actual corpus pinyin + pinyin-mode MFA**:

- AISHELL-3 `content.txt` records the pronunciation actually spoken (word-level
  pinyin, including erhua and colloquial/non-standard readings), e.g.
  `滁 chu1` instead of standard `chu2`, `玩儿 wanr2`, `点儿 dianr3`.
- A generated pinyin->IPA lexicon + the MFA Mandarin v3 acoustic model align the
  actual pronunciation. This avoids discarding accented speakers/utterances.
- The deprecated isolation route (Policy A1) and the old M3 slicing workbench
  are not the active path.

### M4-P1 result (1,000 utterances)

- 200 base + 800 stratified; **218 speakers**, ~0.87 h.
- Pinyin token coverage: **1722/1920 distinct (89.69%)** and
  **99.1477% of token occurrences** (two different metrics). `pou1` and `shei3`
  are covered.
- Lexicon validation: **0 OOV, 0 invalid phones, 0 tone mismatches, 0 initial mismatches**.
  - manual additions: `pou1 -> pʰ ow˥`, `shei3 -> ʂ ej˨˩˦`
  - corrected initial errors: `sha4`, `sa3`, `chuai1`
  - 244 erhua/colloquial tokens are absent from the official pinyin dictionary
    but are covered by the generated lexicon (listed in
    `data/mfa/m4_p1/lexicon/official_vs_ours.csv`).
- Alignment: **1000/1000**, 0 OOV, 0 issues, 0 zero-duration phones,
  mean speech coverage **0.928826**.
  - timeline **union** coverage **1.0**, total gap **0.0 s**, total overlap **0.0 s**
  - strict word-label sequence mismatches: **0**
  - strict per-word phone-sequence mismatches: **0**
- F0 flags: 12,191 syllables analysed; these are **review flags only** (the
  heuristic is weak on short nuclei/tone sandhi). No pinyin was modified.
- Manual boundary reference: a 100-sentence workbench is prepared, but the
  **human reference boundaries are still pending**. The interim automatic
  valley proxy vs MFA is 13.53 ms mean start error / 34.44 ms mean end error.

## M4-P1 acceptance fixes (branch `m4p1-acceptance-fixes`)

1. Added `integrity/execution_manifest.json`: hashes of **22 execution scripts**
   and **38 artifacts**, plus 1,000 lab / 1,000 TextGrid aggregates. The original
   baseline freeze is unchanged.
2. Replaced sum-of-durations timeline coverage with **interval-union coverage**
   plus explicit gap/overlap/edge-uncovered metrics (still 1.0, 0 gap, 0 overlap).
3. Added **strict word sequence** and **strict per-word phone sequence** checks
   against the `.lab` tokens and the lexicon (both 0 mismatches).
4. Fixed `select_1000.py` tone stratification (real primary-tone picker). The
   committed 1,000 set was **not re-selected** because that would require
   re-alignment; its actual primary-tone distribution is audited in
   `selection/tone_stratification_audit.md` (tone4 491, tone2 211, tone1 201,
   tone3 88, tone5 9 — unbalanced, as expected from the pre-fix quota).
5. Added `manual_workbench/template.html`; `build_manual_100.py` no longer depends
   on a temp file. Audio remains local/omitted.
6. Unified `PIPELINE_STATUS.md` and this HANDOFF (pou1/shei3 fixed; M4-P1 complete
   pending human boundary acceptance).

Full 88,030 alignment, official duration, training and model changes have
**not** been run.

## Where to look

| Topic | File |
|---|---|
| Pipeline status / stage table | `data/reports/PIPELINE_STATUS.md` |
| M4-P1 main report | `data/mfa/m4_p1/reports/m4_p1_report.md` |
| Execution manifest (all scripts) | `data/mfa/m4_p1/integrity/execution_manifest.json` |
| Dictionary coverage | `data/mfa/m4_p1/reports/dictionary_coverage_report.md` |
| Phone/mapping differences | `data/mfa/m4_p1/reports/phone_diff_report.md` |
| Quality by speaker/accent | `data/mfa/m4_p1/reports/quality_by_speaker_accent.md` |
| F0 review flags | `data/mfa/m4_p1/reports/f0_anomaly_report.md` |
| Manual boundary status | `data/mfa/m4_p1/reports/manual_boundary_error_report.md` |
| Data integrity / hashes | `data/mfa/m4_p1/reports/data_integrity_report.md` |
| Tone stratification audit | `data/mfa/m4_p1/selection/tone_stratification_audit.md` |
| Accent audit (original corpus) | `data/reports/accent_audit/accent_audit_report.md` |
| Full pinyin->IPA lexicon | `data/mfa/m4_p1/lexicon/corpus_pinyin_ipa.dict` |
| Selection (1,000) | `data/mfa/m4_p1/selection/selection_1000.json` |
| Quality JSON | `data/mfa/m4_p1/quality/alignment_report.json` |
| Baseline hashes | `data/mfa/m4_p1/baseline/` |

## What is missing from this repo (on purpose)

- `data/raw/` (AISHELL-3, ~19 GB)
- processed 24 kHz wavs and 88k manifests
- MFA corpora / aligned TextGrids / audio
- the M4-P1 manual workbench audio and `waveform_data.js`
- checkpoints, ONNX exports, `.venv`, `.idea`, build output

To reproduce the data stages, download AISHELL-3 and run the preprocessing,
accent audit and pinyin-mode alignment scripts. The small curated JSON/CSV/MD
artifacts are included so the reasoning, counts and decisions are auditable.

## Reproduce (high level)

```bash
# 1. environment
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. data
bash scripts/download_datasets.sh
python -m training.preprocessing.import_aishell3 \
    --root data/raw/data_aishell3 --out data/manifest.jsonl
python -m training.preprocessing.audit_dataset \
    --manifest data/manifest.jsonl --out-dir data/reports --expected-sample-rate 44100 --audio-stats
python -m training.preprocessing.normalize_audio \
    --manifest data/manifest.jsonl --out-manifest data/processed/manifest_norm.jsonl \
    --out-wav-dir data/processed/wavs --remove-clipped --trim --target-dbfs -27
python -m training.preprocessing.split_dataset \
    --manifest data/processed/manifest_norm.jsonl \
    --out data/splits/stage1_split.json --seed 2026 \
    --n-train 178 --n-val 20 --n-test 20 --seen-val-ratio 0.05

# 3. pinyin-mode alignment (M4-P1 scripts are in data/mfa/m4_p1/baseline/scripts)
#    build pinyin->IPA lexicon, build the selected corpus, then:
mfa align <corpus> data/mfa/m4_p1/lexicon/corpus_pinyin_ipa.dict \
    mandarin_mfa <aligned_out> --ignore_oovs --no_tokenization --num_jobs 2 --clean
```

The exact M4-P1 selection / lexicon / analysis scripts are preserved in
`data/mfa/m4_p1/baseline/scripts/`.

## Deprecated / not used

- `data/mfa/m3_human_review/` — old M3 slicing workbench (standard pypinyin +
  char-mode MFA). Omitted from this repo; marked deprecated.
- Policy A1 filtered split (`manifest_stage1A`, `stage1_split_accentA`) —
  optional fallback only; not the active path.
- Standard-pypinyin char-mode alignment as the training target.

## Open decisions

1. Complete the 100-sentence **human** boundary reference and compare with MFA.
2. Review F0 mismatch/ambiguous flags (flags only; no automatic corrections).
3. Decide whether to run the full 88,030 pinyin-mode alignment (M4).
4. Decide inference policy: standard Mandarin vs faithful dataset accent
   (accent conditioning / dual frontend).

## Constraints

- Do not modify the official MFA dictionary or NanoG2P.
- Do not run full alignment / official duration / training without approval.
- Keep original audio, manifests and splits untouched; write new artifacts.
