import argparse
import json
import os
import sys
from collections import Counter, defaultdict

from pypinyin import Style, lazy_pinyin

from training.text.g2p import chinese_to_phonemes

CHAO = set("˥˦˧˨˩")
CJK = lambda ch: "\u4e00" <= ch <= "\u9fff"


def parse_dict(path):
    word_phones = defaultdict(list)
    inventory = Counter()
    lines = 0
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line.strip():
                continue
            lines += 1
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            word = parts[0]
            phones = tuple(p for p in parts[-1].split() if p)
            word_phones[word].append(phones)
            for p in phones:
                inventory[p] += 1
    return word_phones, inventory, lines


def nano_inventory(manifest_path, limit):
    inv = Counter()
    seen = 0
    with open(manifest_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            for token in chinese_to_phonemes(row.get("text", "")):
                inv[token] += 1
            seen += 1
            if limit and seen >= limit:
                break
    return inv


def tone_letters(phone):
    return "".join(ch for ch in phone if ch in CHAO)


def strip_tone(phone):
    return "".join(ch for ch in phone if ch not in CHAO)


def syllable_of(ch):
    vals = lazy_pinyin(ch, style=Style.TONE3, neutral_tone_with_five=True, errors="ignore")
    return vals[0] if vals else None


def erhua_of(ch):
    vals = lazy_pinyin(ch, style=Style.FINALS, errors="ignore")
    return bool(vals and vals[0] == "er")


def main():
    parser = argparse.ArgumentParser(description="Compare MFA Mandarin phones with NanoG2P")
    parser.add_argument("--dict", default="data/mfa/mandarin_china_mfa.dict")
    parser.add_argument("--manifest", default="data/processed/manifest_norm.jsonl")
    parser.add_argument("--limit", type=int, default=5000)
    parser.add_argument("--out-dir", default="data/mfa")
    args = parser.parse_args()

    word_phones, mfa_inv, n_lines = parse_dict(args.dict)
    nano_inv = nano_inventory(args.manifest, args.limit)

    mfa_phones = set(mfa_inv)
    nano_tokens = set(nano_inv)

    syllable_map = {}
    neutral_examples = []
    erhua_words = []
    for word, seqs in word_phones.items():
        if len(word) == 1 and CJK(word):
            syl = syllable_of(word)
            if syl:
                vals = sorted({" ".join(s) for s in seqs})
                syllable_map[syl] = vals
                if syl.endswith("5"):
                    neutral_examples.append({"char": word, "pinyin": syl, "ipa": vals})
            if erhua_of(word):
                erhua_words.append({"char": word, "pinyin": syl})
    erhua_multi = [w for w in word_phones if "儿" in w and len(w) > 1]

    tone_patterns = Counter()
    for phone, count in mfa_inv.items():
        t = tone_letters(phone)
        if t:
            tone_patterns[t] += count

    silence_tokens = sorted(
        p for p in mfa_phones if p.lower() in {"sil", "sp", "spn", "<eps>", ""}
    )

    report = {
        "meta": {
            "dict_path": os.path.abspath(args.dict),
            "dict_lines": n_lines,
            "dict_words": len(word_phones),
            "manifest": os.path.abspath(args.manifest),
            "nano_sample_utterances": args.limit,
        },
        "inventory": {
            "mfa_phone_count": len(mfa_phones),
            "nano_token_count": len(nano_tokens),
            "overlap": sorted(mfa_phones & nano_tokens),
            "mfa_only_count": len(mfa_phones - nano_tokens),
            "nano_only_count": len(nano_tokens - mfa_phones),
            "mfa_phones": sorted(mfa_phones),
            "nano_tokens": sorted(nano_tokens),
        },
        "tones": {
            "chao_patterns": dict(tone_patterns),
            "neutral_pinyin_count": sum(1 for s in syllable_map if s.endswith("5")),
            "neutral_examples": neutral_examples[:30],
        },
        "erhua": {
            "single_char_er_samples": erhua_words[:20],
            "multi_char_er_words": sorted(erhua_multi)[:30],
            "multi_char_er_count": len(erhua_multi),
        },
        "silence_tokens": silence_tokens,
        "syllable_map_count": len(syllable_map),
        "syllable_map": syllable_map,
    }

    os.makedirs(args.out_dir, exist_ok=True)
    json_path = os.path.join(args.out_dir, "phone_mapping_report.json")
    md_path = os.path.join(args.out_dir, "phone_mapping_report.md")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    inv = report["inventory"]
    lines = [
        "# MFA vs NanoG2P Phone Comparison",
        "",
        f"- MFA dictionary: `{report['meta']['dict_path']}`",
        f"- dictionary entries: {report['meta']['dict_words']}",
        f"- MFA unique phones: {inv['mfa_phone_count']}",
        f"- NanoG2P unique tokens (sample): {inv['nano_token_count']}",
        f"- raw overlap: {len(inv['overlap'])}",
        f"- mfa_only: {inv['mfa_only_count']}, nano_only: {inv['nano_only_count']}",
        "",
        "## Tone representation (MFA Chao letters)",
    ]
    for pattern, count in sorted(tone_patterns.items(), key=lambda kv: -kv[1]):
        lines.append(f"- `{pattern}`: {count}")
    lines += [
        "",
        "## Neutral tone (pinyin tone 5)",
        f"- single-char entries with neutral tone: {report['tones']['neutral_pinyin_count']}",
    ]
    for ex in neutral_examples[:10]:
        lines.append(f"- `{ex['pinyin']}` -> {' | '.join(ex['ipa'])}")
    lines += [
        "",
        "## Erhua",
        f"- multi-char words containing 儿: {report['erhua']['multi_char_er_count']}",
        f"- sample: {', '.join(report['erhua']['multi_char_er_words'][:10])}",
        "",
        "## Silence tokens in dictionary",
        f"- {report['silence_tokens'] or '(none found)'}",
        "",
        "## Syllable mapping suggestions (pinyin -> MFA IPA)",
        f"- distinct pinyin syllables mapped: {report['syllable_map_count']}",
    ]
    for syl in list(sorted(syllable_map))[:25]:
        lines.append(f"- `{syl}` -> {' | '.join(syllable_map[syl])}")
    lines += [
        "",
        "NOTE: raw overlap is expected to be small because MFA uses IPA phones with",
        "Chao tone letters while NanoG2P uses pinyin initial + toned final. Do not",
        "assume the mapping from this table alone; it is a suggestion for review.",
    ]
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    # ascii-only console summary
    print(f"dict entries: {len(word_phones)}, MFA phones: {len(mfa_phones)}, "
          f"nano tokens: {len(nano_tokens)}, overlap: {len(mfa_phones & nano_tokens)}")
    print(f"tone patterns: {len(tone_patterns)}, neutral examples: {len(neutral_examples)}, "
          f"syllable map: {len(syllable_map)}")
    print(f"report: {json_path}")
    print(f"summary: {md_path}")


if __name__ == "__main__":
    main()
