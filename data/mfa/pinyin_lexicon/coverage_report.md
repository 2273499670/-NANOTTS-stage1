# Corpus Pinyin -> IPA Lexicon Coverage

由 AISHELL-3 `content.txt` 的实际拼音（含非标准读音）+ MFA 词典构建。
**未改词典/音频/NanoG2P；只是新词表。**

- 不同拼音音节：**1920**；总 token：**997997**
- 精确命中 MFA 词典：**975823** (97.78%)
- base 回退（换声调）：**19772** (1.98%)
- 无法生成：**8** (0.00%)
- 音素不在声学模型：**0** 个音节

## 关键读音

| pinyin | IPA |
|---|---|
| chu1 | ʈʂʰ u˥ |
| chu2 | ʈʂʰ u˧˥ |
| si4 | s z̩˥˩ |
| e4 | ʔ o˥˩ |
| ca2 | tsʰ a˧˥ |
| sen3 | s ə˨˩˦ n |
| shen3 | ʂ ə˨˩˦ n |
| you2 | j ow˧˥ |
| wo2 | w o˧˥ |
| qi2 | tɕʰ i˧˥ |
| le5 | l ə |
| de5 | t ə |

## 无法生成 / 需人工的 Top

- `pou1`
- `shei3`

## 产物

- `data/mfa/pinyin_lexicon/corpus_pinyin_ipa.dict`（全量拼音→IPA）
- `data/mfa/pinyin_lexicon/coverage.csv` / `coverage_summary.json`

说明：IPA 由 MFA 词典的标准读音 + 声调替换/声母一致性生成；非标准音节的音素已尽量落在声学模型音素集内。
