import argparse
import json
import os
import random

import soundfile as sf

from training.alignment.textgrid import find_textgrids, phones_from_textgrid
from training.text.g2p import chinese_to_phonemes
from training.utils import resolve_path

SILENCE_LABELS = {"", "sil", "sp", "spn", "<eps>", "SIL"}


def _load_manifest(path):
    with open(path, "r", encoding="utf-8") as f:
        return {row["id"]: row for row in (json.loads(l) for l in f if l.strip())}


def _audio_duration(item):
    wav = resolve_path(item.get("wav", ""))
    if wav and os.path.exists(wav):
        info = sf.info(wav)
        return info.frames / float(info.samplerate or 1)
    return float(item.get("duration", 0.0))


def check_one(tg_path, item, max_phone_sec, min_coverage, zero_ratio_limit):
    phones = phones_from_textgrid(tg_path)
    audio_dur = _audio_duration(item)
    non_empty = [(s, e, t) for s, e, t in phones if t not in SILENCE_LABELS]
    zero = sum(1 for s, e, t in non_empty if (e - s) <= 1e-6)
    durations = [e - s for s, e, t in non_empty if (e - s) > 0]
    timeline = sum(max(0.0, e - s) for s, e, t in phones)
    phone_sum = sum(durations)

    max_phone = max(durations) if durations else 0.0
    first_start = min((s for s, e, t in phones), default=0.0)
    last_end = max((e for s, e, t in phones), default=0.0)
    out_of_range = last_end > audio_dur + 0.05 or first_start < -0.01
    coverage = phone_sum / audio_dur if audio_dur > 0 else 0.0
    timeline_coverage = timeline / audio_dur if audio_dur > 0 else 0.0
    zero_ratio = zero / len(non_empty) if non_empty else 1.0

    issues = []
    if not non_empty:
        issues.append("missing_phones")
    if out_of_range:
        issues.append("out_of_range")
    if coverage < min_coverage:
        issues.append("low_coverage")
    if zero_ratio > zero_ratio_limit:
        issues.append("many_zero_duration")
    if max_phone > max_phone_sec:
        issues.append("abnormal_long_phone")

    return {
        "id": item["id"],
        "speaker": item.get("speaker"),
        "wav": item.get("wav"),
        "audio_dur": round(audio_dur, 4),
        "phones": len(non_empty),
        "zero_duration": zero,
        "zero_ratio": round(zero_ratio, 4),
        "max_phone_sec": round(max_phone, 4),
        "coverage": round(coverage, 4),
        "timeline_coverage": round(timeline_coverage, 4),
        "first_start": round(first_start, 4),
        "last_end": round(last_end, 4),
        "issues": issues,
    }


def _inventory(tg_paths):
    labels = set()
    for path in tg_paths:
        for _, _, text in phones_from_textgrid(path):
            if text not in SILENCE_LABELS:
                labels.add(text)
    return labels


def main():
    parser = argparse.ArgumentParser(description="Validate MFA alignment quality")
    parser.add_argument("--textgrid-dir", required=True)
    parser.add_argument("--manifest", default="data/processed/manifest_norm.jsonl")
    parser.add_argument("--sample", type=int, default=200)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--max-phone-sec", type=float, default=2.0)
    parser.add_argument("--min-coverage", type=float, default=0.5)
    parser.add_argument("--zero-ratio", type=float, default=0.2)
    parser.add_argument("--vocab-sample", type=int, default=3000)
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

    records = []
    quarantine = []
    for path in sampled:
        uid = os.path.splitext(os.path.basename(path))[0]
        item = manifest.get(uid)
        if item is None:
            continue
        rec = check_one(path, item, args.max_phone_sec, args.min_coverage, args.zero_ratio)
        records.append(rec)
        if rec["issues"]:
            quarantine.append(uid)

    mfa_phones = _inventory(tg_paths[: max(args.vocab_sample, 1)])
    texts = list(manifest.values())
    rng.shuffle(texts)
    nano_phones = set()
    for item in texts[: args.vocab_sample]:
        nano_phones.update(chinese_to_phonemes(item.get("text", "")))

    summary = {
        "textgrid_count": len(tg_paths),
        "sampled": len(records),
        "quarantined": len(quarantine),
        "issue_counts": {},
        "phone_inventory": {
            "mfa_phones": sorted(mfa_phones),
            "nano_phones": sorted(nano_phones),
            "mfa_only": sorted(mfa_phones - nano_phones),
            "nano_only": sorted(nano_phones - mfa_phones),
            "overlap": sorted(mfa_phones & nano_phones),
        },
        "records": records,
    }
    for rec in records:
        for issue in rec["issues"]:
            summary["issue_counts"][issue] = summary["issue_counts"].get(issue, 0) + 1

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    with open(args.quarantine_out, "w", encoding="utf-8") as f:
        f.write("\n".join(quarantine))
    with open(args.listen_out, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    print(f"textgrids: {len(tg_paths)}, sampled: {len(records)}, quarantined: {len(quarantine)}")
    print(f"issue counts: {summary['issue_counts']}")
    inv = summary["phone_inventory"]
    print(f"MFA phones: {len(inv['mfa_phones'])}, Nano phones: {len(inv['nano_phones'])}, "
          f"overlap: {len(inv['overlap'])}, mfa_only: {len(inv['mfa_only'])}, "
          f"nano_only: {len(inv['nano_only'])}")
    print(f"report: {args.out}")
    print(f"quarantine: {args.quarantine_out}")
    print(f"listen list ({len(records)}): {args.listen_out}")


if __name__ == "__main__":
    main()
