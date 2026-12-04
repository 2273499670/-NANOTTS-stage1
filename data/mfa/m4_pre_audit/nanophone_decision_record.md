# NanoPhone v1 — A′ Rule Decision Record

Status: **candidate; D1/D2/D5 provisionally accepted; D3/D6/D7/D8/D9 accepted; D4 NOT frozen.**
Baseline frozen for audit: `a9482f3`; pre-audit confirmation commit: `57e41e8`.
User confirmation: 2026-11-28.

## Confirmed decisions

| ID | Rule | Decision | Evidence / constraint | Open item |
|---|---|---|---|---|
| D1 | One MFA phone → one NanoPhone temporal token | **Provisionally accepted** | 20/20 pilot 1:1; 0 frame-sum failures; every phone frame >0 | Full-data check after MFA |
| D2 | Tone fused into nucleus; no separate duration-bearing tone token | **Provisionally accepted** | Tone is a property of MFA nucleus; no tone-only phone duration | Freeze with D1 after full alignment |
| D3 | `n` keeps one token, with required `role` metadata (`onset`/`coda`) | **Accepted** | Pilot: `n` onset=2, coda=32; one token would otherwise hide role | Acoustic onset/coda comparison; do not split token yet |
| D4 | Neutral allophones collapse to tone 5 | **NOT frozen** | 14 one-to-many groups; coverage is not acoustic equivalence | Human listening of all 14 groups |
| D5 | Erhua = independent coda `ɻ` | **Provisionally accepted** | `wanr2 -> w a2 n ɻ`; `kuair4 -> kʰ w aj4 ɻ`; 20/20 pilot sequence | Full-data coda boundary review |
| D6 | `sil` / `spn` are special temporal tokens, not lexical phones | **Accepted** | Pilot frame sums include silence; no lexical mapping | None |
| D7 | `<unk>` on any unmapped phone; fail/flag, never silently drop | **Accepted** | 0 unmapped MFA / 0 unmapped lexicon phones | None |
| D8 | Preserve sources: `standard` / `corpus` / `speaker_variant` / `manual_override` | **Accepted** | Audit separates 4 sources; no automatic promotion | Implementation later; no formal vocabulary change now |
| D9 | 200-sample human boundary review is a training gate | **Accepted** | Selection/protocol/UI ready; 20 boundary slots are pre-alignment placeholders | Run after full MFA |

## D4 is explicitly not frozen

All 14 neutral allophone groups remain `pending_acoustic_review`.

- Do **not** infer acoustic equivalence from mapping coverage.
- Do **not** collapse them in a formal training vocabulary yet.
- Review `neutral_allophone_review.csv` / `neutral_allophone_review.md`.
- If listening shows incompatible realizations, split the group or keep multiple nucleus tokens.

## Freeze criteria

NanoPhone v1 may be frozen only when:

1. D1/D2 pass a full-data sample check after MFA.
2. D3 has an acoustic comparison for `n` onset vs coda; the single token may remain only if role metadata is retained.
3. D4 listening review confirms the 14 groups are acoustically compatible, or they are split.
4. D9 200/200 human reviews pass the acceptance thresholds.
5. No unresolved mapping exceptions remain hidden; `<unk>` is enforced.

Until then, keep `nanophone_v1` as a candidate and do **not** wire it into the formal training vocabulary.

## Supporting evidence

- `time_semantics_report.md` / `.json`
- `neutral_allophone_review.md` / `.csv`
- `n_onset_coda_review.md` / `.csv`
- `review_200_protocol.md`
- `review_200_selection.md`
- `data/nanophone/nanophone_design_report.md`
- `data/nanophone/pilot20_nanophone_regression.md`

No model, Dataset, Trainer, NanoG2P, formal vocabulary, source audio or TextGrid changes; no full MFA; no training.
