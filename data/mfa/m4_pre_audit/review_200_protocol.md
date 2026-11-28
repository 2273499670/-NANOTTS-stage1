# MFA 200-Utterance Human Boundary Review Protocol

Status: pre-audit plan + tooling. No full MFA, no training, no NanoG2P/vocabulary/model/Dataset/Trainer change.

## 1. Work packages

| Package | Content | Deliverable |
|---|---|---|
| A | NanoPhone v1 key-rule review | `nanophone_decision_record.md`, `nanophone_rule_decisions.json`, `time_semantics_report.md`, `neutral_allophone_review.csv` |
| B | 200-sample human boundary review | `review_200_selection.csv/json/md`, `review_bundle.json`, `alignment_review.html`, `serve_review.py`, this protocol |

A must be reviewed before B results are used to freeze rules. Both must pass before training.

## 2. Sampling design

The 200 samples are **stratified**, not random-only. They exclude the 20 pilot utterances and use speaker diversity (170 speakers in the current selection).

| Category | Quota | Purpose |
|---|---:|---|
| `normal` | 24 | ordinary baseline; neutral/tone sandhi may occur, but no erhua/strong poly/gap/boundary/speaker-variant flag |
| `polyphonic` | 24 | non-function-word multi-reading words / strong polyphonic chars |
| `neutral` | 22 | tone-5 reduced/short nuclei |
| `erhua` | 22 | coda ɻ boundary, duration, no rhyme absorption |
| `tone_sandhi` | 22 | corpus actual tone vs standard citation |
| `speaker_variant` | 22 | southern/accent-specific reading; must not pollute standard |
| `low_coverage` | 22 | rare tokens (frequency ≤5) |
| `mfa_gap` | 22 | official-missing/manual/corrected/erhua tokens |
| `boundary_risk` | 20 | **pre-alignment placeholders** for silence/trim/duration extremes |

`normal` deliberately allows common neutral/tone-sandhi because almost every natural utterance has some; those dimensions are covered by their own strata. `polyphonic` excludes high-frequency function words (的/了/一/不 etc.) so it targets genuine lexical multi-reading cases.

The 20 `boundary_risk` slots are **not** claimed to be actual MFA boundary anomalies. After full MFA they must be **backfilled** from validation metrics:

- zero/near-zero duration phone
- extremely short/long phone relative to phone class
- overlap or gap at a boundary
- low speech coverage or silence leakage
- alignment failure/quarantine
- manual override / erhua / neutral boundary drift

Keep the total at 200; record the replacement in the review log.

## 3. Audio and UI

Source audio: existing normalized **24 kHz** WAVs in `NANO_TTS/data/processed/wavs/<id>.wav`. Do not re-normalize for review; do not commit WAVs.

Start the local reviewer:

```bash
python data/mfa/m4_pre_audit/serve_review.py
```

Open `http://127.0.0.1:8765/`.

The page:

- loads `review_bundle.json` (200 items)
- plays the 24 kHz audio
- draws a waveform
- shows text, corpus pinyin, standard pypinyin, category, source flags and review focus
- overlays phone boundaries **if** `phones` is populated (after full MFA / backfill)
- records verdict, severity, boundary issues and notes in `localStorage`
- exports `alignment_review_decisions.json`

For the current pre-MFA bundle, `phones` is empty and the UI shows **“boundaries pending full MFA.”** The audio/waveform/text review is still usable; boundary overlays become active after alignment data is injected:

```bash
python data/mfa/m4_pre_audit/attach_alignment.py \
  --bundle data/mfa/m4_pre_audit/review_bundle.json \
  --alignment data/alignment.jsonl \
  --out data/mfa/m4_pre_audit/review_bundle.json
```

## 4. Review procedure

For each sample:

1. Listen end-to-end once without looking at boundaries.
2. Listen again with waveform; check onset/rhyme/coda and silence.
3. If boundaries are present, verify:
   - each phone boundary matches the audible transition;
   - no phone crosses a syllable boundary;
   - silence is not assigned to a phone (and vice versa);
   - `ɻ` coda is separate for erhua;
   - neutral nucleus is not over-extended;
   - manual/corrected tokens keep the intended phones.
4. Mark verdict and severity; add boundary issues with timestamps.
5. Export decisions JSON; do not edit the source selection.

### Verdicts

- `pass` — usable as-is.
- `minor` — small boundary error, usable for Stage-1 but logged.
- `major` — wrong phone/boundary that could poison duration supervision; fix before training.
- `fail` — wrong pronunciation, missing/extra phone, or unusable alignment; quarantine.
- `needs_relisten` — ambiguous; second reviewer required.

### Boundary record schema

```json
{
  "id": "SSBxxxx",
  "reviewer": "name",
  "date": "2026-11-28",
  "verdict": "pass|minor|major|fail|needs_relisten",
  "severity": "none|low|medium|high",
  "phone_index": 3,
  "phone_label": "a2",
  "boundary": 1.234,
  "error_type": "early_boundary|late_boundary|silence_leak|phone_crosses_syllable|wrong_phone|missing_phone|extra_phone|too_short|too_long|erhua_coda_merged|neutral_reduced|unknown_phone",
  "notes": "audible /s/ starts after marked boundary",
  "needs_relisten": false
}
```

## 5. Acceptance thresholds

The 200-review gate passes only if:

- all **200/200** samples reviewed (no skipped items);
- **≥95%** are `pass` or `minor`;
- **no** `major`/`fail` in `erhua`, `neutral`, `mfa_gap`, or `manual_override` cases;
- **0** silent phone drops, 0 missing/extra phones;
- **0** `sum(duration) != mel_frames` cases (already enforced by `convert_duration`);
- boundary error rate **<2%** of phones;
- all `needs_relisten` adjudicated by a second reviewer.

If the gate fails: re-align/quarantine the affected utterances, update the selection/backfill, and repeat. **Do not start training.**

## 6. 20-pilot dry run

The existing 20 pilot is the dry run:

- phone/token 1:1: **20/20**
- role order violations: **0**
- `sum(duration) == mel_frames`: **20/20**
- unmapped phones: **0**
- key cases: `chu1` (滁), `pou1`, `shei3`, erhua, neutral preserved.

This proves format/tooling, not boundary correctness; the 200-review is still required.

## 7. Outputs

- `review_200_selection.csv` / `.json` / `.md`
- `review_bundle.json`
- `alignment_review.html`, `serve_review.py`, `attach_alignment.py`
- exported `alignment_review_decisions.json` (after human review)
- backfill log (after full MFA)

No WAV is committed. No model/Dataset/Trainer/NanoG2P/formal vocabulary change; no full MFA; no training.
