import argparse
import json
import os
import random

import soundfile as sf

from training.alignment.textgrid import find_textgrids, phones_from_textgrid
from training.utils import resolve_path

SILENCE_LABELS = {"", "sil", "sp", "spn", "<eps>", "SIL", "silence"}


def _load_manifest(path):
    with open(path, "r", encoding="utf-8") as stream:
        return {row["id"]: row for row in (json.loads(line) for line in stream if line.strip())}


def _audio_duration(item):
    wav = resolve_path(item.get("wav", ""))
    if wav and os.path.exists(wav):
        info = sf.info(wav)
        return info.frames / float(info.samplerate or 1)
    return float(item.get("duration", 0.0))


def _interval_metrics(intervals, audio_duration):
    valid = sorted(
        [(max(0.0, float(s)), min(audio_duration, float(e)), str(label))
         for s, e, label in intervals if float(e) > float(s)],
        key=lambda row: row[0],
    )
    union = 0.0
    gaps = []
    overlaps = []
    cursor = 0.0
    for start, end, label in valid:
        if start > cursor + 1e-4:
            gaps.append((cursor, start))
        elif start < cursor - 1e-4:
            overlaps.append((start, min(cursor, end)))
        union += max(0.0, end - max(start, cursor))
        cursor = max(cursor, end)
    if cursor < audio_duration - 1e-4:
        gaps.append((cursor, audio_duration))
    gap_sec = sum(end - start for start, end in gaps)
    overlap_sec = sum(max(0.0, end - start) for start, end in overlaps)
    return valid, union, gap_sec, overlap_sec


def check_one(tg_path, item, max_phone_sec, min_coverage, zero_ratio_limit, max_gap_sec):
    phones = phones_from_textgrid(tg_path)
    audio_dur = _audio_duration(item)
    valid, union, gap_sec, overlap_sec = _interval_metrics(phones, audio_dur)
    non_empty = [(s, e, t) for s, e, t in valid if t not in SILENCE_LABELS]
    zero = sum(1 for s, e, _ in non_empty if (e - s) <= 1e-6)
    durations = [e - s for s, e, _ in non_empty if e > s]
    max_phone = max(durations) if durations else 0.0
    first_start = min((s for s, _, _ in valid), default=0.0)
    last_end = max((e for _, e, _ in valid), default=0.0)
    out_of_range = any(s < -0.01 or e > audio_dur + 0.01 for s, e, _ in phones)
    speech_coverage = sum(durations) / audio_dur if audio_dur > 0 else 0.0
    timeline_coverage = union / audio_dur if audio_dur > 0 else 0.0
    zero_ratio = zero / len(non_empty) if non_empty else 1.0

    issues = []
    if not non_empty:
        issues.append("missing_phones")
    if out_of_range:
        issues.append("out_of_range")
    if speech_coverage < min_coverage:
        issues.append("low_speech_coverage")
    if zero_ratio > zero_ratio_limit:
        issues.append("many_zero_duration")
    if max_phone > max_phone_sec:
        issues.append("abnormal_long_phone")
    if gap_sec > max_gap_sec:
        issues.append("timeline_gaps")
    if overlap_sec > 0.01:
        issues.append("timeline_overlaps")

    return {
        "id": item["id"], "speaker": item.get("speaker"), "wav": item.get("wav"),
        "audio_dur": round(audio_dur, 4), "phones": len(non_empty),
        "zero_duration": zero, "zero_ratio": round(zero_ratio, 4),
        "max_phone_sec": round(max_phone, 4),
        "speech_coverage": round(speech_coverage, 4),
        "timeline_union_coverage": round(timeline_coverage, 4),
        "timeline_gap_sec": round(gap_sec, 4),
        "timeline_overlap_sec": round(overlap_sec, 4),
        "first_start": round(first_start, 4), "last_end": round(last_end, 4),
        "issues": issues,
    }


def _inventory(tg_paths):
    labels = set()
    for path in tg_paths:
        for _, _, text in phones_from_textgrid(path):
            if text not in SILENCE_LABELS:
                labels.add(text)
    return labels


def _lexicon_inventory(path):
    if not path:
        return set()
    phones = set()
    with open(path, "r", encoding="utf-8") as stream:
        for line in stream:
            fields = line.strip().split()
            if len(fields) > 1:
                phones.update(fields[1:])
    return phones


def main():
    parser = argparse.ArgumentParser(description="Validate MFA phone alignment quality")
    parser.add_argument("--textgrid-dir", required=True)
    parser.add_argument("--manifest", default="data/processed/manifest_norm.jsonl")
    parser.add_argument("--lexicon", default="data/mfa/m4_p1/lexicon/corpus_pinyin_ipa.dict")
    parser.add_argument("--sample", type=int, default=200)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--max-phone-sec", type=float, default=2.0)
    parser.add_argument("--min-coverage", type=float, default=0.5)
    parser.add_argument("--zero-ratio", type=float, default=0.2)
    parser.add_argument("--max-gap-sec", type=float, default=0.05)
    parser.add_argument("--out", default="data/reports/alignment_report.json")
    parser.add_argument("--quarantine-out", default="data/reports/alignment_quarantine.txt")
    parser.add_argument("--listen-out", default="data/reports/alignment_listen.json")
    args = parser.parse_args()

    manifest = _load_manifest(args.manifest)
    tg_paths = find_textgrids(args.textgrid_dir)
    if not tg_paths:
        raise FileNotFoundError(f"no TextGrid files under {args.textgrid_dir}")
    rng = random.Random(args.seed)
    sampled = tg_paths if len(tg_paths) <= args.sample else rng.sample(tg_paths, args.sample)

    records, quarantine = [], []
    for path in sampled:
        uid = os.path.splitext(os.path.basename(path))[0]
        item = manifest.get(uid)
        if item is None:
            quarantine.append(uid)
            continue
        record = check_one(
            path, item, args.max_phone_sec, args.min_coverage,
            args.zero_ratio, args.max_gap_sec,
        )
        records.append(record)
        if record["issues"]:
            quarantine.append(uid)

    mfa_phones = _inventory(sampled)
    lexicon_phones = _lexicon_inventory(args.lexicon)
    summary = {
        "textgrid_count": len(tg_paths), "sampled": len(records),
        "quarantined": len(set(quarantine)), "issue_counts": {},
        "phone_inventory": {
            "mfa_phones": sorted(mfa_phones),
            "lexicon_phones": sorted(lexicon_phones),
            "mfa_only": sorted(mfa_phones - lexicon_phones),
            "lexicon_only": sorted(lexicon_phones - mfa_phones),
        },
        "records": records,
    }
    for record in records:
        for issue in record["issues"]:
            summary["issue_counts"][issue] = summary["issue_counts"].get(issue, 0) + 1

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as stream:
        json.dump(summary, stream, ensure_ascii=False, indent=2)
    with open(args.quarantine_out, "w", encoding="utf-8") as stream:
        stream.write("\n".join(sorted(set(quarantine))))
    with open(args.listen_out, "w", encoding="utf-8") as stream:
        json.dump(records, stream, ensure_ascii=False, indent=2)

    print(f"textgrids={len(tg_paths)} sampled={len(records)} quarantined={len(set(quarantine))}")
    print(f"issues={summary['issue_counts']}")
    print(f"phone inventory: MFA={len(mfa_phones)} lexicon={len(lexicon_phones)} "
          f"MFA-only={len(mfa_phones-lexicon_phones)} lexicon-only={len(lexicon_phones-mfa_phones)}")


if __name__ == "__main__":
    main()
