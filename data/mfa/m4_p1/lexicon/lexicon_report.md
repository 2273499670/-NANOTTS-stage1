# M4-P1 Lexicon & Phone Validation

Three-way check: official Mandarin pinyin G2P (`mandarin_pinyin.dict`) vs our pinyin->IPA vs MFA v3 phone set.

- distinct corpus pinyin tokens: **1920**; total occurrences: **997997**
- status: {'match': 1674, 'missing_official': 244, 'manual_added': 2}
- OOV / missing IPA: **0** (never dropped; listed in `oov.csv`)
- invalid phones (not in MFA v3 142-phone set): **0**
- tone mismatches vs token tone: **0**
- initial mismatches vs official pinyin units: **0**
- official dictionary missing token: **244**
- corrected by initial-allophone validation: **3**

## pou1 / shei3

- `pou1`: official `p ou1`; our IPA `pʰ ow˥`; status **manual_added**
- `shei3`: official `sh ei3`; our IPA `ʂ ej˨˩˦`; status **manual_added**

## Top inconsistencies

- `dianr3` (n=401): official ``; ours `t j e˨˩˦ n ɻ`; missing_official
- `hair2` (n=109): official ``; ours `x aj˧˥ ɻ`; missing_official
- `dianr2` (n=105): official ``; ours `t j e˧˥ n ɻ`; missing_official
- `ger1` (n=102): official ``; ours `k o˥ ɻ`; missing_official
- `nar3` (n=97): official ``; ours `n a˨˩˦ ɻ`; missing_official
- `kuair4` (n=82): official ``; ours `kʰ w aj˥˩ ɻ`; missing_official
- `wanr2` (n=57): official ``; ours `w a˧˥ n ɻ`; missing_official
- `shir4` (n=55): official ``; ours `ʂ ʐ̩˥˩ ɻ`; missing_official
- `zher4` (n=51): official ``; ours `ʈʂ o˥˩ ɻ`; missing_official
- `nar4` (n=39): official ``; ours `n a˥˩ ɻ`; missing_official
- `mei5` (n=32): official ``; ours `m ej`; missing_official
- `menr2` (n=31): official ``; ours `m ə˧˥ n ɻ`; missing_official
- `you5` (n=24): official ``; ours `j ow`; missing_official
- `haor4` (n=22): official ``; ours `x aw˥˩ ɻ`; missing_official
- `guanr3` (n=22): official ``; ours `k w a˨˩˦ n ɻ`; missing_official
- `pair2` (n=17): official ``; ours `pʰ aj˧˥ ɻ`; missing_official
- `weir4` (n=17): official ``; ours `w ej˥˩ ɻ`; missing_official
- `huir3` (n=16): official ``; ours `xʷ ej˨˩˦ ɻ`; missing_official
- `yuanr2` (n=15): official ``; ours `ɥ e˧˥ n ɻ`; missing_official
- `jianr4` (n=15): official ``; ours `tɕ e˥˩ n ɻ`; missing_official
- `banr4` (n=14): official ``; ours `p a˥˩ n ɻ`; missing_official
- `huir4` (n=12): official ``; ours `xʷ ej˥˩ ɻ`; missing_official
- `tiaor2` (n=12): official ``; ours `tʰ j aw˧˥ ɻ`; missing_official
- `huor3` (n=11): official ``; ours `xʷ o˨˩˦ ɻ`; missing_official
- `fenr4` (n=11): official ``; ours `f ə˥˩ n ɻ`; missing_official
- `quanr4` (n=11): official ``; ours `tɕʷ e˥˩ n ɻ`; missing_official
- `mingr2` (n=10): official ``; ours `mʲ i˧˥ ŋ ɻ`; missing_official
- `ger2` (n=10): official ``; ours `k o˧˥ ɻ`; missing_official
- `bianr1` (n=10): official ``; ours `p j e˥ n ɻ`; missing_official
- `yong5` (n=9): official ``; ours `j u ŋ`; missing_official

## Notes

- `pou1`: official `p ou1` -> `pʰ ow˥` (manual, tone 1).
- `shei3`: official `sh ei3` -> `ʂ ej˨˩˦` (manual, tone 3).
- Manual additions are marked `manual_added`; original corpus pinyin is preserved.
- `tone_mismatch` compares our IPA Chao tone to the corpus token tone; a neutral tone is treated as tone 5.
- Full per-token comparison: `official_vs_ours.csv`.
