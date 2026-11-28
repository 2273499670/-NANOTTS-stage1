# A′ Time Semantics & Rule Audit

- 20 pilot utterances; 1:1 MFA phone -> NanoPhone token: **20/20**
- role order violations: **0**
- multi-phone onset types: **12**, occurrences **18**
- `n` roles in 20 pilot: **{'onset': 2, 'coda': 32}**
- neutral allophone groups: **14**; 20-pilot neutral nucleus occurrences: **20**
- frame sum failures: **0**; per-phone frames positive: **True**

## Multi-phone onsets (duration remains per MFA phone)

| onset | occurrences | example |
|---|---|---|
| `p j` | 4 | SSB00430352 / bian4 |
| `k w` | 2 | SSB10640273 / guo4 |
| `t w` | 2 | SSB07000396 / duo1 |
| `ts w` | 2 |  |
| `kʰ w` | 1 | SSB07000396 / kuair4 |
| `ʂ w` | 1 | SSB10010330 / shuang1 |
| `pʰ j` | 1 |  |
| `s w` | 1 |  |
| `tʰ j` | 1 |  |
| `tʰ w` | 1 |  |
| `ʐ w` | 1 |  |
| `l w` | 1 |  |

## `n` role examples

| id | word | role | phones |
|---|---|---|---|
| `SSB10640273` | neng2 | **onset** | n o˧˥ ŋ |
| `SSB00430352` | jin4 | **coda** | tɕ i˥˩ n |
| `SSB00430352` | bian4 | **coda** | p j e˥˩ n |
| `SSB04150358` | men5 | **coda** | m ə n |
| `SSB04150358` | xin1 | **coda** | ɕ i˥ n |
| `SSB05990209` | yan4 | **coda** | j e˥˩ n |
| `SSB05990209` | qian2 | **coda** | tɕʰ e˧˥ n |
| `SSB05990209` | wan3 | **coda** | w a˨˩˦ n |
| `SSB05990209` | chen2 | **coda** | ʈʂʰ ə˧˥ n |
| `SSB05990209` | lin2 | **coda** | ʎ i˧˥ n |
| `SSB14480257` | wanr2 | **coda** | w a˧˥ n ɻ |
| `SSB14480257` | jin4 | **coda** | tɕ i˥˩ n |
| `SSB07000396` | ban3 | **coda** | p a˨˩˦ n |
| `SSB06710256` | can3 | **coda** | tsʰ a˨˩˦ n |
| `SSB07780283` | wanr2 | **coda** | w a˧˥ n ɻ |
| `SSB05900232` | zhen4 | **coda** | ʈʂ ə˥˩ n |
| `SSB15670244` | wen4 | **coda** | w ə˥˩ n |
| `SSB15670244` | yan2 | **coda** | j e˧˥ n |
| `SSB10010330` | kan4 | **coda** | kʰ a˥˩ n |
| `SSB10010330` | yan3 | **coda** | j e˨˩˦ n |
| `SSB08170041` | jian1 | **coda** | tɕ e˥ n |
| `SSB08170041` | bian4 | **coda** | p j e˥˩ n |
| `SSB00800047` | zhan4 | **coda** | ʈʂ a˥˩ n |
| `SSB00800047` | bian4 | **coda** | p j e˥˩ n |
| `SSB00800047` | pian4 | **coda** | pʰ j e˥˩ n |
| `SSB09150173` | san1 | **coda** | s a˥ n |
| `SSB09150173` | tian1 | **coda** | tʰ j e˥ n |
| `SSB09150173` | nang1 | **onset** | n a˥ ŋ |
| `SSB01330200` | tuan2 | **coda** | tʰ w a˧˥ n |
| `SSB01330200` | wan2 | **coda** | w a˧˥ n |
| `SSB01330200` | ruan3 | **coda** | ʐ w a˨˩˦ n |
| `SSB01330200` | jian4 | **coda** | tɕ e˥˩ n |
| `SSB03090402` | fan2 | **coda** | f a˧˥ n |
| `SSB03090402` | lun4 | **coda** | l w ə˥˩ n |

## Neutral allophones: pending acoustic review

Coverage is **not** acoustic equivalence. These 14 groups share tone 5 on paper but must be listened to before freezing.

| NanoPhone | MFA variants | token count | occurrences | status |
|---|---|---|---|---|
| `a5` | a;a˧;a˩ | 50 | 2264 | pending_acoustic_review |
| `aj5` | aj;aj˧;aj˩ | 14 | 246 | pending_acoustic_review |
| `aw5` | aw;aw˧;aw˩ | 19 | 101 | pending_acoustic_review |
| `e5` | e;e˧;e˩ | 22 | 190 | pending_acoustic_review |
| `ej5` | ej;ej˧;ej˩ | 15 | 100 | pending_acoustic_review |
| `i5` | i;i˧;i˩ | 15 | 743 | pending_acoustic_review |
| `m̩5` | m̩;m̩˧ | 0 | 0 | pending_acoustic_review |
| `o5` | o;o˧;o˩ | 39 | 576 | pending_acoustic_review |
| `ow5` | ow;ow˧;ow˩ | 13 | 167 | pending_acoustic_review |
| `u5` | u;u˧;u˩ | 24 | 318 | pending_acoustic_review |
| `y5` | y;y˧;y˩ | 5 | 37 | pending_acoustic_review |
| `z̩5` | z̩;z̩˧;z̩˩ | 3 | 1503 | pending_acoustic_review |
| `ə5` | ə;ə˧;ə˩ | 24 | 54276 | pending_acoustic_review |
| `ʐ̩5` | ʐ̩;ʐ̩˧;ʐ̩˩ | 3 | 266 | pending_acoustic_review |

## Review artifacts

- `neutral_allophone_review.md` / `.csv` — D4 remains **not frozen**.
- `n_onset_coda_review.md` / `.csv` — D3 role metadata review.

## Decision implications

1. A′ preserves one temporal token per MFA phone; tone is fused and consumes no extra duration. Accept provisionally.
2. `n` must keep role metadata (`onset`/`coda`); the same token alone is not assumed sufficient — verify acoustically.
3. Do **not** freeze the 14 neutral allophone merges until listened to. Keep them provisional/auditable.
4. 20 pilot has no role-order or frame-sum failure; this is necessary but not sufficient for full-data alignment.

No model/Dataset/Trainer/NanoG2P changes; no full MFA; no training.
