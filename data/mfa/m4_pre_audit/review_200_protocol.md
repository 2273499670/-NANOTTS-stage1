# MFA 200-Utterance Human Boundary Review Protocol

Status: pre-audit plan + tooling. No full MFA, no training, no NanoG2P/vocabulary/model/Dataset/Trainer change, no source audio/TextGrid modification.

User-confirmed rules: D1/D2/D5 provisional; D3/D6/D7/D8/D9 accepted; D4 **not frozen**.

## 1. Work packages

| Package | Content | Deliverable |
|---|---|---|
| A | NanoPhone v1 key-rule review | `nanophone_decision_record.md`, `nanophone_rule_decisions.json`, `time_semantics_report.md`, `neutral_allophone_review.md/.csv`, `n_onset_coda_review.md/.csv` |
| B | 200-sample human boundary review | `review_200_selection.csv/json/md`, `review_bundle.json`, `alignment_review.html`, `serve_review.py`, `attach_alignment.py`, this protocol |

A decisions are recorded; D4 remains open. B must pass before training.

## 2. Sampling design

The 200 samples are **stratified**, not random-only. They exclude the 20 pilot utterances and use speaker diversity (170 speakers in the current selection).

| Category | Quota | Purpose |
|---|---:|---|
| `normal` | 24 | ordinary baseline; neutral/tone sandhi may occur; no erhua/strong poly/gap/boundary/speaker-variant flag |
| `polyphonic` | 24 | non-function-word multi-reading words / strong polyphonic chars |
| `neutral` | 22 | tone-5 reduced/short nuclei |
| `erhua` | 22 | coda ɻ boundary, duration, no rhyme absorption |
| `tone_sandhi` | 22 | corpus actual tone vs standard citation |
| `speaker_variant` | 22 | southern/accent-specific reading; must not pollute standard |
| `low_coverage` | 22 | rare tokens (frequency ≤5) |
| `mfa_gap` | 22 | official-missing/manual/corrected/erhua tokens; includes `pou1` and `shei3` |
| `boundary_risk` | 20 | **pre-alignment placeholders** for silence/trim/duration extremes |

`normal` deliberately allows common neutral/tone-sandhi because almost every natural utterance has some; those dimensions are covered by their own strata. `polyphonic` excludes high-frequency function words (的/了/一/不 etc.).

The 20 `boundary_risk` slots are **not** claimed to be actual MFA boundary anomalies. After full MFA they must be **backfilled** from validation metrics:

- zero/near-zero duration phone
- extremely short/long phone relative to phone class
- overlap or gap at a boundary
- low speech coverage or silence leakage
- alignment failure/quarantine
- manual override / erhua / neutral boundary drift

Keep the total at 200; record replacements in the review log.

## 3. Audio and UI

Source audio: existing normalized **24 kHz** WAVs in `NANO_TTS/data/processed/wavs/<id>.wav`. Do not re-normalize for review; do not commit WAVs.

Start the local reviewer:

```bash
python data/mfa/m4_pre_audit/serve_review.py
```

Open `http://127.0.0.1:8765/`.

The page supports:

- **whole-sentence playback**;
- **local playback** with A/B markers and A–B loop;
- waveform with playhead;
- separate **MFA original** boundaries and **human-confirmed** boundary markers;
- text, corpus pinyin, standard pypinyin, category, source flags and review focus;
- separate pronunciation / boundary / phone-sequence verdicts;
- `needs_relisten` and `unsegmentable`;
- reviewer note and boundary issues;
- export `alignment_review_decisions.json`.

For the current pre-MFA bundle, `mfa_phones` is empty and the UI shows **“MFA boundaries pending full MFA.”** The audio, whole/local playback and note fields are still usable. Boundary overlay becomes active after alignment injection.

### Original vs human-confirmed boundaries

- `mfa_phones` = original MFA/alignment boundaries, read-only in the UI.
- `human_phones` / `human_boundaries` = reviewer-confirmed points, stored separately.
- **Never overwrite the original alignment or TextGrid.**
- If the speech is not clearly segmentable, mark `boundary_verdict = unsegmentable` and do **not** invent precise timestamps.

After full MFA:

```bash
python data/mfa/m4_pre_audit/attach_alignment.py \
  --bundle data/mfa/m4_pre_audit/review_bundle.json \
  --alignment data/alignment.jsonl \
  --out data/mfa/m4_pre_audit/review_bundle.json
```

`attach_alignment.py` only fills `mfa_phones`; it must never overwrite `human_phones` or `human_boundaries`.

## 4. Review procedure

For each sample:

1. Play the whole sentence once without looking at boundaries.
2. Use local A–B playback for the questionable region.
3. Record **three separate verdicts**:
   - pronunciation correctness;
   - boundary correctness;
   - phone sequence correctness.
4. If boundaries are present, compare MFA original boundaries with the audible transitions.
5. If a boundary is unclear, use `needs_relisten` or `unsegmentable`; do not force a fake precision.
6. For a human-confirmed boundary, add a separate marker; do not edit `mfa_phones`.
7. Add reviewer note and boundary issues; export decisions JSON.

### Verdict values

- `pass` — usable as-is.
- `minor` — small issue, usable for Stage-1 but logged.
- `major` — wrong phone/boundary that could poison duration supervision; fix before training.
- `fail` — wrong pronunciation, missing/extra phone, or unusable alignment; quarantine.
- `needs_relisten` — ambiguous; second reviewer required.
- `unsegmentable` — boundary is not reliably identifiable; do not force arbitrary times. Allowed only for `boundary_verdict`.

`needs_relisten` is also a top-level boolean.

### Review record schema

```json
{
  "id": "SSBxxxx",
  "reviewer": "name",
  "date": "2026-11-28",
  "pronunciation_verdict": "pass|minor|major|fail|needs_relisten",
  "boundary_verdict": "pass|minor|major|fail|needs_relisten|unsegmentable",
  "phone_sequence_verdict": "pass|minor|major|fail|needs_relisten",
  "needs_relisten": false,
  "reviewer_note": "audible /s/ starts after marked boundary",
  "boundary_issues": [
    {
      "time": 1.234,
      "phone_index": 3,
      "phone_label": "a2",
      "error_type": "early_boundary|late_boundary|silence_leak|phone_crosses_syllable|wrong_phone|missing_phone|extra_phone|too_short|too_long|erhua_coda_merged|neutral_reduced|unknown_phone|unsegmentable",
      "note": "..."
    }
  ],
  "human_boundaries": [
    {"time": 1.240, "note": "human-confirmed onset of /s/"}
  ],
  "mfa_original": "read-only reference; not overwritten"
}
```

## 5. Acceptance thresholds

The 200-review gate passes only if:

- all **200/200** samples reviewed;
- **pronunciation**: no `major`/`fail`;
- **phone sequence**: no `major`/`fail`;
- **boundary**: ≥95% `pass`/`minor`; `unsegmentable` is tracked separately and not counted as pass;
- **no** `major`/`fail` in `erhua`, `neutral`, `mfa_gap`, or `manual_override` cases;
- **0** silent phone drops, 0 missing/extra phones;
- **0** `sum(duration) != mel_frames` (already enforced by `convert_duration`);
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
- `review_bundle.json` (`mfa_phones`, `human_phones`, `human_boundaries`)
- `alignment_review.html`, `serve_review.py`, `attach_alignment.py`
- exported `alignment_review_decisions.json` (after human review)
- backfill log (after full MFA)

No WAV is committed. No model/Dataset/Trainer/NanoG2P/formal vocabulary change; no full MFA; no training; no source audio/TextGrid modification.
