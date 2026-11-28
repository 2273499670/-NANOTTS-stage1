import argparse
import json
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
                (total * sizes[i] / sum(sizes)) - counts[i]
                if counts[i] < sizes[i] else -1e9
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
        for speaker in val:
            assign[speaker] = "val"
        for speaker in test:
            assign[speaker] = "test"
        for speaker in rest[nt:]:
            assign[speaker] = "train"
    return assign


def split(
    manifest,
    seed=2026,
    n_train=178,
    n_val=20,
    n_test=20,
    seen_val_ratio=0.05,
    unseen_text_ratio=0.05,
):
    if not 0.0 <= seen_val_ratio < 1.0:
        raise ValueError("seen_val_ratio must be in [0, 1)")
    if not 0.0 <= unseen_text_ratio < 1.0:
        raise ValueError("unseen_text_ratio must be in [0, 1)")
    if seen_val_ratio + unseen_text_ratio >= 1.0:
        raise ValueError("seen_val_ratio + unseen_text_ratio must be < 1")

    by_speaker = defaultdict(list)
    hours = defaultdict(float)
    for item in manifest:
        speaker = item.get("speaker", "unknown")
        by_speaker[speaker].append(item)
        hours[speaker] += float(item.get("duration", 0.0)) or 1.0

    total_speakers = len(by_speaker)
    if total_speakers != n_train + n_val + n_test:
        raise ValueError(
            f"speaker split requires n_train+n_val+n_test={n_train+n_val+n_test}, "
            f"but manifest has {total_speakers} speakers"
        )

    speaker_split = stratified_assign(hours, n_val, n_test, seed)
    counts = {name: sum(1 for value in speaker_split.values() if value == name)
              for name in ("train", "val", "test")}
    if counts != {"train": n_train, "val": n_val, "test": n_test}:
        raise RuntimeError(f"speaker allocation mismatch: {counts}")

    # Keep all recordings of a normalized text in one train-speaker subset.
    # This prevents repeated sentences across train / seenval / unseen_text.
    train_rows_by_text = defaultdict(list)
    for speaker, items in by_speaker.items():
        if speaker_split[speaker] != "train":
            continue
        for item in items:
            normalized = normalize_text(item.get("text", ""))
            key = normalized if normalized else f"__EMPTY__:{item['id']}"
            train_rows_by_text[key].append(item["id"])

    text_groups = sorted(train_rows_by_text)
    rng = random.Random(seed)
    rng.shuffle(text_groups)
    unseen_count = int(round(len(text_groups) * unseen_text_ratio))
    seen_count = int(round(len(text_groups) * seen_val_ratio))
    unseen_groups = set(text_groups[:unseen_count])
    seen_groups = set(text_groups[unseen_count:unseen_count + seen_count])

    utterance_split = {}
    for speaker, items in by_speaker.items():
        speaker_label = speaker_split[speaker]
        if speaker_label in ("val", "test"):
            for item in items:
                utterance_split[item["id"]] = speaker_label
            continue
        for item in items:
            normalized = normalize_text(item.get("text", ""))
            key = normalized if normalized else f"__EMPTY__:{item['id']}"
            if key in unseen_groups:
                utterance_split[item["id"]] = "unseen_text"
            elif key in seen_groups:
                utterance_split[item["id"]] = "seenval"
            else:
                utterance_split[item["id"]] = "train"

    train_texts = {
        normalize_text(item.get("text", ""))
        for item in manifest
        if utterance_split.get(item["id"]) == "train"
    }
    seenval_texts = {
        normalize_text(item.get("text", ""))
        for item in manifest
        if utterance_split.get(item["id"]) == "seenval"
    }
    unseen_texts = {
        normalize_text(item.get("text", ""))
        for item in manifest
        if utterance_split.get(item["id"]) == "unseen_text"
    }
    if train_texts & seenval_texts or train_texts & unseen_texts or seenval_texts & unseen_texts:
        raise RuntimeError("normalized text leakage across train-speaker subsets")

    stats = defaultdict(lambda: {"utterances": 0, "seconds": 0.0, "speakers": set()})
    for item in manifest:
        name = utterance_split.get(item["id"], "unassigned")
        entry = stats[name]
        entry["utterances"] += 1
        entry["seconds"] += float(item.get("duration", 0.0))
        entry["speakers"].add(item.get("speaker", "unknown"))

    speakers_by_split = defaultdict(set)
    for speaker, label in speaker_split.items():
        speakers_by_split[label].add(speaker)

    unseen_text_ids = [
        uid for uid, name in utterance_split.items() if name == "unseen_text"
    ]
    return {
        "meta": {
            "seed": seed,
            "n_train": n_train,
            "n_val": n_val,
            "n_test": n_test,
            "seen_val_ratio": seen_val_ratio,
            "unseen_text_ratio": unseen_text_ratio,
            "manifest": None,
            "text_grouping": "global_normalized_text_within_train_speakers",
        },
        "speaker": speaker_split,
        "utterance": utterance_split,
        "unseen_text_ids": unseen_text_ids,
        "text_group_counts": {
            "train": len(set(train_texts)),
            "seenval": len(set(seenval_texts)),
            "unseen_text": len(set(unseen_texts)),
        },
        "stats": {
            name: {
                "utterances": entry["utterances"],
                "hours": round(entry["seconds"] / 3600.0, 4),
                "speakers": len(entry["speakers"]),
            }
            for name, entry in stats.items()
        },
        "speakers_by_split": {key: sorted(value) for key, value in speakers_by_split.items()},
        "text_overlap_with_train": {
            "seenval": len(train_texts & seenval_texts),
            "unseen_text": len(train_texts & unseen_texts),
        },
    }


def main():
    parser = argparse.ArgumentParser(description="Speaker- and normalized-text-disjoint Stage-1 split")
    parser.add_argument("--manifest", default="data/processed/manifest_norm.jsonl")
    parser.add_argument("--out", default="data/splits/stage1_split_v2.json")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--n-train", type=int, default=178)
    parser.add_argument("--n-val", type=int, default=20)
    parser.add_argument("--n-test", type=int, default=20)
    parser.add_argument("--seen-val-ratio", type=float, default=0.05)
    parser.add_argument("--unseen-text-ratio", type=float, default=0.05)
    args = parser.parse_args()

    manifest = load_manifest(args.manifest)
    result = split(
        manifest,
        seed=args.seed,
        n_train=args.n_train,
        n_val=args.n_val,
        n_test=args.n_test,
        seen_val_ratio=args.seen_val_ratio,
        unseen_text_ratio=args.unseen_text_ratio,
    )
    result["meta"]["manifest"] = os.path.abspath(args.manifest)

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    for name, values in result["stats"].items():
        print(f"  {name}: {values['utterances']} utts, {values['hours']} h, "
              f"{values['speakers']} speakers")
    print(f"speaker assignment: {result['meta']['n_train']} train / "
          f"{args.n_val} val / {args.n_test} test")
    print(f"text groups: {result['text_group_counts']}")
    print(f"text overlap with train: {result['text_overlap_with_train']}")
    print(f"unseen-text utterances: {len(result['unseen_text_ids'])}")
    print(f"split written: {args.out}")


if __name__ == "__main__":
    main()
