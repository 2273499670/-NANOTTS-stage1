# NanoPhone v1 20-Utterance Regression

- MFA phone mapping: **144/144**
- pilot phone coverage: **86/86**
- corpus token coverage: **1920/1920**
- phone sequence: **20/20**
- duration order: **20/20**
- duration sum == mel_frames: **20/20**
- unmapped MFA phones: **0**; unmapped lexicon phones: **0**

## Key cases

| token | example id | MFA IPA | NanoPhone |
|---|---|---|---|
| `shei3` | `SSB10640273` | ʂ ej˨˩˦ | ʂ ej3 |
| `me5` | `SSB10640273` | m ə | m ə5 |
| `pou1` | `SSB00430352` | pʰ ow˥ | pʰ ow1 |
| `de5` | `SSB00430352` | t ə | t ə5 |
| `wanr2` | `SSB14480257` | w a˧˥ n ɻ | w a2 n ɻ |
| `kuair4` | `SSB07000396` | kʰ w aj˥˩ ɻ | kʰ w aj4 ɻ |
| `hair2` | `SSB06710256` | x aj˧˥ ɻ | x aj2 ɻ |
| `chu1` | `SSB03090402` | ʈʂʰ u˥ | ʈʂʰ u1 |

## Per-utterance

| id | reason | text | phones | sequence | duration order | frames | issues |
|---|---|---|---|---|---|---|---|
| `SSB10640273` | edge_shei3 | 不过这没什么我能可以理解 | 25 | ok | ok | 197/197 | none |
| `SSB00430352` | edge | 她进行了首次解剖后就改变了要当医生的想法 | 46 | ok | ok | 302/302 | none |
| `SSB04150358` | edge | 我国网友们的自我剖析式嘲讽之功 | 36 | ok | ok | 415/415 | none |
| `SSB05990209` | edge | 何雁诗前晚在社交媒体上剖出与陈凯琳的合照 | 45 | ok | ok | 437/437 | none |
| `SSB14480257` | erhua | 玩儿得相当尽兴 | 18 | ok | ok | 130/130 | none |
| `SSB07000396` | erhua | 其他四大板块儿业务都有多家公司构成 | 37 | ok | ok | 396/396 | none |
| `SSB06710256` | erhua | 一个女孩儿惨遭杀害 | 17 | ok | ok | 199/199 | none |
| `SSB07780283` | erhua | 有空约约找你玩儿去 | 19 | ok | ok | 194/194 | none |
| `SSB05900232` | erhua | 报纸对饥饿儿童的报道使我大为震惊 | 36 | ok | ok | 385/385 | none |
| `SSB15670244` | neutral | 当被问及延续胜利的秘诀是 | 28 | ok | ok | 235/235 | none |
| `SSB10010330` | neutral | 我看到了他的双眼 | 20 | ok | ok | 145/145 | none |
| `SSB18310254` | neutral | 在女子标枪的第五投中 | 22 | ok | ok | 282/282 | none |
| `SSB08170041` | neutral | 实时监控你的腰围变化 | 24 | ok | ok | 241/241 | none |
| `SSB00800047` | south | 将战场变成一片火海废墟 | 29 | ok | ok | 317/317 | none |
| `SSB09150173` | south | 三岁的侄女童童每天早上嘴里都会嘟囔着这句话 | 51 | ok | ok | 392/392 | none |
| `SSB07170070` | south | 他就是想要毁了你 | 17 | ok | ok | 197/197 | none |
| `SSB01330200` | south | 浪潮集团可以完成从底层设备到应用软件整体布局 | 55 | ok | ok | 507/507 | none |
| `SSB03090402` | forced_chu1 | 滁州这下可麻烦了的议论四起 | 28 | ok | ok | 349/349 | none |
| `SSB19390118` | normal | 李玲一直体重比较轻 | 20 | ok | ok | 229/229 | none |
| `SSB13930264` | normal | 把你臭嘴闭上 | 14 | ok | ok | 130/130 | none |

No model, Dataset, Trainer, official vocabulary or NanoG2P code was changed.
