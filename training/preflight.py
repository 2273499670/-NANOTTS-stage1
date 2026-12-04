import argparse
import json
import os
from collections import Counter

from training.text.normalize import normalize_text
from training.utils import load_config


def _jsonl(path):
    with open(path, "r", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def audit(cfg_path):
    cfg = load_config(cfg_path)
    data = cfg["data"]
    manifest = _jsonl(data["manifest"])
    with open(data["split"], "r", encoding="utf-8-sig") as stream:
        split = json.load(stream)
    alignments = {row["id"]: row for row in _jsonl(data["alignment_manifest"])}
    manifest_by_id = {row["id"]: row for row in manifest}
    issues = []

    duplicate_ids = [uid for uid, count in Counter(row["id"] for row in manifest).items() if count > 1]
    if duplicate_ids:
        issues.append(f"duplicate manifest ids: {duplicate_ids[:10]}")
    if set(manifest_by_id) != set(split.get("utterance", {})):
        issues.append("manifest and split utterance IDs do not match")

    speaker_map = split.get("speaker", {})
    train_speakers = {speaker for speaker, name in speaker_map.items() if name == "train"}
    val_speakers = {speaker for speaker, name in speaker_map.items() if name == "val"}
    test_speakers = {speaker for speaker, name in speaker_map.items() if name == "test"}
    if train_speakers & val_speakers or train_speakers & test_speakers or val_speakers & test_speakers:
        issues.append("speaker leakage between train / val / test")

    text_by_set = {}
    for name in ("train", "seenval", "unseen_text"):
        text_by_set[name] = {
            normalize_text(manifest_by_id[uid].get("text", ""))
            for uid, split_name in split.get("utterance", {}).items()
            if split_name == name and uid in manifest_by_id
        }
    if text_by_set["train"] & text_by_set["seenval"]:
        issues.append("normalized text leakage: train vs seenval")
    if text_by_set["train"] & text_by_set["unseen_text"]:
        issues.append("normalized text leakage: train vs unseen_text")
    if text_by_set["seenval"] & text_by_set["unseen_text"]:
        issues.append("normalized text leakage: seenval vs unseen_text")

    pinyin_missing_ids = [row["id"] for row in manifest if not row.get("pinyin_tokens")]
    if data.get("require_corpus_pinyin", True) and pinyin_missing_ids:
        issues.append(
            f"{len(pinyin_missing_ids)} manifest rows lack actual corpus pinyin: "
            f"{pinyin_missing_ids[:10]}"
        )

    required_sets = (
        set(data.get("train_sets", ["train"]))
        | set(data.get("validation_sets", ["seenval"]))
        | {data.get("unseen_text_set", "unseen_text")}
    )
    required_ids = {
        uid for uid, name in split.get("utterance", {}).items() if name in required_sets
    }
    missing_alignments = sorted(required_ids - set(alignments))
    if data.get("require_alignment", True) and missing_alignments:
        issues.append(
            f"{len(missing_alignments)} train/seenval/unseen-text utterances lack MFA "
            f"duration records: {missing_alignments[:10]}"
        )

    bad_duration, wrong_source = [], []
    for uid in required_ids & set(alignments):
        row = alignments[uid]
        phones = row.get("phones", [])
        total = sum(int(phone.get("frames", 0)) for phone in phones)
        if not phones or total != int(row.get("mel_frames", -1)) or any(
            int(phone.get("frames", 0)) <= 0 for phone in phones
        ):
            bad_duration.append(uid)
        if row.get("source") != "MFA_TextGrid":
            wrong_source.append(uid)
    if bad_duration:
        issues.append(f"{len(bad_duration)} alignments have invalid phone durations: {bad_duration[:10]}")
    if wrong_source:
        issues.append(f"{len(wrong_source)} alignment records lack MFA_TextGrid provenance: {wrong_source[:10]}")

    return {
        "manifest_utterances": len(manifest),
        "manifest_speakers": len({row.get("speaker") for row in manifest}),
        "pinyin_missing_utterances": len(pinyin_missing_ids),
        "speaker_counts": {
            "train": len(train_speakers), "val": len(val_speakers), "test": len(test_speakers)
        },
        "utterance_counts": dict(Counter(split.get("utterance", {}).values())),
        "alignment_records": len(alignments),
        "required_alignment_missing": len(missing_alignments),
        "required_alignment_invalid": len(bad_duration),
        "required_alignment_wrong_source": len(wrong_source),
        "issues": issues,
    }


def main():
    parser = argparse.ArgumentParser(description="Read-only Stage-1 preflight; does not align or train")
    parser.add_argument("--config", default="training/configs/acoustic_v1.yaml")
    parser.add_argument("--out", default="data/reports/stage1_preflight.json")
    args = parser.parse_args()
    summary = audit(args.config)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as stream:
        json.dump(summary, stream, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if summary["issues"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
