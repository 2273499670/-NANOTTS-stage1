# AISHELL-3 口音/方言读音审计（全量 88,030）

数据来源：AISHELL-3 `content.txt` 的**逐字拼音** vs 标准 `pypinyin` 异读集合。
这不是 MFA 对齐结果；即使说话人读成方言音，转录拼音也会记录下来，因此能直接发现非标准读音。

## 总体
- 说话人 **218**，语句 **88030**，时长 **69.53 h**
- 汉字 token **996171**；非标准读音 **49480（4.97%）**
- 其中声调偏移 **39383**，声母/韵母偏移 **10097**
- 含至少一个非标准读音的语句 **34399（39.08%）**

## 按官方 accent 标签

| accent | speakers | utts | hours | chars | nonstd | rate | tone_rate | seg_rate |
|---|---|---|---|---|---|---|---|---|
| north | 165 | 64776 | 51.94 | 740470 | 30422 | 4.11% | 3.71% | 0.39% |
| south | 51 | 22331 | 16.85 | 244410 | 18628 | 7.62% | 4.71% | 2.92% |
| others | 2 | 923 | 0.75 | 11291 | 430 | 3.81% | 3.34% | 0.47% |

## 按 split

| split | speakers | utts | hours | nonstd | rate | tone_rate | seg_rate | accent 组成 |
|---|---|---|---|---|---|---|---|---|
| seenval | 178 | 3558 | 2.825 | 1960 | 4.84% | 3.93% | 0.91% | south:777 / north:2735 / others:46 |
| test | 20 | 8807 | 6.621 | 5440 | 5.58% | 4.04% | 1.54% | south:4670 / north:4137 |
| train | 178 | 67628 | 53.656 | 36982 | 4.82% | 3.94% | 0.87% | south:14802 / north:51949 / others:877 |
| val | 20 | 8037 | 6.433 | 5098 | 5.65% | 3.96% | 1.69% | south:2082 / north:5955 |

## 说话人分层（按 seg_rate = 声母/韵母偏移率）

- {'high': 20, 'mid': 53, 'low': 145}（low <0.5%，mid 0.5–3%，high ≥3%）
- 声调偏移率（tone_rate）另列；`tone_high` = tone_rate ≥ 4.5%

### 分组（accent + seg_tier）

| group | speakers | hours | seg_rate | tone_rate | rate |
|---|---|---|---|---|---|
| north_high | 1 | 0.148 | 3.68% | 3.92% | 7.60% |
| north_low | 133 | 41.142 | 0.24% | 3.67% | 3.91% |
| north_mid | 31 | 10.65 | 0.94% | 3.88% | 4.82% |
| others_low | 1 | 0.315 | 0.11% | 3.42% | 3.53% |
| others_mid | 1 | 0.43 | 0.82% | 3.26% | 4.08% |
| south_high | 19 | 6.521 | 6.01% | 4.97% | 10.97% |
| south_low | 11 | 3.485 | 0.31% | 4.15% | 4.46% |
| south_mid | 21 | 6.842 | 1.61% | 4.78% | 6.39% |

### 声母/韵母偏移最高（前 15，最像方言）

| speaker | accent | group | seg% | tone% | top patterns |
|---|---|---|---|---|---|
| SSB1056 | south | south_high | 11.83% | 5.06% | 有:you3->you2(tone)x79; 什:shen2->sen3(segmental)x48; 什:shen2->shen3(tone)x30; 是:shi4->si4(segmental)x28; 首:shou3->sou3(segmental)x25 |
| SSB1341 | south | south_high | 8.69% | 3.07% | 资:zi1->zhi1(segmental)x30; 司:si1->shi1(segmental)x21; 自:zi4->zhi4(segmental)x18; 债:zhai4->zai4(segmental)x15; 融:rong2->yong2(segmental)x13 |
| SSB1100 | south | south_high | 8.28% | 3.66% | 查:cha2->ca2(segmental)x23; 什:shen2->sen2(segmental)x13; 是:shi4->si4(segmental)x12; 我:wo3->wo2(tone)x11; 你:ni3->ni2(tone)x9 |
| SSB1136 | south | south_high | 7.34% | 6.34% | 有:you3->you2(tone)x49; 什:shen2->shen3(tone)x44; 是:shi4->si4(segmental)x19; 二:er4->e4(segmental)x19; 这:zhe4->ze4(segmental)x10 |
| SSB0139 | south | south_high | 7.06% | 6.54% | 有:you3->you2(tone)x84; 什:shen2->shen3(tone)x65; 我:wo3->wo2(tone)x36; 是:shi4->si4(segmental)x25; 什:shen2->sen3(segmental)x20 |
| SSB0149 | south | south_high | 6.74% | 3.09% | 苏:su1->shu1(segmental)x13; 赛:sai4->shai4(segmental)x11; 站:zhan4->zan4(segmental)x8; 二:er4->e4(segmental)x8; 五:wu3->wu2(tone)x6 |
| SSB0716 | south | south_high | 6.05% | 5.42% | 有:you3->you2(tone)x79; 什:shen2->shen3(tone)x55; 是:shi4->si4(segmental)x28; 什:shen2->sen3(segmental)x18; 十:shi2->si2(segmental)x14 |
| SSB0623 | south | south_high | 5.83% | 6.27% | 有:you3->you2(tone)x85; 什:shen2->shen3(tone)x77; 二:er4->e4(segmental)x20; 首:shou3->sou3(segmental)x10; 城:cheng2->chen2(segmental)x8 |
| SSB0193 | south | south_high | 5.67% | 5.02% | 有:you3->you2(tone)x54; 什:shen2->sen3(segmental)x29; 什:shen2->shen3(tone)x22; 三:san1->sang1(segmental)x19; 我:wo3->wo2(tone)x14 |
| SSB0299 | south | south_high | 5.50% | 7.43% | 什:shen2->shen3(tone)x84; 有:you3->you2(tone)x83; 二:er4->e4(segmental)x29; 搜:sou1->shou1(segmental)x20; 我:wo3->wo2(tone)x15 |
| SSB1131 | south | south_high | 5.44% | 6.39% | 有:you3->you2(tone)x84; 什:shen2->shen3(tone)x76; 给:gei3->gei2(tone)x30; 你:ni3->ni2(tone)x16; 这:zhe4->ze4(segmental)x14 |
| SSB1115 | south | south_high | 5.32% | 5.92% | 有:you3->you2(tone)x78; 什:shen2->shen3(tone)x68; 我:wo3->wo2(tone)x10; 年:nian2->lian2(segmental)x9; 司:si1->shi1(segmental)x8 |
| SSB0379 | south | south_high | 5.08% | 5.96% | 有:you3->you2(tone)x84; 什:shen2->shen3(tone)x79; 二:er4->e4(segmental)x18; 唱:chang4->cang4(segmental)x18; 这:zhe4->ze4(segmental)x15 |
| SSB1846 | south | south_high | 5.00% | 5.82% | 什:shen2->shen3(tone)x27; 有:you3->you2(tone)x26; 是:shi4->si4(segmental)x5; 这:zhe4->ze4(segmental)x4; 二:er4->e4(segmental)x4 |
| SSB1555 | south | south_high | 4.57% | 2.85% | 广:guang3->guang2(tone)x17; 苏:su1->shu1(segmental)x15; 产:chan3->can3(segmental)x12; 者:zhe3->ze3(segmental)x7; 二:er4->a4(segmental)x7 |

### 总非标准率最高（前 10）

| speaker | accent | group | rate | seg% | tone% |
|---|---|---|---|---|---|
| SSB1056 | south | south_high | 16.89% | 11.83% | 5.06% |
| SSB1136 | south | south_high | 13.68% | 7.34% | 6.34% |
| SSB0139 | south | south_high | 13.60% | 7.06% | 6.54% |
| SSB0299 | south | south_high | 12.93% | 5.50% | 7.43% |
| SSB0623 | south | south_high | 12.10% | 5.83% | 6.27% |
| SSB1100 | south | south_high | 11.94% | 8.28% | 3.66% |
| SSB1131 | south | south_high | 11.83% | 5.44% | 6.39% |
| SSB1341 | south | south_high | 11.76% | 8.69% | 3.07% |
| SSB1625 | south | south_high | 11.72% | 3.76% | 7.96% |
| SSB0716 | south | south_high | 11.47% | 6.05% | 5.42% |

## 「滁」案例

- 语句 `SSB03090402`（说话人 **SSB0309**，官方 accent **north**，split train）
- 语料拼音：`滁 chu1`；标准 pypinyin：`chu2`；异读：`chu2`
- 该说话人：452 句 / 0.4441 h；总非标准 6.11%，声调偏移 5.76%，声母/韵母偏移 0.35%（group `north_low`）
- 结论：这是**语料转录本身记录的非标准读音（chu1）**，不是 MFA 识别错误。MFA 对齐时按词典 chu2 强行标注，会导致该段音素/声调与实际音频不一致。
- 全部「滁」出现 **4** 处，其中 corpus 拼音非标准 **1** 处。

## Top 非标准读音模式

| char | standard | corpus | kind | count |
|---|---|---|---|---|
| 有 | you3 | you2 | tone | 2806 |
| 什 | shen2 | shen3 | tone | 1739 |
| 我 | wo3 | wo2 | tone | 1560 |
| 五 | wu3 | wu2 | tone | 1068 |
| 百 | bai3 | bai2 | tone | 1057 |
| 可 | ke3 | ke2 | tone | 939 |
| 九 | jiu3 | jiu2 | tone | 907 |
| 你 | ni3 | ni2 | tone | 785 |
| 点 | dian3 | dian2 | tone | 785 |
| 给 | gei3 | gei2 | tone | 781 |
| 影 | ying3 | ying2 | tone | 740 |
| 产 | chan3 | chan2 | tone | 715 |
| 保 | bao3 | bao2 | tone | 582 |
| 管 | guan3 | guan2 | tone | 580 |
| 所 | suo3 | suo2 | tone | 571 |
| 也 | ye3 | ye2 | tone | 515 |
| 小 | xiao3 | xiao2 | tone | 467 |
| 女 | nv3 | nv2 | tone | 365 |
| 以 | yi3 | yi2 | tone | 361 |
| 景 | jing3 | jing2 | tone | 335 |
| 很 | hen3 | hen2 | tone | 322 |
| 二 | er4 | e4 | segmental | 307 |
| 想 | xiang3 | xiang2 | tone | 291 |
| 理 | li3 | li2 | tone | 265 |
| 果 | guo3 | guo2 | tone | 244 |
| 只 | zhi3 | zhi2 | tone | 240 |
| 手 | shou3 | shou2 | tone | 239 |
| 者 | zhe3 | zhe2 | tone | 228 |
| 网 | wang3 | wang2 | tone | 222 |
| 息 | xi1 | xi5 | tone | 217 |

## 关于声调偏差

- 声调偏差中大量是 `tone3→tone2` / `tone2→tone3`（如 `有 you3→you2`、`什 shen2→shen3`），可能是变调/标注习惯，也可能是方言调值合并。
- 因此**方言/口音分组优先用 `seg_rate`（声母/韵母偏移）**；`tone_rate` 作为第二维度。
- 「滁 chu2→chu1」不属于常见变调，是明确的非标准读音，已被捕获；这说明不能只看 official accent（该说话人标为 north）。

## 过滤/分组方案（仅测算，未改动数据）

| 方案 | 保留说话人 | 剔除说话人 | 保留时长(h) |
|---|---|---|---|
| speaker seg_rate < 0.5% | 145 | 73 | 44.942 |
| speaker seg_rate < 1.0% | 177 | 41 | 56.04 |
| speaker seg_rate < 2.0% | 190 | 28 | 60.078 |
| speaker seg_rate < 3.0% | 198 | 20 | 62.865 |
| speaker seg_rate < 5.0% | 205 | 13 | 65.225 |

- 语句级“零非标准”保留：53631/88030 句，40.215/69.534 h

建议：Stage-1 标准普通话音色/发音训练优先使用 **accent=north + seg_rate<0.5%** 的子集（可再排除 `tone_high` 说话人）；`seg_rate` 高的说话人（尤其 south）移到“口音数据”子集，后续做口音条件或鲁棒性训练。不要直接删除原始数据。

## 产物
- `speaker_accent_audit.csv`（每说话人：accent/gender/age/split/非标准率/top patterns）
- `nonstandard_readings.csv`（逐条非标准读音）
- `utterance_flags.jsonl`（逐句非标准计数/flag）
- `accent_summary.json`（汇总/分布/过滤测算）
