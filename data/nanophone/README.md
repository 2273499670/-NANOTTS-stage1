# NanoPhone v1 design artifacts

Status: design-only. No NanoG2P, formal vocabulary, model, Dataset or Trainer changes; no full MFA and no training.

Start with:

- `nanophone_design_report.md` — A/B comparison, recommended A′, NanoPhone v1 interface, source policy, MFA mapping and pilot results.

Pronunciation audit (Task 1):

- `pronunciation_audit_report.md`
- `pronunciation_audit.csv` — word-level audit
- `pronunciation_audit_tokens.csv` — token-level frequency/source
- `erhua_tokens.csv`, `neutral_tokens.csv`
- `polyphonic_chars.csv`, `multi_reading_words.csv`
- `speaker_variant_candidates.csv`
- `mfa_lexicon_gaps.csv`
- `pronunciation_audit_summary.json`

NanoPhone v1 mapping (Task 3):

- `nanophone_inventory_v1.json` — 118 units
- `mfa_to_nanophone_v1.json` — 144 MFA phone variants (142 + sil/spn)
- `mapping_exceptions.json` — ambiguous roles, neutral allophones, one-to-many; no silent drop

20-utterance regression (Task 5):

- `pilot20_nanophone_regression.md` / `.json`

Build scripts (reproducibility only):

- `build_audit.py`
- `build_mapping.py`

Key result: 1,920/1,920 corpus tokens and 144/144 MFA phone variants map; 20/20 phone sequence, duration order and `sum(duration)==mel_frames`; `chu1` (滁), `pou1`, `shei3`, erhua and neutral cases preserved.
