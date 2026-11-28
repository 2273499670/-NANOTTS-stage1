# MFA vs NanoG2P Phone Difference Report

MFA uses **IPA phones**; NanoG2P (current inference frontend) uses **pinyin initial + toned final**. String overlap is therefore not a usable mapping by itself.

- MFA acoustic phones: **142**; OOV/silence labels: **spn/sil**
- NanoG2P tokens: **163**
- raw string overlap: **16**; mfa_only **126**; nano_only **147**

## Semantic mapping from corpus pinyin -> MFA IPA

Derived from the 1,920-token corpus-pinyin lexicon, official pinyin units, and MFA IPA. This is the mapping the training pipeline actually uses; it is not string-similarity matching.

### Initials

| NanoG2P initial | top MFA onset | pct | alternatives |
|---|---|---|---|
| <zero> | ʔ | 25.33 | j; w |
| l | l | 41.18 | l j; ʎ |
| d | t | 38.95 | t w; t j |
| h | x | 43.02 | xʷ; x o |
| n | n | 41.67 | n j; ɲ |
| sh | ʂ | 57.83 | ʂ w; ʂ ʐ̩ |
| t | tʰ | 36.14 | tʰ w; tʰ j |
| m | m | 51.85 | m j; mʲ |
| zh | ʈʂ | 59.26 | ʈʂ w; ʈʂ ə |
| g | k | 46.15 | k w; kʷ |
| ch | ʈʂʰ | 61.84 | ʈʂʰ w; ʈʂʰ o ŋ |
| b | p | 44.0 | p j; pʲ |
| z | ts | 72.86 | ts w; ts z̩ |
| p | pʰ | 43.48 | pʰ j; pʲ |
| s | s | 65.67 | s w; s z̩ |

### Finals

| NanoG2P final | top MFA rhyme | pct | alternatives |
|---|---|---|---|
| u | u | 82.61 | (empty) |
| an | a n | 87.21 | (empty) |
| ao | aw | 86.59 | (empty) |
| eng | o ŋ | 83.95 | (empty); ə ŋ |
| a | a | 84.81 | (empty) |
| ang | a ŋ | 91.03 | (empty) |
| ai | aj | 85.71 | (empty); ej |
| e | o | 71.83 | (empty); a |
| en | ə n | 86.76 | (empty) |
| ou | ow | 89.39 | (empty) |
| uo | o | 83.05 | (empty) |
| uen | ə n | 84.48 | (empty); ə ŋ |
| uan | a n | 94.55 | (empty) |
| i | i | 81.48 | (empty) |
| ong | u ŋ | 88.89 | (empty) |
| ian | e n | 82.69 | (empty) |
| ing | i ŋ | 75.0 | (empty); e n |
| uei | ej | 88.46 | (empty) |
| ie | e | 88.64 | (empty) |
| iao | aw | 100.0 |  |
| in | i n | 82.05 | (empty); e n |
| ei | ej | 100.0 |  |
| ii | ʐ̩ | 43.75 | z̩; (empty) |
| iou | ow | 93.1 | o |
| uang | a ŋ | 89.66 | (empty) |

### Tone / neutral / erhua

- tone digit -> Chao: {'5': {'': 209}, '4': {'˥˩': 381}, '2': {'˧˥': 370}, '3': {'˨˩˦': 352}, '1': {'˥': 364}}
- neutral (tone 5) patterns: {'': 246}
- erhua readings (top): [{'phones': ['tɕʷ', 'e˥˩', 'n', 'ɻ'], 'count': 2}, {'phones': ['ʔ', 'o˥˩', 'ɻ'], 'count': 1}, {'phones': ['o˧˥', 'ɻ'], 'count': 1}, {'phones': ['ʔ', 'o˨˩˦', 'ɻ'], 'count': 1}, {'phones': ['t', 'j', 'e˨˩˦', 'n', 'ɻ'], 'count': 1}, {'phones': ['x', 'aj˧˥', 'ɻ'], 'count': 1}]
- silence: MFA ['sil', 'spn']; NanoG2P none

## One-to-many / many-to-one

- finals with >1 MFA rhyme variant: **32**; examples: u->2 variants; an->2 variants; ao->2 variants; eng->3 variants; a->2 variants; ang->2 variants; ai->3 variants; e->3 variants
- initials with >1 MFA onset variant: **22**
- NanoG2P medials/tones are not 1:1 with MFA phones; tone is carried by the nucleus.

## Standard pypinyin syllables vs corpus pinyin

On the 20 selected utterances, standard pypinyin syllables differ from corpus pinyin in **14/20**. Examples:

| id | standard pypinyin syllables | corpus pinyin |
|---|---|---|
| `SSB10640273` | bu4 guo4 zhe4 mei2 shen2 me5 wo3 neng2 ke3 yi3 li3 jie3 | bu2 guo4 zhe4 mei2 shei3 me5 wo3 neng2 ke2 yi3 li2 jie3 |
| `SSB00430352` | ta1 jin4 xing2 le5 shou3 ci4 jie3 pou1 hou4 jiu4 gai3 bian4 le5 yao4 dang1 yi1 sheng1 de5 xiang3 fa3 | ta1 jin4 xing2 le5 shou3 ci4 jie3 pou1 hou4 jiu4 gai3 bian4 le5 yao4 dang1 yi1 sheng1 de5 xiang2 fa3 |
| `SSB04150358` | wo3 guo2 wang3 you3 men5 de5 zi4 wo3 pou1 xi1 shi4 chao2 feng3 zhi1 gong1 | wo3 guo2 wang2 you3 men5 de5 zi4 wo3 pou1 xin1 shi4 chao2 feng3 zhi1 gong1 |
| `SSB14480257` | wan2 er2 de2 xiang1 dang1 jin4 xing4 | wanr2 de5 xiang1 dang1 jin4 xing4 |
| `SSB07000396` | qi2 ta1 si4 da4 ban3 kuai4 er2 ye4 wu4 dou1 you3 duo1 jia1 gong1 si1 gou4 cheng2 | qi2 ta1 si4 da4 ban3 kuair4 ye4 wu4 dou1 you3 duo1 jia1 gong1 si1 gou4 cheng2 |
| `SSB06710256` | yi2 ge4 nv3 hai2 er2 can3 zao1 sha1 hai4 | yi2 ge4 nv3 hair2 can3 zao1 sha1 hai4 |
| `SSB07780283` | you3 kong4 yue1 yue1 zhao3 ni3 wan2 er2 qu4 | you3 kong4 yue1 yue1 zhao2 ni3 wanr2 qu4 |
| `SSB05900232` | bao4 zhi3 dui4 ji1 e4 er2 tong2 de5 bao4 dao4 shi3 wo3 da4 wei4 zhen4 jing1 | bao4 zhi3 dui4 ji1 e4 er2 tong2 de5 bao4 dao4 shi2 wo3 da4 wei2 zhen4 jing1 |
| `SSB18310254` | zai4 nv3 zi3 biao1 qiang1 de5 di4 wu3 tou2 zhong1 | zai4 nv2 zi3 biao1 qiang1 de5 di4 wu3 tou2 zhong1 |
| `SSB00800047` | jiang1 zhan4 chang3 bian4 cheng2 yi1 pian4 huo3 hai3 fei4 xu1 | jiang1 zhan4 chang3 bian4 cheng2 yi2 pian4 huo2 hai3 fei4 xu1 |

Examples: `滁 chu1` (not standard `chu2`); `玩儿 wanr2` is one corpus token vs standard `wan2 er2`; `是 shi4` can be corpus `si4` in southern speech. This is the P0 unmatched frontend/training issue.

## pou1 / shei3 (required checks)

- `pou1 -> pʰ ow˥`; `shei3 -> ʂ ej˨˩˦` (manual additions, see `lexicon/official_vs_ours.csv`).
- official pinyin-unit dictionary had no entry for some erhua/colloquial tokens: **244**; our lexicon generates them and lists them explicitly.

## Limitation

MFA phone set and NanoG2P pinyin tokens cannot be unified by string similarity. A single NanoG2P/NanoPhone vocabulary and explicit initial/final/tone/neutral/erhua rules are still required before training and inference can share one phone vocabulary.
