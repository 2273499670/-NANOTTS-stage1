# M4-P1 Alignment Quality (1,000 utterances)

Acceptance-fix version: timeline coverage is measured as the **union of intervals**, with gaps, overlaps and edge-uncovered time reported separately; word and phone labels are checked exactly.

- aligned: **1000/1000**; issues: none
- phone tokens: 29420; zero-duration: 0
- mean speech coverage: **0.928826**
- mean timeline union coverage: **1.0**
- mean gap: 0.0s (total 0.0s; utterances >10ms: 0)
- mean overlap: 0.0s (total 0.0s; utterances >10ms: 0)
- strict word sequence mismatches: **0**
- strict phone sequence mismatched utterances: **0** (tokens: 0)
- tone token counts: {'4': 3947, '1': 2505, '2': 2847, '3': 1992, '5': 900}

## By accent

| accent | utts | hours | phones | zero | speech cov | union cov | gap(s) | overlap(s) | word bad | phone bad | issues |
|---|---|---|---|---|---|---|---|---|---|---|---|
| north | 725 | 0.636 | 21568 | 0 | 0.9269 | 1.0 | 0.0 | 0.0 | 0 | 0 | {} |
| others | 9 | 0.008 | 333 | 0 | 0.9527 | 1.0 | 0.0 | 0.0 | 0 | 0 | {} |
| south | 266 | 0.225 | 7519 | 0 | 0.9333 | 1.0 | 0.0 | 0.0 | 0 | 0 | {} |

## Notes

- `timeline_union_cov` is the union length of all phone intervals (including silence) divided by audio duration; it is not the sum of durations.
- `gap_total` = leading + internal + trailing uncovered time; `overlap_total` is the summed overlap of intervals.
- Word labels are compared exactly and in order to the `.lab` pinyin tokens.
- For each word, the aligned phone tuple is compared exactly to the lexicon entry for that pinyin token.
- This analysis does not rerun MFA and does not generate official duration.
