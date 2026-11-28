import argparse
import json
import os

import soundfile as sf

from training.alignment.textgrid import find_textgrids, phones_from_textgrid
from training.utils import resolve_path


def _load_manifest(path):
    with open(path, "r", encoding="utf-8") as f:
        return {row["id"]: row for row in (json.loads(l) for l in f if l.strip())}


def _audio_duration(item):
    wav = resolve_path(item.get("wav", ""))
    if wav and os.path.exists(wav):
        info = sf.info(wav)
        return info.frames / float(info.samplerate or 1)
    return float(item.get("duration", 0.0))


def _allocate_frames(intervals, fps, mel_frames):
    if not intervals:
        return [], 0
    boundaries = [round(end * fps) for _, end, _ in intervals]
    prev = round(intervals[0][0] * fps)
    out = []
    total = 0
    for (start, end, label), boundary in zip(intervals, boundaries):
        frames = boundary - prev
        if frames < 0:
            frames = 0
        out.append({"label": label, "start": round(start, 4), "end": round(end, 4), "frames": frames})
        total += frames
        prev = boundary
    delta = mel_frames - total
    if delta != 0 and out:
        for entry in reversed(out):
            if entry["frames"] + delta >= 0:
                entry["frames"] += delta
                total += delta
                break
    return out, total


def main():
    parser = argparse.ArgumentParser(description="Convert MFA TextGrids to frame durations")
    parser.add_argument("--textgrid-dir", required=True)
    parser.add_argument("--manifest", default="data/processed/manifest_norm.jsonl")
    parser.add_argument("--out", default="data/alignment.jsonl")
    parser.add_argument("--fps", type=float, default=93.75)
    parser.add_argument("--phone-map", default=None, help="json mapping mfa phone -> nano phone")
    parser.add_argument("--quarantine-out", default="data/reports/duration_quarantine.txt")
    parser.add_argument("--max-dev", type=float, default=0.1, help="max allowed relative frame deviation")
    args = parser.parse_args()

    manifest = _load_manifest(args.manifest)
    phone_map = {}
    if args.phone_map:
        with open(args.phone_map, "r", encoding="utf-8-sig") as f:
            phone_map = json.load(f)

    paths = find_textgrids(args.textgrid_dir)
    if not paths:
        raise FileNotFoundError(f"no TextGrid files under {args.textgrid_dir}")

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    quarantine = []
    records = []
    total_dev = 0
    for path in paths:
        uid = os.path.splitext(os.path.basename(path))[0]
        item = manifest.get(uid)
        if item is None:
            continue
        intervals = sorted(phones_from_textgrid(path), key=lambda x: x[0])
        audio_dur = _audio_duration(item)
        mel_frames = round(audio_dur * args.fps)
        before = sum(max(0, round(e * args.fps) - round(s * args.fps)) for s, e, _ in intervals)
        phones, total = _allocate_frames(intervals, args.fps, mel_frames)
        if mel_frames > 0 and abs(before - mel_frames) / mel_frames > args.max_dev:
            quarantine.append(uid)
        for entry in phones:
            entry["mapped"] = phone_map.get(entry["label"], entry["label"])
        records.append(
            {
                "id": uid,
                "speaker": item.get("speaker"),
                "fps": args.fps,
                "mel_frames": mel_frames,
                "total_frames": total,
                "phones": phones,
            }
        )
        total_dev += abs(total - mel_frames)

    with open(args.out, "w", encoding="utf-8") as f:
        for row in records:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    os.makedirs(os.path.dirname(args.quarantine_out) or ".", exist_ok=True)
    with open(args.quarantine_out, "w", encoding="utf-8") as f:
        f.write("\n".join(quarantine))

    mean_phones = sum(len(r["phones"]) for r in records) / len(records) if records else 0
    print(f"converted {len(records)} utterances -> {args.out}")
    print(f"mean phones/utt: {mean_phones:.1f}, frame mismatch reallocated: {total_dev}")
    print(f"large-deviation quarantine: {len(quarantine)} -> {args.quarantine_out}")


if __name__ == "__main__":
    main()
