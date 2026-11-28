# NANOTTS M4-P1 — Actual-Pinyin Alignment Validation (1,000 utterances)

Status: complete; paused for review. No full 88,030 alignment, no official duration, no training, no model changes.

## 1. Frozen baseline

- MFA 3.4.5, Python 3.14.10, Ubuntu 24.04.4 LTS (WSL2), NVIDIA RTX A4000
- acoustic `mandarin_mfa v3.0.0`, dictionaries `mandarin_china_mfa v3.0.0` / `mandarin_pinyin v2`
- 25 file hashes + 200-TextGrid aggregate + 3 MFA model hashes recorded in `baseline/`.

## 2. Selection (1,000)

- 200 base + 800 new; **218 speakers**, **0.87 h**
- reasons: {'base_200': 200, 'rare_cover': 600, 'erhua': 40, 'neutral': 40, 'south': 40, 'nonstd': 40, 'high_accent': 15, 'rare_token': 15, 'tone_diverse': 10}
- accent: {'north': 725, 'south': 266, 'others': 9}; split: {'test': 98, 'train': 771, 'seenval': 39, 'val': 92}
- pinyin token coverage: **1722/1920** distinct; occurrence coverage **99.148%**
- pou1 covered: True; shei3 covered: True

## 3. Dictionary / phone validation

- OOV **0**, invalid phones **0**, tone mismatches **0**, initial mismatches **0**
- fixed initial errors: **3** (sha4/sa3/chuai1)
- manual additions: **pou1** `pʰ ow˥`, **shei3** `ʂ ej˨˩˦`
- official pinyin dictionary missing erhua/colloquial tokens: **244**, all covered by our generated IPA

## 4. Alignment

- **1000/1000 aligned**, 0 OOV, 0 issues
- zero-duration phones **0**; mean speech coverage **0.9288**; timeline **1.0**
- word-level pinyin, phone sequence and time boundaries retained in `aligned/`

## 5. Quality / F0 / manual reference

- by accent quality: see `reports/quality_by_speaker_accent.md` (north/south/others); no systemic alignment issue.
- F0 flags: {'mismatch': 4786, 'match': 4383, 'too_short': 568, 'neutral': 900, 'ambiguous': 1554} (review only; heuristic is weak on short nuclei / tone sandhi).
- manual boundary package: **100 sentences** in `manual_workbench/`; human reference **PENDING**.
- interim automatic valley proxy vs MFA: start mean 13.53 ms (p90 47.5), end mean 34.44 ms (p90 92.8).

## 6. Deliverables

- `aligned/` — 1,000 pinyin-mode TextGrids
- `selection/selection_1000.json`, `selection_report.md`
- `lexicon/corpus_pinyin_ipa.dict`, `official_vs_ours.csv`, `lexicon_report.md`
- `quality/alignment_report.md/json`, `by_speaker.csv`, `by_accent.csv`, `f0_flags.csv`, `f0_report.md`
- `manual_workbench/index.html` (offline waveform workbench), `manual_reference_template.csv`
- `reports/` (dictionary, phone diff, quality, F0, manual error, integrity) — this file

## 7. Pause / next decisions

1. Complete the 100 human reference boundaries via `manual_workbench/index.html` and export JSON; then re-run the boundary error comparison.
2. Review F0 mismatch/ambiguous flags (they are candidates, not corrections).
3. Cover the remaining 198 rare pinyin tokens in the full run (only 0.85% of occurrences).
4. Approve the full 88,030 pinyin-mode alignment (M4) — not started.
5. Decide inference policy (standard Mandarin vs dataset accent conditioning).

No full alignment, official duration, training or model changes were performed.
