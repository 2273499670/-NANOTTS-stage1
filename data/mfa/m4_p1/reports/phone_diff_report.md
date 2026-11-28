# M4-P1 Phone/Mapping Difference Report

- official pinyin dictionary: `mandarin_pinyin v2`
- acoustic model: `mandarin_mfa v3.0.0`
- 0 invalid phones, 0 tone mismatches, 0 initial mismatches after allophone-aware validation.

## Official pinyin G2P missing tokens (ours generated)

- `dianr3` (n=401): official missing; ours `t j e˨˩˦ n ɻ`
- `hair2` (n=109): official missing; ours `x aj˧˥ ɻ`
- `dianr2` (n=105): official missing; ours `t j e˧˥ n ɻ`
- `ger1` (n=102): official missing; ours `k o˥ ɻ`
- `nar3` (n=97): official missing; ours `n a˨˩˦ ɻ`
- `kuair4` (n=82): official missing; ours `kʰ w aj˥˩ ɻ`
- `wanr2` (n=57): official missing; ours `w a˧˥ n ɻ`
- `shir4` (n=55): official missing; ours `ʂ ʐ̩˥˩ ɻ`
- `zher4` (n=51): official missing; ours `ʈʂ o˥˩ ɻ`
- `nar4` (n=39): official missing; ours `n a˥˩ ɻ`
- `mei5` (n=32): official missing; ours `m ej`
- `menr2` (n=31): official missing; ours `m ə˧˥ n ɻ`
- `you5` (n=24): official missing; ours `j ow`
- `haor4` (n=22): official missing; ours `x aw˥˩ ɻ`
- `guanr3` (n=22): official missing; ours `k w a˨˩˦ n ɻ`
- `pair2` (n=17): official missing; ours `pʰ aj˧˥ ɻ`
- `weir4` (n=17): official missing; ours `w ej˥˩ ɻ`
- `huir3` (n=16): official missing; ours `xʷ ej˨˩˦ ɻ`
- `yuanr2` (n=15): official missing; ours `ɥ e˧˥ n ɻ`
- `jianr4` (n=15): official missing; ours `tɕ e˥˩ n ɻ`
- `banr4` (n=14): official missing; ours `p a˥˩ n ɻ`
- `huir4` (n=12): official missing; ours `xʷ ej˥˩ ɻ`
- `tiaor2` (n=12): official missing; ours `tʰ j aw˧˥ ɻ`
- `huor3` (n=11): official missing; ours `xʷ o˨˩˦ ɻ`
- `fenr4` (n=11): official missing; ours `f ə˥˩ n ɻ`
- `quanr4` (n=11): official missing; ours `tɕʷ e˥˩ n ɻ`
- `mingr2` (n=10): official missing; ours `mʲ i˧˥ ŋ ɻ`
- `ger2` (n=10): official missing; ours `k o˧˥ ɻ`
- `bianr1` (n=10): official missing; ours `p j e˥ n ɻ`
- `yong5` (n=9): official missing; ours `j u ŋ`
- `lir4` (n=9): official missing; ours `ʎ i˥˩ ɻ`
- `guanr4` (n=9): official missing; ours `k w a˥˩ n ɻ`
- `benr3` (n=9): official missing; ours `p ə˨˩˦ n ɻ`
- `quanr1` (n=8): official missing; ours `tɕʷ e˥ n ɻ`
- `nvr3` (n=8): official missing; ours `ɲ y˨˩˦ ɻ`
- `pianr4` (n=8): official missing; ours `pʰ j e˥˩ n ɻ`
- `banr1` (n=8): official missing; ours `p a˥ n ɻ`
- `yuer4` (n=8): official missing; ours `ɥ e˥˩ ɻ`
- `banr3` (n=7): official missing; ours `p a˨˩˦ n ɻ`
- `mianr4` (n=7): official missing; ours `m j e˥˩ n ɻ`

## Manual additions

- `pou1`: official `p ou1` -> ours `pʰ ow˥`
- `shei3`: official `sh ei3` -> ours `ʂ ej˨˩˦`

## Corrected tokens

- `sha4`: `ɕ a˥˩` -> `ʂ a˥˩`
- `sa3`: `ɕ e˨˩˦ n` -> `s a˨˩˦`
- `chuai1`: `ʈʂ w ej˥` -> `ʈʂʰ w aj˥`

No inconsistency was silently removed; all differences are listed in `official_vs_ours.csv`.
