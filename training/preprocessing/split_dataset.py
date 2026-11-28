import argparse
import json
import math
import os
import random
from collections import defaultdict

from training.text.normalize import normalize_text


def load_manifest(path):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _allocate(sizes, total):
    n = len(sizes)
    total = min(total, sum(sizes))
    counts = [0] * n
    if sum(sizes) == 0:
        return counts
    for i, size in enumerate(sizes):
        counts[i] = min(size, int(total * size / sum(sizes)))
    remaining = total - sum(counts)
    while remaining > 0:
        order = sorted(
            range(n),
            key=lambda i: (
                (total * sizes[i] / sum(sizes)) - counts[i] if counts[i] < sizes[i] else -1e9
            ),
            reverse=True,
        )
        progressed = False
        for i in order:
            if remaining <= 0:
                break
            if counts[i] < sizes[i]:
                counts[i] += 1
                remaining -= 1
                progressed = True
        if not progressed:
            break
    return counts


def stratified_assign(speaker_hours, n_val, n_test, seed):
    speakers = [s for s, _ in sorted(speaker_hours.items(), key=lambda kv: kv[1], reverse=True)]
    n = len(speakers)
    strata = [[] for _ in range(3)]
    for i, speaker in enumerate(speakers):
        strata[min(2, i * 3 // max(n, 1))].append(speaker)

    rng = random.Random(seed)
    val_counts = _allocate([len(s) for s in strata], n_val)
    test_counts = _allocate([len(s) for s in strata], n_test)

    assign = {}
    for stratum, nv, nt in zip(strata, val_counts, test_counts):
        pool = stratum[:]
        rng.shuffle(pool)
        val = pool[:nv]
        rest = pool[nv:]
        test = rest[:nt]
        for s in val:
            assign[s] = "val"
        for s in test:
            assign[s] = "test"
        for s in rest[nt:]:
            assign[s] = "train"
    return assign


def split(manifest, seed=2026, n_val=20, n_test=20, seen_val_ratio=0.05):
    by_speaker = defaultdict(list)
    hours = defaultdict(float)
    for item in manifest:
        speaker = item.get("speaker", "unknown")
        by_speaker[speaker].append(item)
        hours[speaker] += float(item.get("duration", 0.0)) or 1.0

    speaker_split = stratified_assign(hours, n_val, n_test, seed)
    rng = random.Random(seed)

    utterance_split = {}
    for speaker, items in by_speaker.items():
        label = speaker_split.get(speaker, "train")
        if label != "train":
            for item in items:
                utterance_split[item["id"]] = label
            continue
        ids = [it["id"] for it in items]
        rng.shuffle(ids)
        n_seen = int(round(len(ids) * seen_val_ratio))
        n_seen = min(max(n_seen, 1), max(len(ids) - 1, 0)) if len(ids) > 1 else 0
        seen_ids = set(ids[:n_seen])
        for item in items:
            utterance_split[item["id"]] = "seenval" if item["id"] in seen_ids else "train"

    train_texts = {
        normalize_text(item.get("text", ""))
        for item in manifest
        if utterance_split.get(item["id"]) == "train"
    }

    unseen_text_ids = []
    text_overlap = defaultdict(int)
    eval_text_pool = defaultdict(int)
    for item in manifest:
        name = utterance_split.get(item["id"])
        if name in ("seenval", "val", "test"):
            norm = normalize_text(item.get("text", ""))
            eval_text_pool[name] += 1
            if norm in train_texts:
                text_overlap[name] += 1
            else:
                unseen_text_ids.append(item["id"])

    stats = defaultdict(lambda: {"utterances": 0, "seconds": 0.0, "speakers": set()})
    for item in manifest:
        name = utterance_split.get(item["id"], "unassigned")
        s = stats[name]
        s["utterances"] += 1
        s["seconds"] += float(item.get("duration", 0.0))
        s["speakers"].add(item.get("speaker", "unknown"))

    speakers_by_split = defaultdict(set)
    for speaker, label in speaker_split.items():
        speakers_by_split[label].add(speaker)

    return {
        "meta": {
            "seed": seed,
            "n_val": n_val,
            "n_test": n_test,
            "seen_val_ratio": seen_val_ratio,
            "manifest": None,
        },
        "speaker": speaker_split,
        "utterance": utterance_split,
        "unseen_text_ids": unseen_text_ids,
        "stats": {
            name: {
                "utterances": s["utterances"],
                "hours": round(s["seconds"] / 3600.0, 4),
                "speakers": len(s["speakers"]),
            }
            for name, s in stats.items()
        },
        "speakers_by_split": {k: sorted(v) for k, v in speakers_by_split.items()},
        "text_overlap_with_train": dict(text_overlap),
        "eval_text_pool": dict(eval_text_pool),
    }


def main():
    parser = argparse.ArgumentParser(description="Speaker-disjoint Stage-1 split")
    parser.add_argument("--manifest", default="data/processed/manifest_norm.jsonl")
    parser.add_argument("--out", default="data/splits/stage1_split.json")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--n-val", type=int, default=20)
    parser.add_argument("--n-test", type=int, default=20)
    parser.add_argument("--n-train", type=int, default=178)
    parser.add_argument("--seen-val-ratio", type=float, default=0.05)
    args = parser.parse_args()

    manifest = load_manifest(args.manifest)
    result = split(
        manifest,
        seed=args.seed,
        n_val=args.n_val,
        n_test=args.n_test,
        seen_val_ratio=args.seen_val_ratio,
    )
    result["meta"]["manifest"] = os.path.abspath(args.manifest)

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    total_speakers = len(result["speaker"])
    train_speakers = sum(1 for v in result["speaker"].values() if v == "train")
    print(f"speakers: {total_speakers} (train {train_speakers}, val {args.n_val}, test {args.n_test})")
    if train_speakers != args.n_train:
        print(f"note: train speakers = {train_speakers} (requested {args.n_train})")
    for name, s in result["stats"].items():
        print(f"  {name}: {s['utterances']} utts, {s['hours']} h, {s['speakers']} speakers")
    print(f"unseen-text utterances: {len(result['unseen_text_ids'])}")
    print(f"text overlap with train: {result['text_overlap_with_train']}")
    print(f"split written: {args.out}")


if __name__ == "__main__":
    main()
