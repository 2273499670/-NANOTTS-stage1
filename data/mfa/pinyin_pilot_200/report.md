# Pinyin-mode Alignment Pilot (200 utterances)

使用 AISHELL-3 `content.txt` 的实际拼音（含方言/非标准读音）+ 生成的拼音→IPA 词表对齐；**不隔离数据**。

- aligned: **200/200**
- issue counts: {'low_coverage': 1}
- mean phones/utt: 24.91; zero-duration total: 0; max phone: 0.52s
- mean speech coverage: 0.9229; mean timeline coverage: 1.0

## 对比

| mode | aligned | note |
|---|---|---|
| char A (standard dict) | 160/200 | OOV 40 句被忽略 |
| char C (G2P add_words) | 200/200 | 标准读音 + G2P 补词 |
| pinyin (actual) | 200/200 | 实际拼音，无需 G2P/隔离 |

## 「滁」

- `SSB03090402` 的 `chu1` 对齐为 `ʈʂʰ u˥`（tone1），与音频 F0（平）一致；char 模式为 `u˧˥`（tone2，错误）。

## 注意

- corpus 拼音的声调也可能是变调/标注约定（如本句「起」标 `qi2`，F0 不明确），建议后续对声调用 F0 做二次校验/人工复核。
- 本节只做 200 句验证；未跑全量、未生成正式 Duration。
