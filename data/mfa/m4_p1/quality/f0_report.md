# M4-P1 F0 Tone Review Flags

- tokens analysed: **12191**
- status: {'mismatch': 4786, 'match': 4383, 'too_short': 568, 'neutral': 900, 'ambiguous': 1554}

| corpus tone | match | mismatch | ambiguous | neutral | too_short |
|---|---|---|---|---|---|
| 1 | 2113 | 155 | 139 | 0 | 98 |
| 2 | 381 | 1915 | 403 | 0 | 148 |
| 3 | 15 | 1268 | 504 | 0 | 205 |
| 4 | 1874 | 1448 | 508 | 0 | 117 |
| 5 | 0 | 0 | 0 | 900 | 0 |

## By accent

| accent | match | mismatch | ambiguous | neutral |
|---|---|---|---|---|
| north | 3245 | 3406 | 1197 | 650 |
| others | 39 | 67 | 18 | 4 |
| south | 1099 | 1313 | 339 | 246 |

## Mismatch examples (top 20)

| utt | token | tone | F0 guess | range | slope |
|---|---|---|---|---|---|
| SSB05990346 | bei4 | 4 | 1 | 1.4 | -1.57 |
| SSB05990346 | ting2 | 2 | 1 | 0.9 | -0.86 |
| SSB05990346 | huo4 | 4 | 1 | 1.2 | -1.24 |
| SSB05990346 | zhu3 | 3 | 4 | 2.5 | -2.87 |
| SSB05990346 | dong4 | 4 | 1 | 0.5 | 0.5 |
| SSB05990346 | ting2 | 2 | 1 | 1.4 | -1.35 |
| SSB05990346 | zheng3 | 3 | 1 | 0.9 | -0.84 |
| SSB05990346 | liao2 | 2 | 1 | 1.2 | 1.27 |
| SSB05990346 | liao2 | 2 | 1 | 1.0 | 0.74 |
| SSB17450415 | quan2 | 2 | 1 | 0.1 | 0.12 |
| SSB17450415 | guo2 | 2 | 1 | 0.4 | -0.39 |
| SSB17450415 | hui3 | 3 | 4 | 2.0 | -2.28 |
| SSB17450415 | shi2 | 2 | 1 | 1.1 | -0.91 |
| SSB17450415 | wang3 | 3 | 1 | 0.7 | 0.03 |
| SSB17450415 | hu2 | 2 | 1 | 0.5 | 0.37 |
| SSB17450415 | cai2 | 2 | 1 | 1.5 | -1.48 |
| SSB02670263 | suo2 | 2 | 1 | 0.2 | 0.2 |
| SSB02670263 | you2 | 2 | 1 | 0.3 | -0.25 |
| SSB02670263 | du2 | 2 | 1 | 0.9 | 0.76 |
| SSB02670263 | yu1 | 1 | 2 | 3.0 | 2.93 |

F0 只是复核标记，不自动修改 corpus 拼音；ambiguous/mismatch 需人工复核。
