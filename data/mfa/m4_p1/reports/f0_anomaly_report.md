# M4-P1 F0 Anomaly Report (review flags only)

- tokens analysed: **12191**
- status: **{'mismatch': 4786, 'match': 4383, 'too_short': 568, 'neutral': 900, 'ambiguous': 1554}**
- F0 is a weak heuristic on short syllables; flags are for human review, NOT verdicts.
- Corpus pinyin was never modified.

## Corpus tone x F0 guess

| corpus tone | 1 | 2 | 3 | 4 | ? |
|---|---|---|---|---|---|
| 1 | 2113 | 74 | 7 | 74 | 139 |
| 2 | 1638 | 381 | 47 | 230 | 403 |
| 3 | 616 | 26 | 15 | 626 | 504 |
| 4 | 1404 | 31 | 13 | 1874 | 508 |
| 5 | 232 | 65 | 11 | 349 | 243 |

## By accent

| accent | match | mismatch | ambiguous | neutral |
|---|---|---|---|---|
| north | 3245 | 3406 | 1197 | 650 |
| others | 39 | 67 | 18 | 4 |
| south | 1099 | 1313 | 339 | 246 |

## Notes

- The high mismatch count is dominated by the F0 heuristic's difficulty with short nuclei and by corpus tone sandhi/annotation.
- Use this as a review queue, not as a data-quality rate. Full per-token flags: `quality/f0_flags.csv`.
