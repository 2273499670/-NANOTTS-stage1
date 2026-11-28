# M4-P1 Alignment Quality (1,000 utterances)

- aligned: **1000/1000**; issues: none
- phone tokens: 29420; zero-duration: 0
- mean speech coverage: 0.9288; timeline: 1.0
- tone token counts: {'4': 3947, '1': 2505, '2': 2847, '3': 1992, '5': 900}

## By accent

| accent | utts | hours | phones | zero | mean cov | timeline | issues |
|---|---|---|---|---|---|---|---|
| north | 725 | 0.636 | 21568 | 0 | 0.9269 | 1.0 | {} |
| others | 9 | 0.008 | 333 | 0 | 0.9527 | 1.0 | {} |
| south | 266 | 0.225 | 7519 | 0 | 0.9333 | 1.0 | {} |

## Notes

- Corpus pinyin (actual pronunciation) + generated pinyin->IPA lexicon; no OOV in this run.
- Word-level pinyin is preserved; word count is compared to the pinyin lab token count.
- This is not the full 88,030 alignment and no official duration is generated.
