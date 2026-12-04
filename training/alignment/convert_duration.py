import argparse
import json
import os

import soundfile as sf

from training.alignment.textgrid import find_textgrids, phones_from_textgrid
from training.utils import resolve_path

SILENCE = {"", "sil", "sp", "spn", "<eps>", "SIL", "silence"}


def _load_manifest(path):
    with open(path, "r", encoding="utf-8") as stream:
        return {row["id"]: row for row in (json.loads(line) for line in stream if line.strip())}


def _audio_info(item):
    wav = resolve_path(item.get("wav", ""))
    if not wav or not os.path.exists(wav):
        raise FileNotFoundError(f"audio missing for {item.get('id')}: {wav}")
    info = sf.info(wav)
    return info.frames / float(info.samplerate), info.frames, info.samplerate


def _mel_frames(sample_count, hop_length):
    # Matches torchaudio MelSpectrogram(center=True), used by training.preprocessing.audio.
    return sample_count // hop_length + 1


def _timeline(intervals, audio_duration, tolerance=0.08):
    cleaned = []
    for start, end, label in sorted(intervals, key=lambda row: (row[0], row[1])):
        start, end, label = float(start), float(end), str(label).strip()
        if end <= start:
            continue
        if start < -0.01 or end > audio_duration + tolerance:
            raise ValueError(f"out-of-range interval {start:.4f}-{end:.4f}/{audio_duration:.4f}")
        start = max(0.0, min(start, audio_duration))
        end = max(0.0, min(end, audio_duration))
        if cleaned and start < cleaned[-1][1] - 0.015:
            raise ValueError(f"overlapping MFA intervals: {cleaned[-1]} vs {(start,end,label)}")
        if cleaned and start > cleaned[-1][1] + 0.005:
            cleaned.append((cleaned[-1][1], start, "<sil>"))
        if label.lower() in SILENCE:
            label = "<sil>"
        cleaned.append((start, end, label))
    if not cleaned:
        raise ValueError("no valid phone intervals")
    if cleaned[0][0] > 0.005:
        cleaned.insert(0, (0.0, cleaned[0][0], "<sil>"))
    if cleaned[-1][1] < audio_duration - 0.005:
        cleaned.append((cleaned[-1][1], audio_duration, "<sil>"))
    return cleaned


def _allocate_frames(intervals, fps, mel_frames):
    entries = []
    final_end = intervals[-1][1]
    for start, end, label in intervals:
        start_frame = max(0, min(mel_frames, round(start * fps)))
        end_frame = max(start_frame, min(mel_frames, round(end * fps)))
        # The final centered-STFT frame can lie after the final rounded time
        # boundary. Assign it to the final interval so the sum matches Mel exactly.
        if end >= final_end - 1e-8:
            end_frame = mel_frames
        frames = end_frame - start_frame
        entries.append({
            "label": label,
            "start": round(start, 5),
            "end": round(end, 5),
            "frames": frames,
        })
    if sum(row["frames"] for row in entries) != mel_frames:
        raise ValueError(
            f"frame sum mismatch: {sum(row['frames'] for row in entries)} != {mel_frames}"
        )
    if any(row["frames"] <= 0 for row in entries):
        raise ValueError("one or more phones received zero mel frames")
    return entries


def main():
    parser = argparse.ArgumentParser(description="Convert MFA phone TextGrids to strict mel-frame durations")
    parser.add_argument("--textgrid-dir", required=True)
    parser.add_argument("--manifest", default="data/processed/manifest_norm.jsonl")
    parser.add_argument("--out", default="data/alignment.jsonl")
    parser.add_argument("--sample-rate", type=int, default=24000)
    parser.add_argument("--hop-length", type=int, default=256)
    parser.add_argument("--phone-map", default=None, help="optional JSON mapping MFA phone -> model phone")
    parser.add_argument("--quarantine-out", default="data/reports/duration_quarantine.jsonl")
    args = parser.parse_args()

    manifest = _load_manifest(args.manifest)
    phone_map = {}
    if args.phone_map:
        with open(args.phone_map, "r", encoding="utf-8-sig") as stream:
            phone_map = json.load(stream)
    paths = find_textgrids(args.textgrid_dir)
    if not paths:
        raise FileNotFoundError(f"no TextGrid files under {args.textgrid_dir}")

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    quarantine, records = [], []
    for path in paths:
        uid = os.path.splitext(os.path.basename(path))[0]
        item = manifest.get(uid)
        if item is None:
            quarantine.append({"id": uid, "reason": "not_in_manifest"})
            continue
        try:
            duration, sample_count, source_sr = _audio_info(item)
            if source_sr != args.sample_rate:
                raise ValueError(f"expected {args.sample_rate} Hz audio, got {source_sr}")
            mel_frames = _mel_frames(sample_count, args.hop_length)
            timeline = _timeline(phones_from_textgrid(path), duration)
            phones = _allocate_frames(timeline, args.sample_rate / args.hop_length, mel_frames)
            for phone in phones:
                phone["mapped"] = phone_map.get(phone["label"], phone["label"])
                if not phone["mapped"]:
                    raise ValueError(f"empty mapped phone for {phone['label']!r}")
            records.append({
                "id": uid,
                "speaker": item.get("speaker"),
                "sample_rate": args.sample_rate,
                "hop_length": args.hop_length,
                "fps": args.sample_rate / args.hop_length,
                "audio_duration": round(duration, 6),
                "mel_frames": mel_frames,
                "total_frames": sum(phone["frames"] for phone in phones),
                "phones": phones,
                "source": "MFA_TextGrid",
            })
        except Exception as exc:
            quarantine.append({"id": uid, "reason": str(exc)})

    with open(args.out, "w", encoding="utf-8") as stream:
        for row in records:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    with open(args.quarantine_out, "w", encoding="utf-8") as stream:
        for row in quarantine:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"converted {len(records)} / {len(paths)} TextGrids")
    print(f"quarantined {len(quarantine)}; no duration interpolation or uniform fallback")
    print(f"alignment: {args.out}")
    print(f"quarantine: {args.quarantine_out}")


if __name__ == "__main__":
    main()
