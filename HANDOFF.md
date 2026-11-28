# NANOTTS — Project Handoff

Last updated: 2026-11-28

## Project target

NANOTTS is a non-autoregressive, multispeaker Mandarin TTS project:

text -> pronunciation frontend -> prosody / speaker conditioning -> NanoAcoustic mel -> NanoVocoder PCM -> ONNX -> UE NNE.

The first milestone is NANOTTS Base 0.1: intelligible Mandarin, distinguishable seen-speaker timbres, natural pauses, and stable long utterances. Stage-1 uses a learned speaker embedding table; it is not zero-shot speaker cloning.

## Data status and provenance

The user supplied a Rider full-dataset audit report stating 88,035 utterances, 218 speakers, 85.618 hours, 44.1 kHz mono, five clipped recordings, and the listed audio/text statistics. That report is an external execution result and has not been independently recomputed from WAVs in this GitHub repository.

The raw corpus, 24 kHz normalized WAVs, full manifest, MFA corpus, and full TextGrids are intentionally not committed. Therefore the reported 88,035-row audit cannot be reproduced from this checkout alone.

AISHELL-3 content.txt contains actual spoken word-level pinyin. The importer must preserve this source pronunciation. Do not replace it with standard pypinyin. Examples include 滁 chu1, 玩儿 wanr2, and 点儿 dianr3.

## M4-P1 pilot: completed, not full-corpus alignment

Curated M4-P1 artifacts in data/mfa/m4_p1 record:

- 1,000 utterances: 200 base + 800 stratified; 218 speakers; approximately 0.87 hours.
- 1,722/1,920 distinct pinyin token types covered; 99.148% occurrence-weighted coverage.
- pou1 and shei3 covered; three initial corrections sha4, sa3, chuai1.
- Lexicon report records zero OOV, invalid phone, tone mismatch, and initial mismatch for this pilot.
- 1,000/1,000 pilot TextGrids exported; zero-duration phones reported as zero in the pilot report.
- F0 flags are review candidates only; no automatic pinyin correction.
- Human reference boundaries for the 100-sentence workbench remain PENDING. Automatic valley proxy results are not human labels.

No full 88k alignment, official full duration manifest, or model training has been run.

## Base 0.1 preflight implementation

The branch stage1/base-0.1-preflight contains a preparation implementation for review:

- AISHELL-3 importer retains word_pronunciations and pinyin_tokens from content.txt.
- MFA preparation defaults to corpus_pinyin and refuses to silently substitute pypinyin.
- Split generator supports 178 train / 20 unseen-speaker validation / 20 unseen-speaker test, plus seenval and unseen_text subsets grouped by normalized text.
- Duration conversion uses the centered-STFT Mel frame convention, emits exact per-phone frame counts, includes silence/gaps as explicit <sil>, and quarantines bad records rather than uniformly distributing durations.
- Acoustic dataset consumes MFA phone labels and durations; no character-pypinyin or equal-duration fallback.
- Acoustic trainer includes log-duration supervision and a real seenval validation loader.
- Evaluation mel metrics use teacher-forced MFA phones and durations. They are not free-running TTS metrics or subjective quality measures.
- A read-only preflight checker, unit tests, and bounded throughput benchmark entry point are included.
- Existing capped RMS normalization retains original peak/RMS/gain and trim-offset metadata. It should write derived WAVs only; do not overwrite source WAVs.

The code has not been executed in the user's WSL2 environment. Treat it as staged implementation pending local tests, not as verified data output.

## Important remaining blockers

1. Full corpus pinyin-mode MFA alignment and duration conversion are not run. M4-P1 is only a 1,000-utterance pilot.
2. Full normalized manifest and WAVs are not present in this repo. Run the documented commands on the user's machine.
3. Pitch and energy targets are not yet extracted into supervised labels. In the current preparation pass those heads receive only indirect gradients through mel reconstruction; do not report supervised pitch/energy loss.
4. Inference frontend still needs a deliberate policy decision. Existing inference code uses standard pypinyin, which does not automatically match the corpus-pinyin -> IPA training vocabulary. Decide standard Mandarin frontend vs accent-conditioned / dual frontend, then implement and test that exact mapping before claiming end-to-end inference.
5. Vocoder trainer is currently a waveform-L1 baseline, not a full HiFi-GAN generator/discriminator implementation. Train it separately and treat its quality as a baseline.
6. Zero-shot speaker cloning is not supported by the Stage-1 speaker embedding table. The unseen-speaker sets are reserved for NanoSpeakerEncoder work and must not be mixed into seen-speaker quality scores.
7. Manual boundary reference remains PENDING; do not fabricate human review completion.

## Local execution sequence

See STAGE1_PREFLIGHT.md for the full command sequence. In short:

1. Import corpus pinyin and create a new manifest.
2. Create separate 24 kHz normalized training WAVs, excluding clipped utterances while retaining source metadata.
3. Generate the 178/20/20 speaker split plus seenval and unseen_text groups.
4. Prepare corpus-pinyin MFA input, run MFA in WSL2, validate a 200-utterance sample, convert TextGrids to durations, and quarantine failures.
5. Run training.preflight.
6. Run 100-step smoke test, then 500-step throughput benchmark on RTX A4000.
7. Only after reviewing the measured throughput, validation behavior, and data QA should 5k and then 30k formal training be considered.

## Guardrails

- Do not modify the official MFA dictionary or erase the corpus pronunciation layer.
- Do not overwrite original WAVs, original manifests, or frozen M4-P1 artifacts.
- Do not run full alignment or formal training without explicit approval.
- Keep every failed alignment / OOV / suspicious pronunciation visible in reports; never silently drop it.
