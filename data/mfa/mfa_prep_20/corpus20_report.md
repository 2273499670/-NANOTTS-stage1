# MFA Corpus Check: 20 Real Utterances

Built from **normalized 24 kHz** copies; MFA pinyin-mode alignment; no full alignment and no training.

- aligned **20/20**, OOV **0**, issues: none
- zero-duration phones **0**; max phone 0.45s
- mean speech coverage 0.9411; mean timeline union coverage 1.0
- total gap 0.0s; total overlap 0.0s
- strict word sequence mismatches **0**; strict phone sequence mismatches **0**
- `convert_duration`: **20/20**, 0 quarantined; frame sums match mel frames **20/20**
- standard pypinyin syllables vs corpus pinyin differ in **14/20** utterances

## Important pipeline check

A first attempt built the MFA corpus from the **raw 44.1 kHz import manifest**. MFA aligned 20/20, but `convert_duration` correctly quarantined all 20: `expected 24000 Hz audio, got 44100`. Rebuilding from the existing normalized 24 kHz Stage-1 copies fixed it: 20/20 aligned and 20/20 converted.

## Per-utterance

| # | id | speaker | reason | text | pinyin | words | phones | zero | max(s) | union cov | frames | issues |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `SSB10640273` | SSB1064 | edge_shei3 | 不过这没什么我能可以理解 | bu2 guo4 zhe4 mei2 shei3 me5 wo3 neng2 ke2 yi3 li2 jie3 | 12/12 | 25 | 0 | 0.25 | 1.0 | 197/197 | ok |
| 2 | `SSB00430352` | SSB0043 | edge | 她进行了首次解剖后就改变了要当医生的想法 | ta1 jin4 xing2 le5 shou3 ci4 jie3 pou1 hou4 jiu4 gai3 bian4 le5 yao4 dang1 yi1 sheng1 de5 xiang2 fa3 | 20/20 | 46 | 0 | 0.14 | 1.0 | 302/302 | ok |
| 3 | `SSB04150358` | SSB0415 | edge | 我国网友们的自我剖析式嘲讽之功 | wo3 guo2 wang2 you3 men5 de5 zi4 wo3 pou1 xin1 shi4 chao2 feng3 zhi1 gong1 | 15/15 | 36 | 0 | 0.34 | 1.0 | 415/415 | ok |
| 4 | `SSB05990209` | SSB0599 | edge | 何雁诗前晚在社交媒体上剖出与陈凯琳的合照 | he2 yan4 shi1 qian2 wan3 zai4 she4 jiao1 mei2 ti3 shang4 pou1 chu1 yu3 chen2 kai3 lin2 de5 he2 zhao4 | 20/20 | 45 | 0 | 0.23 | 1.0 | 437/437 | ok |
| 5 | `SSB14480257` | SSB1448 | erhua | 玩儿得相当尽兴 | wanr2 de5 xiang1 dang1 jin4 xing4 | 6/6 | 18 | 0 | 0.2 | 1.0 | 130/130 | ok |
| 6 | `SSB07000396` | SSB0700 | erhua | 其他四大板块儿业务都有多家公司构成 | qi2 ta1 si4 da4 ban3 kuair4 ye4 wu4 dou1 you3 duo1 jia1 gong1 si1 gou4 cheng2 | 16/16 | 37 | 0 | 0.45 | 1.0 | 396/396 | ok |
| 7 | `SSB06710256` | SSB0671 | erhua | 一个女孩儿惨遭杀害 | yi2 ge4 nv3 hair2 can3 zao1 sha1 hai4 | 8/8 | 17 | 0 | 0.23 | 1.0 | 199/199 | ok |
| 8 | `SSB07780283` | SSB0778 | erhua | 有空约约找你玩儿去 | you3 kong4 yue1 yue1 zhao2 ni3 wanr2 qu4 | 8/8 | 19 | 0 | 0.22 | 1.0 | 194/194 | ok |
| 9 | `SSB05900232` | SSB0590 | erhua | 报纸对饥饿儿童的报道使我大为震惊 | bao4 zhi3 dui4 ji1 e4 er2 tong2 de5 bao4 dao4 shi2 wo3 da4 wei2 zhen4 jing1 | 16/16 | 36 | 0 | 0.3 | 1.0 | 385/385 | ok |
| 10 | `SSB15670244` | SSB1567 | neutral | 当被问及延续胜利的秘诀是 | dang1 bei4 wen4 ji2 yan2 xu4 sheng4 li4 de5 mi4 jue2 shi4 | 12/12 | 28 | 0 | 0.32 | 1.0 | 235/235 | ok |
| 11 | `SSB10010330` | SSB1001 | neutral | 我看到了他的双眼 | wo3 kan4 dao4 le5 ta1 de5 shuang1 yan3 | 8/8 | 20 | 0 | 0.15 | 1.0 | 145/145 | ok |
| 12 | `SSB18310254` | SSB1831 | neutral | 在女子标枪的第五投中 | zai4 nv2 zi3 biao1 qiang1 de5 di4 wu3 tou2 zhong1 | 10/10 | 22 | 0 | 0.3 | 1.0 | 282/282 | ok |
| 13 | `SSB08170041` | SSB0817 | neutral | 实时监控你的腰围变化 | shi2 shi2 jian1 kong4 ni3 de5 yao1 wei2 bian4 hua4 | 10/10 | 24 | 0 | 0.33 | 1.0 | 241/241 | ok |
| 14 | `SSB00800047` | SSB0080 | south | 将战场变成一片火海废墟 | jiang1 zhan4 chang3 bian4 cheng2 yi2 pian4 huo2 hai3 fei4 xu1 | 11/11 | 29 | 0 | 0.2 | 1.0 | 317/317 | ok |
| 15 | `SSB09150173` | SSB0915 | south | 三岁的侄女童童每天早上嘴里都会嘟囔着这句话 | san1 sui4 de5 zhi2 nv3 tong2 tong5 mei3 tian1 zao3 shang4 zui2 li3 dou1 hui4 du1 nang1 zhe5 zhe4 ju4 hua4 | 21/21 | 51 | 0 | 0.16 | 1.0 | 392/392 | ok |
| 16 | `SSB07170070` | SSB0717 | south | 他就是想要毁了你 | ta1 jiu4 shi4 xiang3 yao4 hui3 le5 ni3 | 8/8 | 17 | 0 | 0.21 | 1.0 | 197/197 | ok |
| 17 | `SSB01330200` | SSB0133 | south | 浪潮集团可以完成从底层设备到应用软件整体布局 | lang4 chao2 ji2 tuan2 ke2 yi3 wan2 cheng2 cong2 di3 ceng2 she4 bei4 dao1 ying4 yong4 ruan3 jian4 zheng2 ti3 bu4 ju2 | 22/22 | 55 | 0 | 0.21 | 1.0 | 507/507 | ok |
| 18 | `SSB03090402` | SSB0309 | forced_chu1 | 滁州这下可麻烦了的议论四起 | chu1 zhou1 zhe4 xia4 ke3 ma2 fan2 le5 de5 yi4 lun4 si4 qi2 | 13/13 | 28 | 0 | 0.24 | 1.0 | 349/349 | ok |
| 19 | `SSB19390118` | SSB1939 | normal | 李玲一直体重比较轻 | li3 ling2 yi4 zhi2 ti3 zhong4 bi3 jiao4 qing1 | 9/9 | 20 | 0 | 0.33 | 1.0 | 229/229 | ok |
| 20 | `SSB13930264` | SSB1393 | normal | 把你臭嘴闭上 | ba2 ni3 chou4 zui3 bi4 shang4 | 6/6 | 14 | 0 | 0.13 | 1.0 | 130/130 | ok |

## Key phone checks

| token | id | aligned phones | lexicon expected |
|---|---|---|---|
| `shei3` | `SSB10640273` | ʂ ej˨˩˦ | ʂ ej˨˩˦ |
| `pou1` | `SSB00430352` | pʰ ow˥ | pʰ ow˥ |
| `wanr2` | `SSB14480257` | w a˧˥ n ɻ | w a˧˥ n ɻ |
| `kuair4` | `SSB07000396` | kʰ w aj˥˩ ɻ | kʰ w aj˥˩ ɻ |
| `hair2` | `SSB06710256` | x aj˧˥ ɻ | x aj˧˥ ɻ |
| `chu1` | `SSB03090402` | ʈʂʰ u˥ | ʈʂʰ u˥ |

## Standard pypinyin syllables vs corpus pinyin (examples)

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

This is the P0 issue: the current inference frontend uses standard pypinyin, while training/MFA uses actual corpus pinyin. The two token sequences are not guaranteed to match.

Files: `subset_manifest_24k.jsonl`, `corpus_24k/`, `aligned_24k/`, `alignment20_24k.jsonl`, `sample_alignment/`.
