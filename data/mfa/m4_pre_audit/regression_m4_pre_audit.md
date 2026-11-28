# M4 Pre-Audit Regression (Decision Confirmation)

Scope: decision confirmation, schema/UI updates, neutral/n review reports, 20-pilot and tooling regression. No NanoG2P/formal vocabulary/model/Dataset/Trainer changes; no full MFA; no training; no source audio/TextGrid edits.

## Decision status

| ID | Status |
|---|---|
| D1 | provisionally accepted |
| D2 | provisionally accepted |
| D3 | accepted; retain `n` role metadata |
| D4 | **not frozen**; 14 neutral allophone groups pending acoustic review |
| D5 | provisionally accepted |
| D6 | accepted |
| D7 | accepted |
| D8 | accepted |
| D9 | accepted; 200 review is a training gate |

## 20-pilot regression

- NanoPhone mapping: **1,920/1,920** corpus tokens; **144/144** MFA phone variants; **86/86** pilot phones.
- Phone sequence: **20/20**.
- Duration order: **20/20**.
- `sum(duration) == mel_frames`: **20/20**.
- 1:1 MFA phone → NanoPhone temporal token: **20/20**.
- Role-order violations: **0**.
- Multi-phone onset types/occurrences: **12 / 18**.
- `n` roles: **onset 2 / coda 32**.
- Neutral allophone groups: **14**; 20-pilot neutral nucleus occurrences: **20**.
- Frame failures: **0**; every phone frame positive: **yes**.
- Cases preserved: `chu1` (滁, `ʈʂʰ u1`), `pou1` (`pʰ ow1`), `shei3` (`ʂ ej3`), `wanr2` (`w a2 n ɻ`), `kuair4` (`kʰ w aj4 ɻ`), `hair2` (`x aj2 ɻ`), `me5` (`m ə5`), `de5` (`t ə5`).

## 200-sample selection

- **200/200** selected; **170** speakers.
- Categories: normal 24, polyphonic 24, neutral 22, erhua 22, tone_sandhi 22, speaker_variant 22, low_coverage 22, mfa_gap 22, boundary_risk 20.
- `pou1` and `shei3` explicitly included.
- 20 `boundary_risk` slots are pre-MFA placeholders; backfill after full MFA.
- Bundle schema uses `mfa_phones`, `human_phones`, `human_boundaries`; no overwrite of original alignment.

## Tooling checks

- UI JS syntax (`node --check`): **PASS**.
- Server `/health`: **200**.
- Server `/bundle`: **200**; 200 items.
- Audio Range request: **206 Partial Content**.
- UI HTML: **200**.
- `attach_alignment.py` on 20 pilot: **20/20** items got `mfa_phones`; `human_phones` / `human_boundaries` stayed empty and separate.
- `review_bundle.json` keys: `mfa_phones`, `human_phones`, `human_boundaries`, `phones_available`; old `phones` key removed.
- `boundary_anomaly_slot`: exactly **20** rows.

## Files

- `nanophone_decision_record.md`, `nanophone_rule_decisions.json`
- `time_semantics_report.md/.json`
- `neutral_allophone_review.md/.csv`
- `n_onset_coda_review.md/.csv`
- `review_200_protocol.md`
- `review_200_selection.csv/json/md`
- `review_bundle.json`
- `alignment_review.html`, `serve_review.py`, `attach_alignment.py`
- `select_review_200.py`, `verify_time_semantics.py`

## Constraints respected

- No NanoG2P change.
- No formal vocabulary change.
- No model/Dataset/Trainer change.
- No original audio/TextGrid modification.
- No full MFA.
- No formal training slices or duration.
- No training.
