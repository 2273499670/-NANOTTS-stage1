# NanoPhone v1 — A′ Rule Decision Record

Status: **candidate / provisionally accepted; not frozen into training vocabulary.**
Baseline frozen for audit: `a9482f3` (NanoPhone design); this record is the M4 pre-audit addendum.

## Decisions

| ID | Rule | Decision | Evidence / constraint | Open item |
|---|---|---|---|---|
| D1 | Temporal unit = one MFA phone -> one NanoPhone token | **Provisionally accepted** | 20/20 pilot: 1:1 phone/token; 0 frame-sum failures; every phone frame >0 | Full-data check after MFA |
| D2 | Tone is fused into nucleus, not a separate duration-bearing token | **Provisionally accepted** | Tone is a property of MFA nucleus; no tone-only phone duration | Freeze with D1 after full alignment |
| D3 | `n` keeps one token, with `role` metadata (`onset`/`coda`) | **Accepted, pending acoustic check** | Pilot: `n` onset=2, coda=32; one token would otherwise hide role | Listen/compare onset vs coda `n`; do not split yet |
| D4 | Neutral allophones collapse to tone 5 | **NOT frozen** | 14 one-to-many groups (e.g. `a/a˧/a˩ -> a5`); coverage is not acoustic equivalence | Human listening of `neutral_allophone_review.csv` |
| D5 | Erhua = independent coda `ɻ` | **Provisionally accepted** | `wanr2 -> w a2 n ɻ`; `kuair4 -> kʰ w aj4 ɻ`; 20/20 pilot sequence | Full-data coda boundary review |
| D6 | `sil` / `spn` are temporal specials, not lexical phones | **Accepted** | Pilot frame sums include silence; no lexical mapping | None |
| D7 | `<unk>` on any unmapped phone; fail/flag, never silently drop | **Accepted** | 0 unmapped MFA / 0 unmapped lexicon phones | None |
| D8 | Sources: `standard` / `corpus` / `speaker_variant` / `manual_override` | **Accepted** | Audit separates 4 sources; no automatic promotion | Full source-policy implementation later |
| D9 | 200-sample human boundary review gate | **Required before training** | Selection and protocol produced; 20 `boundary_risk` slots are pre-alignment placeholders | Run after full MFA |

## Freeze criteria

NanoPhone v1 may be frozen only when:

1. D1/D2 pass a full-data sample check after MFA.
2. D3 has an acoustic comparison for `n` onset vs coda (same token acceptable if role metadata is retained).
3. D4 listening review confirms the 14 neutral groups are acoustically compatible, or groups are split.
4. 200 human boundary reviews pass the acceptance thresholds.
5. No unresolved mapping exceptions remain hidden; `<unk>` is enforced.

Until then, keep `nanophone_v1` as a candidate and do **not** wire it into the formal training vocabulary.

## Supporting evidence

- `time_semantics_report.md` / `.json`
- `neutral_allophone_review.csv`
- `review_200_protocol.md`
- `review_200_selection.md`
- `data/nanophone/nanophone_design_report.md`
- `data/nanophone/pilot20_nanophone_regression.md`

No model, Dataset, Trainer, NanoG2P or formal vocabulary changes; no full MFA; no training.
