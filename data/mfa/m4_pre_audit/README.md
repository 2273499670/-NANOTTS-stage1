# M4 Pre-Audit: NanoPhone rules + 200-sample review

Status: design/audit/tooling only. No NanoG2P, formal vocabulary, model, Dataset or Trainer change; no full MFA; no training; no source audio/TextGrid modification.

## A — NanoPhone v1 key-rule review

- `nanophone_decision_record.md` — confirmed D1–D9, freeze criteria, open items
- `nanophone_rule_decisions.json` — machine-readable decisions
- `time_semantics_report.md` / `.json` — 1:1 phone/token, role order, multi-phone onsets, `n` role counts, frame checks
- `neutral_allophone_review.md` / `.csv` — 14 D4 groups, all `pending_acoustic_review`
- `n_onset_coda_review.md` / `.csv` — D3 `n` role listening checklist

Confirmed: D1/D2/D5 provisional; D3/D6/D7/D8/D9 accepted; **D4 not frozen**.

## B — 200-sample human boundary review

- `review_200_selection.csv` / `.json` / `.md` — stratified 200-item list
- `review_bundle.json` — UI input; `mfa_phones` empty until full MFA
- `alignment_review.html` + `serve_review.py` — local reviewer
- `attach_alignment.py` — inject `alignment.jsonl` into `mfa_phones` only
- `review_200_protocol.md` — sampling, schema, acceptance gates, backfill
- `regression_m4_pre_audit.md` / `.json` — 20-pilot and tooling regression

UI supports whole-sentence playback, A–B local loop, separate pronunciation / boundary / phone-sequence verdicts, `needs_relisten`, `unsegmentable`, and separate **MFA original** vs **human-confirmed** boundaries. It never overwrites original alignment.

Start:

```bash
python data/mfa/m4_pre_audit/serve_review.py
# open http://127.0.0.1:8765/
```

After full MFA:

```bash
python data/mfa/m4_pre_audit/attach_alignment.py \
  --bundle data/mfa/m4_pre_audit/review_bundle.json \
  --alignment data/alignment.jsonl \
  --out data/mfa/m4_pre_audit/review_bundle.json
```

No WAV is committed. No model/training change.
