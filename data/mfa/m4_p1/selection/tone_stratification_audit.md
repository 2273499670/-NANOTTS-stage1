# M4-P1 Tone Stratification Audit (existing 1,000 selection)

The committed selection was produced before the `select_1000.py` tone fix.
This audit reports the actual tone distribution; **no re-selection or re-alignment was performed**.

| tone | corpus token share | selected token share | utterances containing |
|---|---|---|---|
| 1 | 21.0739% | 20.5479% | 882 |
| 2 | 23.557% | 23.3533% | 923 |
| 3 | 16.1182% | 16.3399% | 892 |
| 4 | 33.16% | 32.3763% | 948 |
| 5 | 6.0909% | 7.3825% | 602 |

## Primary tone of selected utterances

| primary tone | utterances |
|---|---|
| 1 | 201 |
| 2 | 211 |
| 3 | 88 |
| 4 | 491 |
| 5 | 9 |

## Notes

- `primary tone` = the most frequent tone among the utterance's pinyin tokens.
- The fixed `select_1000.py` now picks the tone quota evenly across primary tones 1-5;
  it is intended for future selections, not a re-run of this completed M4-P1 set.
