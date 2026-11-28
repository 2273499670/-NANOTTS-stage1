import argparse
import json
import os
import random
from collections import defaultdict

from pypinyin import Style, lazy_pinyin


def load_dict_single(path):
    single = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 2 and len(parts[0]) == 1 and "\u4e00" <= parts[0] <= "\u9fff":
                single.setdefault(parts[0], parts[-1].split())
    return single


def main():
    parser = argparse.ArgumentParser(description="MFA corpus statistics + OOV + samples")
    parser.add_argument("--dict", default="data/mfa/mandarin_china_mfa.dict")
    parser.add_argument("--manifest", default="data/processed/manifest_norm.jsonl")
    parser.add_argument("--split", default="data/splits/stage1_split.json")
    parser.add_argument("--corpus-root", default="data/mfa/corpus")
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--out", default="data/mfa/corpus_stats.json")
    args = parser.parse_args()

    single = load_dict_single(args.dict)
    with open(args.split, "r", encoding="utf-8-sig") as f:
        split = json.load(f)
    with open(args.manifest, "r", encoding="utf-8") as f:
        manifest = [json.loads(l) for l in f if l.strip()]

    stats = defaultdict(lambda: {"utterances": 0, "seconds": 0.0, "speakers": set(),
                                 "oov_utts": 0, "oov_chars": 0})
    oov_chars = defaultdict(int)
    for row in manifest:
        name = split["utterance"].get(row["id"], "unassigned")
        s = stats[name]
        s["utterances"] += 1
        s["seconds"] += float(row.get("duration", 0.0))
        s["speakers"].add(row.get("speaker"))
        missing = [ch for ch in row.get("text", "") if "\u4e00" <= ch <= "\u9fff" and ch not in single]
        if missing:
            s["oov_utts"] += 1
            s["oov_chars"] += len(missing)
            for ch in missing:
                oov_chars[ch] += 1

    rng = random.Random(args.seed)
    sample = rng.sample(manifest, min(args.samples, len(manifest)))
    samples = []
    for row in sample:
        text = row.get("text", "")
        chars = [ch for ch in text if "\u4e00" <= ch <= "\u9fff"]
        pinyin = lazy_pinyin(text, style=Style.TONE3, neutral_tone_with_five=True, errors="ignore")
        samples.append({
            "id": row["id"],
            "speaker": row.get("speaker"),
            "wav": row.get("wav"),
            "text": text,
            "pinyin": " ".join(pinyin),
            "dict_phones": [{"char": ch, "phones": single.get(ch)} for ch in chars[:20]],
            "oov_chars": [ch for ch in chars if ch not in single],
        })

    report = {
        "dict_single_char_keys": len(single),
        "corpus_root": os.path.abspath(args.corpus_root),
        "sets": {
            name: {
                "utterances": s["utterances"],
                "hours": round(s["seconds"] / 3600.0, 4),
                "speakers": len(s["speakers"]),
                "oov_utterances": s["oov_utts"],
                "oov_char_tokens": s["oov_chars"],
            }
            for name, s in stats.items()
        },
        "top_oov_chars": sorted(oov_chars.items(), key=lambda kv: -kv[1])[:30],
        "samples": samples,
    }

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    total = sum(s["utterances"] for s in stats.values())
    total_oov = sum(s["oov_utts"] for s in stats.values())
    summary = ", ".join(
        "{}:{}utts/{}spk".format(n, s["utterances"], len(s["speakers"]))
        for n, s in sorted(stats.items())
    )
    print("sets: { " + summary + " }")
    print(f"single-char dict keys: {len(single)}")
    print(f"utterances with OOV chars: {total_oov}/{total} "
          f"({100.0*total_oov/max(total,1):.2f}%)")
    print(f"report: {args.out}")


if __name__ == "__main__":
    main()
