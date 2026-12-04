# AISHELL-3 Pronunciation Audit (NanoPhone v1 input)

- utterances: **88035**; speakers: **218**
- corpus token occurrences: **997997**; unique tokens: **1920**
- unique word pronunciations: **10893**; unique words: **4501**
- word pronunciation differences (corpus vs standard pypinyin): **6831** rows / **83778** occurrences (**8.39%**)
- erhua tokens: **218** / **1805** occurrences
- neutral-tone tokens: **246** / **60787** occurrences
- polyphonic characters: **2464**; multi-reading words: **2491**
- speaker-variant candidates: **2374** rows / **13993** occurrences
- MFA lexicon gaps/manual/corrected: **249** tokens (official missing 244, manual 2, corrected 3)
- rows marked for review: **6838**

Tables: `pronunciation_audit.csv` (word level), `pronunciation_audit_tokens.csv` (token level), `erhua_tokens.csv`, `neutral_tokens.csv`, `polyphonic_chars.csv`, `multi_reading_words.csv`, `speaker_variant_candidates.csv`, `mfa_lexicon_gaps.csv`.

## Top corpus-vs-standard differences

| word | corpus | standard | count | source | south share |
|---|---|---|---|---|---|
| 一 | yi4 | yi1 | 5428 | corpus_variant | 0.259 |
| 一 | yi2 | yi1 | 4591 | corpus_variant | 0.26 |
| 不 | bu2 | bu4 | 3188 | corpus_variant | 0.268 |
| 有 | you2 | you3 | 2806 | speaker_variant_candidate | 0.643 |
| 为 | wei2 | wei4 | 2739 | corpus_variant | 0.246 |
| 什 | shen3 | shen2 | 1739 | speaker_variant_candidate | 0.841 |
| 我 | wo2 | wo3 | 1561 | corpus_variant | 0.351 |
| 五 | wu2 | wu3 | 1068 | corpus_variant | 0.16 |
| 百 | bai2 | bai3 | 1057 | corpus_variant | 0.136 |
| 子 | zi3 | zi5 | 1033 | corpus_variant | 0.283 |
| 可 | ke2 | ke3 | 939 | corpus_variant | 0.247 |
| 九 | jiu2 | jiu3 | 907 | corpus_variant | 0.258 |
| 曲 | qu3 | qu1 | 835 | corpus_variant | 0.442 |
| 你 | ni2 | ni3 | 785 | corpus_variant | 0.316 |
| 点 | dian2 | dian3 | 785 | corpus_variant | 0.172 |
| 给 | gei2 | gei3 | 781 | corpus_variant | 0.268 |
| 影 | ying2 | ying3 | 740 | corpus_variant | 0.174 |
| 调 | tiao2 | diao4 | 731 | corpus_variant | 0.315 |
| 得 | de5 | de2 | 725 | corpus_variant | 0.232 |
| 产 | chan2 | chan3 | 715 | corpus_variant | 0.206 |
| 行 | hang2 | xing2 | 627 | corpus_variant | 0.201 |
| 保 | bao2 | bao3 | 582 | corpus_variant | 0.292 |
| 管 | guan2 | guan3 | 580 | corpus_variant | 0.2 |
| 所 | suo2 | suo3 | 571 | corpus_variant | 0.235 |
| 应 | ying4 | ying1 | 565 | corpus_variant | 0.207 |

## Notes

- `standard_pypinyin` uses pypinyin TONE3 with neutral tone 5; it is a reference, not ground truth.
- Corpus pronunciation is AISHELL-3 content.txt actual word-level annotation.
- `speaker_variant_candidate` is heuristic: corpus != standard and ≥50% occurrences from south-accent speakers.
- Erhua detection uses a token base ending in `r` (e.g. `wanr2`, `kuair4`), not the character 儿 alone.
- No corpus special reading is promoted into the standard dictionary; source labels are preserved.
- MFA IPA is from the generated corpus-pinyin IPA lexicon, not from a character dictionary.
