# M4-P1 Selection (1,000 utterances)

- total **1000**: 200 base + 800 new
- speakers **218**, hours **0.87**
- by reason: {'base_200': 200, 'rare_cover': 600, 'erhua': 40, 'neutral': 40, 'south': 40, 'nonstd': 40, 'high_accent': 15, 'rare_token': 15, 'tone_diverse': 10}
- by accent: {'north': 725, 'south': 266, 'others': 9}
- by split: {'test': 98, 'train': 771, 'seenval': 39, 'val': 92}
- tones: {'4': 3947, '1': 2505, '2': 2847, '3': 1992, '5': 900}
- distinct pinyin tokens covered: **1722/1920**
- uncovered tokens: ['ang2', 'bai5', 'ban2', 'bang2', 'bang3', 'bao5', 'beng1', 'benr3', 'bi1', 'bian3', 'bu1', 'cai1', 'can2', 'cang2', 'cang3', 'cao2', 'cen2', 'ceng1', 'chang1', 'che3', 'chong4', 'chun3', 'cou4', 'cu2', 'cun4', 'dai2', 'dai3', 'dan3', 'dang2', 'dao5', 'de3', 'ding2', 'dong2', 'dou3', 'du5', 'duo3', 'er5', 'fan5', 'fei3', 'feng2', 'fou2', 'ga4', 'ge3', 'geng3', 'guai1', 'guo5', 'hang4', 'hao5', 'hong1', 'hu3', 'hu5', 'hua5', 'huan5', 'huang1', 'huir3', 'huor3', 'jia2', 'jing5', 'jiong3', 'ju5', 'juan1', 'juan3', 'juan4', 'ka1', 'ka2', 'kai2', 'kan2', 'kang2', 'kang4', 'ken3', 'keng1', 'kong2', 'ku2', 'kuair4', 'kuan1', 'lai3', 'lai4', 'leng2', 'liang5', 'liao3', 'lin4', 'lir4', 'liu1', 'lu1', 'lu3', 'luan2', 'luan4', 'luo3', 'me1', 'menr2', 'mian3', 'mian5', 'mie4', 'ming5', 'mingr2', 'mo1', 'mo3', 'mu2', 'mu5', 'nai4', 'nen4', 'nian3', 'niang5', 'niao3', 'nuan2', 'nuo4', 'o5', 'ou2', 'pair2', 'pan1', 'pao1', 'pen1', 'peng1', 'pi4', 'pian2', 'piao1', 'piao2', 'piao3', 'po1', 'qian3', 'qiang1', 'qin4', 'qin5', 'qiong2', 'qu5', 'quanr1', 'quanr4', 'rang3', 'ren5', 'rou2', 'sai1', 'san2', 'san3', 'sao4', 'sen3', 'sen5', 'sha3', 'shang2', 'she3', 'shuan4', 'shuo3', 'shuo4', 'sou4', 'su3', 'suan1', 'sui1', 'ta2', 'ta3', 'ta4', 'ta5', 'tan1', 'tan5', 'tang1', 'tang3', 'tang4', 'ti5', 'tiao1', 'tie2', 'ting5', 'tou5', 'tun1', 'tun2', 'tuo3', 'tuo4', 'wa3', 'wai1', 'wan1', 'weng1', 'wu5', 'xing3', 'xuan4', 'yang5', 'ye1', 'yi5', 'yingr2', 'yong5', 'yuanr2', 'yun1', 'yun3', 'zai1', 'zai2', 'ze5', 'zei2', 'zen1', 'zhai1', 'zhai3', 'zhen2', 'zher4', 'zhou3', 'zhou4', 'zhuan2', 'zhui1', 'zhui4', 'zhuo2', 'zou1', 'zou2', 'zu4', 'zuan4']
- pou1 covered: True; shei3 covered: True

## Notes

- Base 200 are the M3 pinyin-mode validation set; new 800 are stratified.
- Selection is deterministic (seed 2026); no audio moved/deleted.
- `selection_1000.json` records pinyin and selection reason per utterance.
