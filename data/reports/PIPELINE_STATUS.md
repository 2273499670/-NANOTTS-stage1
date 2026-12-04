# NANOTTS Stage-1 Pipeline Status

Last updated: 2026-11-28

| Workstream | Status | Evidence / next gate |
|---|---|---|
| AISHELL-3 full import and audit | Reported complete by Rider; not independently reproduced in GitHub | User-supplied audit: 88,035 utterances, 218 speakers, 85.618 h. Raw audio and manifest are not committed. |
| Actual corpus-pinyin preservation | Implemented on stage1/base-0.1-preflight | Importer now retains word-level pronunciation and pinyin token fields. Run on local source corpus and inspect samples. |
| 1,000-utterance M4-P1 | Complete pilot | data/mfa/m4_p1/reports/m4_p1_report.md. |
| Full 88k MFA alignment | Not started | Requires local WSL2 audio corpus and explicit full-run approval. |
| Full phone-duration manifest | Not generated | Convert only after full MFA alignment and sample QA. |
| Speaker/text split v2 | Implemented, not run against full local manifest | 178/20/20 speaker split; seenval and unseen_text text groups. |
| Acoustic MFA dataset | Implemented, not locally executed | Strictly requires alignment; no pypinyin/equal-duration fallback. |
| Acoustic validation | Implemented, not locally executed | Uses held-out seenval loader. |
| Pitch/energy supervision | Pending | No verified labels yet; indirect mel-loss gradients only. |
| Vocoder | Baseline only | Current trainer uses waveform L1; not full adversarial HiFi-GAN. |
| Inference frontend compatibility | Blocked / decision needed | Standard pypinyin frontend does not yet map to MFA IPA training phones. |
| Human boundary reference | PENDING | 100-record workbench exists; no human labels claimed. |
| GPU benchmark | Not run | Requires user's WSL2 RTX A4000. |
| Formal training | Not started | Do not start until preflight, benchmark, and inference phone policy are reviewed. |

## Required next local gates

1. Run importer and normalization, verify corpus-pinyin examples including non-standard and erhua forms.
2. Run split generation and verify zero speaker leakage and zero normalized-text leakage among train / seenval / unseen_text.
3. Run full MFA only after approval; validate at least 200 sampled alignments.
4. Convert phone durations; reject/quarantine all duration sums that do not equal the exact Mel frame count.
5. Run read-only preflight, then 100-step smoke test and 500-step throughput benchmark.
6. Review inference frontend and vocoder limitations before any end-to-end quality claim.
