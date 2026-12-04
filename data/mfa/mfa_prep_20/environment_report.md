# MFA Environment & Mandarin Model/Dictionary Preparation

## Environment

- WSL2 Ubuntu; MFA **3.4.5**; conda env `mfa`; Python **3.14.10**.
- MFA command works; acoustic and dictionary models are present locally.

## Selected Mandarin models

- Acoustic: **mandarin_mfa v3.0.0** (gmm-hmm); feature sample rate **16000 Hz**, frame shift 10 ms, **142** IPA model phones; OOV phone `spn`, optional silence `sil`.
- Dictionary: **mandarin_china_mfa v3.0.0** (character/word -> IPA) for the MFA Mandarin model.
- Pinyin reference: **mandarin_pinyin v2** (pinyin-unit dictionary; not directly compatible with the IPA acoustic model).
- Alignment lexicon actually used: **generated `corpus_pinyin_ipa.dict`** (1,920 corpus pinyin tokens -> MFA IPA, 0 OOV, 244 official-pinyin-missing erhua/colloquial tokens generated, 2 manual additions pou1/shei3, 3 corrected initials).
- Paths:
  - `~/Documents/MFA/pretrained_models/acoustic/mandarin_mfa.zip`
  - `~/Documents/MFA/pretrained_models/dictionary/mandarin_china_mfa.dict`
  - `~/Documents/MFA/pretrained_models/dictionary/mandarin_pinyin.dict`
  - `data/mfa/m4_p1/lexicon/corpus_pinyin_ipa.dict`

## Why the generated lexicon

`mandarin_china_mfa` is keyed by Chinese characters/words, while `mandarin_pinyin` uses pinyin phone units. The acoustic model is IPA-based. For actual corpus pinyin (including `chu1`, `wanr2`, `dianr3`) we generate a pinyin-keyed IPA lexicon from the MFA dictionary inventory + tone replacement + erhua rules. This is the lexicon used for the 20-utterance check.

## 20-utterance check

- corpus: 20 real utterances, normalized **24 kHz**, word-level corpus pinyin
- aligned **20/20**, 0 OOV, `convert_duration` **20/20**, 0 quarantined
- strict word/phone sequence mismatches: **0/0**
- raw 44.1 kHz corpus attempt was correctly quarantined by `convert_duration` (all 20: expected 24000 Hz, got 44100); this confirms MFA corpus must be built after Normalize.

No full MFA alignment, no official duration, no training and no model changes were performed.

Reports: `corpus20_report.md`, `phone_diff_report.md`, `alignment20_24k.jsonl`, `aligned_24k/`.
