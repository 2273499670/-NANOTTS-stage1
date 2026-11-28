# M4 Pre-Audit: NanoPhone rules + 200-sample review

Status: design/audit/tooling only. No NanoG2P, formal vocabulary, model, Dataset or Trainer change; no full MFA; no training.

## A — NanoPhone v1 key-rule review

- `nanophone_decision_record.md` — A′ decisions, freeze criteria, open items
- `nanophone_rule_decisions.json` — machine-readable decisions
- `time_semantics_report.md` / `.json` — 1:1 phone/token, role order, multi-phone onsets, `n` role counts, frame checks
- `neutral_allophone_review.csv` — 14 groups that must be listened to before freezing tone-5 merges

Key findings: 20/20 pilot 1:1; 0 role-order violations; `n` onset=2 / coda=32; 14 neutral groups pending acoustic review. Coverage is not acoustic equivalence.

## B — 200-sample human boundary review

- `review_200_selection.csv` / `.json` / `.md` — stratified 200-item list
- `review_bundle.json` — UI input; phones empty until full MFA
- `alignment_review.html` + `serve_review.py` — local waveform/audio reviewer
- `attach_alignment.py` — inject `alignment.jsonl` phone boundaries into the bundle
- `review_200_protocol.md` — sampling, review schema, acceptance gates, post-alignment backfill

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
