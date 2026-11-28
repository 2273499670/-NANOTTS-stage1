# NANOTTS Stage-1 Pipeline Status

Last updated: 2026-11-28

## Canonical direction

Use the **actual pronunciation recorded in the corpus** (AISHELL-3 `content.txt`, word-level
pinyin including erhua) as the phoneme target, and align with a generated **pinyin -> IPA**
lexicon. Do **not** isolate/discard accented speakers or utterances.

- Pinyin-mode alignment works on a 200-utterance pilot: **200/200**, 0 zero-duration phones,
  timeline coverage 1.0.
- `滁` aligns as `ʈʂʰ u˥` (actual `chu1`), fixing the char-mode error `u˧˥` (`chu2`).
- Lexicon coverage: 1,920 corpus pinyin tokens; exact 97.78%, base fallback 1.98%,
  erhua/extras 0.24%, missing 2 syllables / 8 tokens (`pou1`, `shei3`), 0 invalid phones.

## Canonical artifacts

- `data/mfa/pinyin_lexicon/corpus_pinyin_ipa.dict` + `coverage_report.md`
- `data/mfa/pinyin_pilot_200/` (200 pinyin-mode alignments + report)
- `data/mfa/pinyin_pilot/` (single 滁 verification)
- `data/reports/accent_audit/` (accent/deviation audit for grouping and flagging, not deletion)

## Deprecated / not used

- `data/mfa/m3_human_review/` — standard pypinyin + char-mode slicing workbench.
- `data/splits/manifest_stage1A.jsonl`, `stage1_split_accentA.json`, `stage1A_*` — Policy A1
  isolation split; optional fallback only.
- Standard-pypinyin char-mode alignment as the **training target** (it mismatches actual audio).

## Pending decisions / next steps

1. Patch `pou1` / `shei3` (8 tokens) in the lexicon.
2. Add F0-based tone verification for ambiguous corpus tones (e.g. `起 qi2` where F0 is unclear).
3. Approve and run the full 88,030 **pinyin-mode** alignment (M4). Not started.
4. Decide the text-frontend/inference policy: standard Mandarin vs faithful dataset accent
   (accent conditioning / dual frontend), because training on actual pinyin teaches the model
   the dataset's actual pronunciations.
5. Do not generate official duration or start training until M4 is approved.

## Constraints still in force

- No changes to the official MFA dictionary or NanoG2P.
- No full alignment, official duration, or training without explicit approval.
- Original audio/manifest/split remain untouched; all new results are separate files.
