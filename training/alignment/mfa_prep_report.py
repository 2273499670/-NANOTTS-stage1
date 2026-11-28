import argparse
import json
import os


def main():
    parser = argparse.ArgumentParser(description="Compose MFA preparation report")
    parser.add_argument("--phone-report", default="data/mfa/phone_mapping_report.json")
    parser.add_argument("--corpus-stats", default="data/mfa/corpus_stats.json")
    parser.add_argument("--out", default="data/mfa/mfa_prep_report.md")
    args = parser.parse_args()

    with open(args.phone_report, "r", encoding="utf-8") as f:
        phone = json.load(f)
    with open(args.corpus_stats, "r", encoding="utf-8") as f:
        corpus = json.load(f)

    inv = phone["inventory"]
    lines = [
        "# NANOTTS Stage-1: MFA Environment & Alignment-Prep Report",
        "",
        "Status: preparation only. No full alignment run, no training, no model "
        "or dataset changes.",
        "",
        "## 1. Environment",
        "- WSL2: Ubuntu 24.04.4 LTS, x86_64; GPU visible via nvidia-smi (RTX A4000).",
        "- Miniconda 26.9.4 at `~/miniconda3` (installed from TUNA mirror).",
        "- Isolated conda env `mfa`; system Python / PyTorch / CUDA untouched.",
        "- Env Python: 3.14.10",
        "- **MFA: 3.4.5** (conda-forge, via TUNA mirror)",
        "- Install command:",
        "  `conda create -y -n mfa --override-channels -c <tuna/conda-forge> montreal-forced-aligner`",
        "",
        "## 2. Acoustic model & dictionary",
        "- Acoustic: **mandarin_mfa v3.0.0** (gmm-hmm, MFCC 13, frame shift 10 ms, "
        "feature sample rate 16000 Hz).",
        "- Dictionary: **mandarin_china_mfa v3.0.0** (Chinese word/char keys -> IPA "
        "phones with Chao tone letters).",
        "- Source: MFA pretrained model repository via `mfa model download`.",
        "- Available Mandarin acoustic versions: v2.0.0, v2.0.0a, v3.0.0.",
        "- Available Mandarin dictionaries: mandarin_china_mfa (v3.0.0), "
        "mandarin_erhua_mfa (v2), mandarin_mfa (v2), mandarin_pinyin (v2), "
        "mandarin_taiwan_mfa (v3.0.0).",
        "- Local paths:",
        "  - `~/Documents/MFA/pretrained_models/acoustic/mandarin_mfa.zip`",
        "  - `~/Documents/MFA/pretrained_models/dictionary/mandarin_china_mfa.dict`",
        "",
        "## 3. Phone-set comparison (MFA vs NanoG2P)",
        f"- MFA unique IPA phones: **{inv['mfa_phone_count']}**",
        f"- NanoG2P unique tokens (5k-utt sample): **{inv['nano_token_count']}**",
        f"- raw overlap: **{len(inv['overlap'])}** | mfa_only: {inv['mfa_only_count']} | "
        f"nano_only: {inv['nano_only_count']}",
        "- Overlap is small by design: MFA uses IPA phones + Chao tone letters, "
        "NanoG2P uses pinyin initial + toned final.",
        "",
        "### Tone representation (MFA)",
    ]
    for pattern, count in sorted(
        phone["tones"]["chao_patterns"].items(), key=lambda kv: -kv[1]
    ):
        lines.append(f"- `{pattern}`: {count}")
    lines += [
        "",
        "### Neutral tone (pinyin tone 5)",
        f"- single-char entries with neutral reading: {phone['tones']['neutral_pinyin_count']}",
        "- Observed inconsistency: some neutral readings carry NO tone letters "
        "(e.g. `m ə n`), others keep a tone (e.g. `m ə˥˩ n`).",
        "- Consequence: **do not** implement neutral tone as 'remove the digit'.",
        "- Examples:",
    ]
    for ex in phone["tones"]["neutral_examples"][:8]:
        lines.append(f"  - `{ex['pinyin']}` -> {' | '.join(ex['ipa'])}")
    lines += [
        "",
        "### Erhua",
        f"- multi-char words containing 儿 in mandarin_china_mfa: "
        f"{phone['erhua']['multi_char_er_count']}",
        f"- sample: {', '.join(phone['erhua']['multi_char_er_words'][:12])}",
        "- A dedicated `mandarin_erhua_mfa` dictionary exists but is v2 only; "
        "current use keeps erhua words from mandarin_china_mfa.",
        "",
        "### Silence",
        "- The dictionary contains no sil/sp tokens; MFA inserts silence intervals "
        "from the acoustic model at alignment time. convert_duration must treat "
        "MFA `sil`/`sp` labels accordingly.",
        "",
        "### Mapping suggestion (NOT applied)",
        f"- A pinyin-syllable -> IPA sequence table was derived from single-char "
        f"dictionary entries: **{phone['syllable_map_count']} syllables**.",
        "- Caveat: single-char pypinyin defaults are ambiguous for polyphonic "
        "characters, so the table contains noisy pairs. Use the utterance pinyin "
        "(e.g. AISHELL-3 provided pinyin) and word context for the final mapping.",
        "- Recommendation: build a pinyin(initial+final+tone) <-> IPA mapping and "
        "validate on the 200-sample alignment before merging any durations.",
        "- Full table: `data/mfa/phone_mapping_report.json`.",
        "",
        "## 4. MFA corpus",
        "- Text mode: **char** (dictionary is keyed by Chinese chars/words).",
        "- Corpora: `data/mfa/corpus/{train,seenval,val,test}`.",
        "- Audio linked by **hardlinks** (no extra wav bytes; original 24 kHz data "
        "unchanged).",
        f"- single-char dictionary keys: {corpus['dict_single_char_keys']}",
        "",
        "| set | utterances | hours | speakers | utts with OOV char | OOV char tokens |",
        "|---|---|---|---|---|---|",
    ]
    for name in ("train", "seenval", "val", "test"):
        s = corpus["sets"].get(name)
        if not s:
            continue
        lines.append(
            f"| {name} | {s['utterances']} | {s['hours']} | {s['speakers']} | "
            f"{s['oov_utterances']} | {s['oov_char_tokens']} |"
        )
    total = sum(s["utterances"] for s in corpus["sets"].values())
    total_oov = sum(s["oov_utterances"] for s in corpus["sets"].values())
    lines += [
        "",
        f"- char coverage: ~99.53% of char tokens; **{total_oov}/{total} utterances "
        f"({100.0 * total_oov / max(total, 1):.2f}%) contain at least one OOV char**.",
        "- OOV mitigation options (choose later): word-level segmentation against "
        "multi-char dictionary entries, or `mfa model add_words` with a Mandarin G2P.",
        "",
        "### MFA input sample rate",
        "- Model features are extracted at **16 kHz**. MFA resamples input wavs "
        "internally, so the 24 kHz training copies can be used directly.",
        "- No pre-resampling was performed; if a deterministic 16 kHz copy is "
        "required later, create it in a separate temp dir (do not overwrite 24 kHz).",
        "",
        "## 5. 20 random pre-alignment samples",
        "",
    ]
    for i, s in enumerate(corpus["samples"], 1):
        oov = "".join(s["oov_chars"]) or "-"
        lines.append(
            f"{i}. `{s['id']}` | {s['speaker']} | {s['text']} | "
            f"pinyin: {s['pinyin']} | OOV: {oov}"
        )
    lines += [
        "",
        "## 6. Pause / decisions before alignment",
        "1. Char mode (99.5% coverage) vs word-level segmentation to cut the 4.70% OOV.",
        "2. Final pinyin<->IPA mapping table (must handle polyphonic chars + neutral tone).",
        "3. OOV handling: quarantine vs add_words vs pronunciation expansion.",
        "",
        "No full MFA alignment has been started.",
    ]

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"report: {args.out}")
    print(f"sets: {total} utts, OOV utts {total_oov} ({100.0*total_oov/max(total,1):.2f}%)")


if __name__ == "__main__":
    main()
