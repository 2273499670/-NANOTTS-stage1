# NANOTTS Stage-1：NanoPhone v1 音素接口设计

状态：**设计提案，仅文档/映射/测试报告；未修改 NanoG2P、正式 vocabulary、模型、Dataset、Trainer，未跑全量 MFA，未训练。**

输入基线：`stage1/base-0.1-preflight` / `c90403a`；AISHELL-3 corpus pinyin；MFA 3.4.5；`mandarin_mfa v3.0.0`；24 kHz normalized WAV。

---

## 1. 范围与原则

目标不是现在替换训练词表，而是先固定一条唯一的监督链：

```text
汉字/词语
  -> 发音来源（standard / corpus / speaker_variant / manual_override）
  -> 音节结构（onset + rhyme + tone）
  -> NanoPhone 时序 token
  -> MFA 时间边界 / duration
  -> Acoustic / Vocoder
```

原则：

1. **音素、声调、儿化、轻声、静音必须有明确规则**，不能靠删声调或字符串替换。
2. **训练端和推理端共用同一个 NanoPhone 编码器**，但发音来源分开记录。
3. **corpus 特殊读音不自动升格为标准普通话**；必须保留来源标签。
4. **无法映射的 IPA 不能静默丢弃**；必须进入 `<unk>` 并报错/标记审核。
5. 本阶段只输出设计、映射和 pilot 回归，不接入正式训练。

---

## 2. Task 1：发音数据审计结果

对 88,035 条 AISHELL-3 实际语料、218 个说话人统计：

| 项目 | 结果 |
|---|---:|
| corpus token 总出现次数 | **997,997** |
| 唯一 corpus token | **1,920** |
| 唯一词语 | **4,501** |
| 唯一“词 + 发音”行 | **10,893** |
| corpus 与标准 pypinyin 不同的词发音行 | **6,831** |
| 差异出现次数 | **83,778（8.39%）** |
| 儿化 token | **218** 个 / 若干出现 |
| 轻声 token | **246** 个 |
| 多音字（按 corpus 表面读音） | **2,464** 个 |
| 多读音词语 | **2,491** 个 |
| 疑似方言/说话人特有候选 | **2,374** 行 |
| MFA 词典缺口/手工/修正 token | **249**（官方缺失 244，手工 2，修正 3） |
| 标记人工审核的发音行 | **6,838** |

主要差异不是随机噪声，而是三类：

1. **语流变调/实际读音**：`一 yi2/yi4` vs 标准 `yi1`，`不 bu2` vs `bu4`，`有 you2` vs `you3`。
2. **儿化/合音**：`玩儿 wanr2` vs 标准 `wan2 er2`，`女孩儿 hair2` vs `nü3 hai2 er2`。
3. **方言/说话人变体**：例如 `是 shi4 -> si4`、`什 shen2 -> shen3/shei3`；南方说话人占比高。

输出：

- `pronunciation_audit.csv`：词级审计（词语、corpus、标准 pypinyin、MFA IPA、频次、来源、是否审核）。
- `pronunciation_audit_tokens.csv`：token 级频率与来源。
- `erhua_tokens.csv`、`neutral_tokens.csv`
- `polyphonic_chars.csv`、`multi_reading_words.csv`
- `speaker_variant_candidates.csv`
- `mfa_lexicon_gaps.csv`
- `pronunciation_audit_report.md` / `pronunciation_audit_summary.json`

> 注意：标准 pypinyin 是“词典/孤立字”参考，不是语流真值；corpus 读音也不能直接当标准普通话。二者只用于建立来源标签和审核队列。

---

## 3. Task 2：两种编码设计与推荐

### 3.1 方案 A：声母、韵母、声调拆成独立 token

```text
chu1 -> [ʈʂʰ] [u] [1]
wanr2 -> [w] [a] [n] [ɻ] [2]
```

- 词表小：约 35 onset + 16 rhyme 基元 + 5 tone + sil/unk ≈ **56**。
- 声调是独立 token，但**声调不是时长段**；MFA 的声调附着在韵母/nucleus 上。
- 若把 tone 当 temporal token，会给它分配 duration，破坏 `sum(duration) == mel_frames` 的物理含义。
- 对当前 Acoustic Decoder（每个 token 一个 duration）不直接兼容。

### 3.2 方案 B：声母 + 韵母组合，声调融合成整音节

```text
chu1 -> [chu1]
wanr2 -> [wanr2]
shei3 -> [shei3]
```

- 词表大：至少 **1,920** 个 corpus 音节 token（还会随新词增长）。
- G2P/词典查找简单；多音字在音节层选择。
- MFA 是 phone-level：一个音节要合并多个 MFA phone 的 duration；丢失 onset/rhyme/coda 的子音节边界。
- 与当前 Dataset/Trainer 的“一 token 一 duration”差异最大，且稀疏、难扩展。

### 3.3 推荐：A′（受控的声母/韵母拆分，声调融合到 nucleus）

```text
chu1  -> [ʈʂʰ, u1]
wanr2 -> [w, a2, n, ɻ]
shei3 -> [ʂ, ej3]
me5   -> [m, ə5]
```

- **temporal token**：onset / nucleus / coda / silence。
- **tone**：融合在 nucleus token 中（`a1`…`a4`，neutral `a5`），不是独立时长 token。
- **erhua**：coda `ɻ` 是独立时长 token。
- **silence**：`sil` / `spn` 是时长 token，但不属于词法序列。
- **unknown**：`<unk>`，必须报错/审核，不可丢弃。

词表规模：**118** 个 NanoPhone units（本次从 144 个 MFA phone 变体归并）。

| 维度 | A（纯拆分） | A′（推荐） | B（整音节融合） |
|---|---|---|---|
| 词表 | ~56 | **118** | ~1,920 |
| 多音字 | 音节层选音后拆音素 | 同 A | 音节级查找 |
| 轻声 | 独立 tone token，无时长 | nucleus `5` | 融合在音节 |
| 儿化 | 需额外 coda 规则 | coda `ɻ` | 融合在音节 |
| MFA 映射 | tone 无对应段 | **1:1 MFA phone duration** | 需合并多个 phone duration |
| 推理 G2P | 音节→音素 | 同 A | 直接音节查找 |
| 当前模型兼容 | 需改 tone/duration 语义 | **最接近当前 phone-level 监督** | 需改 Dataset/Trainer |
| 风险 | tone 对齐不自然 | 需要统一音素规范 | 稀疏、丢子音节时长 |

**推荐 A′。** 它不是“把声调扔掉”，而是把声调定义为 nucleus 的属性；既保留 MFA 的 phone-level duration，又避免 B 的 1,920 词表和时长合并问题。

> 本阶段不修改正式训练 vocabulary；A′ 仅作为后续 NanoPhone v1 的候选接口。

---

## 4. NanoPhone v1 接口规范

### 4.1 Unit 类型

| kind | 含义 | temporal | 例子 |
|---|---|---|---|
| `onset` | 声母/零声母/介音性 onset | 是 | `p`, `pʰ`, `ʈʂʰ`, `w`, `j`, `ʔ` |
| `nucleus` | 韵母核心，tone 融合 | 是 | `a1`, `a2`, `aj4`, `ə5` |
| `coda` | 韵尾 | 是 | `n`, `ŋ`, `ɻ` |
| `onset_or_coda` | 同一 token 可作 onset/coda | 是 | `n`（由音节位置决定） |
| `silence` | 静音/短停顿 | 是 | `sil`, `spn` |
| `unknown` | 无法映射 | 是 | `<unk>` |

非时序属性（不进模型 token 序列）：

- `source`：`standard` / `corpus` / `speaker_variant` / `manual_override`
- `syllable_id`、`word_id`
- `tone`（同时已反映在 nucleus token 名）
- `review_flags`

### 4.2 Tone

- tone 1–4 使用数字后缀：`a1` / `a2` / `a3` / `a4`。
- neutral tone 5：`a5`；MFA 未标调的元音也归入 `5`。
- MFA `˧`、`˩` 归并为 `5`，并进入 `neutral_allophones` 例外表（需要时可再细分）。
- **不设独立 tone temporal token**；tone 不消耗 duration。

### 4.3 Erhua

- 儿化是 rhyme 后的 coda `ɻ`，保留独立时长：
  - `wanr2 -> [w, a2, n, ɻ]`
  - `kuair4 -> [kʰ, w, aj4, ɻ]`
  - `hair2 -> [x, aj2, ɻ]`
- 不把 `wanr2` 整体当成一个不可分解音节；也不删除 `r` 后按普通 `wan2` 处理。

### 4.4 Neutral tone

- `me5 -> [m, ə5]`
- `de5 -> [t, ə5]`
- `zi5` 等同样保留 `5`，不按 tone 3/4 强行改写。

### 4.5 Silence

- `sil`：句间/长静音。
- `spn`：可选短停顿。
- 都属于 temporal token，可有时长；但不进入词法 token 序列。
- `sum(duration)` 包含 `sil` / `spn` 的帧数。

### 4.6 Unknown pronunciation

- 任何未映射 IPA 或未登录词 → `<unk>`。
- 必须**失败或进入审核队列**；禁止静默删除 phone、静默改音、静默均分时长。

### 4.7 编码示例

| 输入 | NanoPhone |
|---|---|
| `chu1`（滁） | `ʈʂʰ u1` |
| `pou1`（剖） | `pʰ ow1` |
| `shei3`（谁/什的实际标注） | `ʂ ej3` |
| `wanr2`（玩儿） | `w a2 n ɻ` |
| `me5`（么） | `m ə5` |
| `sil` | `sil` |

---

## 5. Task 3：MFA ↔ NanoPhone 映射

### 5.1 覆盖

- MFA phone 变体：**144/144**（142 个模型 phone + `sil` / `spn`）。
- 20 条 pilot 实际出现：**86/86**。
- corpus lexicon token：**1,920/1,920** 全部可映射。
- 未映射 MFA phone：**0**；未映射 lexicon phone：**0**。
- NanoPhone units：**118**（nucleus 77、onset 35、coda 2、onset/coda 1、silence 2、unknown 1）。

### 5.2 声调表示

MFA IPA 的 Chao 声调映射：

| MFA Chao | NanoPhone tone |
|---|---|
| `˥` | 1 |
| `˧˥` | 2 |
| `˨˩˦` | 3 |
| `˥˩` | 4 |
| `˧`, `˩`, 无标调 | 5 |

### 5.3 儿化

- MFA `ɻ` → NanoPhone coda `ɻ`。
- 不把 `ɻ` 与前面的 nucleus 合并；保留 MFA 的 `ɻ` duration。

### 5.4 sil / spn

- `sil` → `sil`
- `spn` → `spn`
- 二者不进入词法序列，但保留时长。

### 5.5 一对多/多对一/不确定

- `n`：既可能 onset 也可能 coda，token 固定为 `n`，role 由音节位置决定；列入 `ambiguous_role`。
- neutral allophones：`a/a˧/a˩` → `a5` 等，共 **14 组** one-to-many；列入 `mapping_exceptions.json`。
- `j/w` 当前按 onset 处理；若未来在 coda 出现，必须新增例外，不可静默接受。
- `sil/spn` 是特殊 token。
- `mfa_to_nanophone_v1.json` 对每个 MFA phone 都有明确项；没有“未映射即忽略”。

输出：

- `nanophone_inventory_v1.json`
- `mfa_to_nanophone_v1.json`
- `mapping_exceptions.json`

---

## 6. Task 4：发音来源与推理一致性

### 6.1 来源枚举

| source | 用途 | 是否进入标准词典 |
|---|---|---|
| `standard` | 标准普通话/推理默认 | 是（标准词表） |
| `corpus` | AISHELL-3 实际标注 | **否**，仅训练数据 |
| `speaker_variant` | 与口音/说话人绑定的实际读音 | **否**，只作为可选 speaker profile |
| `manual_override` | 明确审核过的人工条目（如 `pou1`、`shei3`、修正声母） | 仅显式覆盖，不自动扩散 |

规则：

1. corpus 读音不自动加入标准普通话词典。
2. manual override 必须可审计、可回滚，并记录作用域（全局/词语/说话人）。
3. speaker_variant 不参与推理默认；只有显式启用目标说话人 profile 时才可用。
4. 同一词语可以有多个来源的读音，但编码时必须带 `source`，不能混成无来源的字符串。
5. 优先级是**显式作用域内的优先级**，不是覆盖标准词典：`manual_override`（显式审核） > `corpus` / `speaker_variant`（仅训练或显式 speaker profile） > `standard`（推理默认）。

### 6.2 统一接口

```text
encode_pronunciation(syllables, source)
    -> [NanoPhone temporal tokens]
```

- 训练端：
  ```text
  content.txt 词级标注
    -> 音节结构校验
    -> corpus source
    -> NanoPhone
    -> MFA duration
  ```
- 推理端：
  ```text
  汉字文本
    -> 分词 + 上下文多音字消歧
    -> standard 音节
    -> 显式 manual_override 查找
    -> 同一 NanoPhone 编码器
  ```
- 两个入口必须使用同一份 `nanophone_inventory_v1` 和同一套 tone/erhua/silence/unknown 规则。
- `<unk>` 触发显式错误/审核，不做 fallback 读音或静默丢弃。
- 一份 vocabulary，版本号 `nanophone_v1`；本阶段不接入正式训练词表。

### 6.3 Duration 契约

- 每个 temporal NanoPhone token 恰好一个 duration。
- tone 不占 duration；tone 已融合在 nucleus。
- `sil`/`spn` 的 duration 计入总和。
- 强制校验：`sum(duration) == mel_frames`；不满足即失败，不做插值/均分。

---

## 7. Task 5：20 条 pilot 回归

使用现有 20 条 24 kHz pilot TextGrid 和 corpus pinyin：

| 检查 | 结果 |
|---|---|
| MFA phone 映射 | **144/144** |
| pilot 实际 phone | **86/86** |
| corpus token 映射 | **1,920/1,920** |
| phone 顺序一致 | **20/20** |
| duration 顺序一致 | **20/20** |
| duration 总和 == mel_frames | **20/20** |
| 未映射 phone | **0** |

关键案例：

| token | 例子 | NanoPhone |
|---|---|---|
| `chu1`（滁） | `SSB03090402` | `ʈʂʰ u1` |
| `pou1`（剖） | `SSB00430352` | `pʰ ow1` |
| `shei3`（什/谁实际标注） | `SSB10640273` | `ʂ ej3` |
| `wanr2`（玩儿） | `SSB14480257` | `w a2 n ɻ` |
| `kuair4` | `SSB07000396` | `kʰ w aj4 ɻ` |
| `hair2` | `SSB06710256` | `x aj2 ɻ` |
| `me5`（么） | `SSB10640273` | `m ə5` |
| `de5`（的） | `SSB00430352` | `t ə5` |

报告：`pilot20_nanophone_regression.md` / `.json`。

---

## 8. 风险与下一步

1. **20 条不是 200 条人工审查**：目前只证明格式、顺序、时长和映射一致；音素边界正确性仍需 200 条人工抽查。
2. **`n` 的 onset/coda 歧义**、`j/w` 的未来 coda、neutral allophone 的 `˧/˩` 都需要在正式对齐前定稿；否则映射规则会在全量数据上产生歧义。
3. **corpus 与 standard 差异 8.39%**，不能直接合并；必须保留 `source` 标签和审核队列。
4. **A′ 尚未接入正式 vocabulary**；接入会涉及 Dataset/Trainer 的 token 序列，但本次明确不改。
5. 全量 MFA 和训练仍未开始；需要先完成 200 条人工审查，再决定正式对齐方案。

### 建议的下一步

1. 审核本设计与三份映射/测试报告；
2. 对 `speaker_variant_candidates.csv` 和 neutral/erhua 队列做人工抽样；
3. 确认 A′ 后，再设计 vocabulary/encoder 的代码接入；
4. 之后再进入全量 MFA 与 200 条人工边界审查。

---

## 9. 文件清单

- `nanophone_inventory_v1.json` — 118 个 NanoPhone units
- `mfa_to_nanophone_v1.json` — 144 个 MFA phone 变体映射
- `mapping_exceptions.json` — 一对多/多对一/歧义/特殊 token
- `pronunciation_audit.csv` — 词级审计
- `pronunciation_audit_tokens.csv` — token 级审计
- `pronunciation_audit_report.md` — 审计摘要
- `erhua_tokens.csv` / `neutral_tokens.csv`
- `polyphonic_chars.csv` / `multi_reading_words.csv`
- `speaker_variant_candidates.csv`
- `mfa_lexicon_gaps.csv`
- `pilot20_nanophone_regression.md` / `.json`

**未修改**：NanoG2P、正式 vocabulary、模型架构、Dataset、Trainer；**未执行**：全量 MFA、训练。

---

## 10. M4 前置审计补充

A′ 仍为候选，不是最终冻结规范。补充审计位于 `data/mfa/m4_pre_audit/`：

- `nanophone_decision_record.md`：D1–D9 决策、冻结条件、未决项。
- `time_semantics_report.md`：20/20 一对一；0 role 顺序错误；12 类多音素 onset；`n` onset=2 / coda=32；帧和 20/20。
- `neutral_allophone_review.csv`：14 组 neutral allophone **待听审**，不把覆盖率当声学等价。
- `review_200_protocol.md`：200 条分层人工边界审查方案、记录 schema、验收门槛。
- `review_200_selection.csv`：200 条分层清单（170 说话人）；20 个 `boundary_risk` 为全量 MFA 后的回填占位。

暂停条件：不改 NanoG2P/正式 vocabulary/模型/Dataset/Trainer；不全量 MFA；不训练。等待规则审核和 200 条人工审查。
