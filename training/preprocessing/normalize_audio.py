import argparse
import json
import math
import os

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from tqdm import tqdm

from training.utils import resolve_path

FRAME_SEC = 0.02


def _resample(x, sr, target):
    if sr == target:
        return x
    g = math.gcd(int(sr), int(target))
    return resample_poly(x, target // g, sr // g).astype(np.float32)


def _trim(x, sr, threshold_dbfs, max_trim_sec):
    frame = max(1, int(sr * FRAME_SEC))
    n = len(x) // frame
    if n == 0:
        return x, 0.0, 0.0
    frames = x[: n * frame].reshape(n, frame)
    rms = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1))
    db = 20.0 * np.log10(np.maximum(rms, 1e-8))
    active = np.where(db >= threshold_dbfs)[0]
    if active.size == 0:
        return x, 0.0, 0.0
    max_frames = int(max_trim_sec / FRAME_SEC)
    start_f = min(int(active[0]), max_frames)
    end_f = max(int(active[-1]) + 1, n - max_frames)
    end_f = max(end_f, start_f + 1)
    start = start_f * frame
    end = min(end_f * frame, len(x))
    return x[start:end], start / sr, (len(x) - end) / sr


def _gain_db(x, target_dbfs, max_gain_db, min_gain_db, peak_ceiling=0.99):
    rms = float(np.sqrt(np.mean(x.astype(np.float64) ** 2)))
    current = 20.0 * math.log10(max(rms, 1e-8))
    gain = target_dbfs - current
    gain = min(max(gain, min_gain_db), max_gain_db)
    peak = float(np.max(np.abs(x))) if x.size else 0.0
    if peak > 0:
        ceiling_gain = 20.0 * math.log10(peak_ceiling / peak)
        gain = min(gain, ceiling_gain)
    return gain


def process_one(item, sample_rate, args):
    path = resolve_path(item.get("wav", ""))
    if not path or not os.path.exists(path):
        return None, "missing_wav"

    data, sr = sf.read(path, dtype="float32", always_2d=False)
    if data.ndim > 1:
        data = data.mean(axis=1)
    if data.size == 0:
        return None, "empty"

    orig_peak = float(np.max(np.abs(data)))
    orig_rms = float(np.sqrt(np.mean(data.astype(np.float64) ** 2)))
    orig_rms_db = 20.0 * math.log10(max(orig_rms, 1e-8))
    clip_ratio = float(np.mean(np.abs(data) >= 0.999))

    if args.remove_clipped and clip_ratio > args.clip_ratio_threshold:
        return None, "clipped"

    lead = trail = 0.0
    if args.trim:
        data, lead, trail = _trim(data, sr, args.trim_dbfs, args.trim_max_sec)

    y = _resample(data, sr, sample_rate)

    gain = _gain_db(y, args.target_dbfs, args.max_gain_db, args.min_gain_db)
    y = np.clip(y * (10.0 ** (gain / 20.0)), -1.0, 1.0).astype(np.float32)

    out_wav = os.path.join(args.out_wav_dir, item["id"] + ".wav")
    sf.write(out_wav, y, sample_rate, subtype="PCM_16")

    meta = dict(item)
    meta.update(
        {
            "wav": os.path.abspath(out_wav),
            "duration": round(len(y) / sample_rate, 4),
            "orig_sr": int(sr),
            "orig_peak": round(orig_peak, 5),
            "orig_rms_dbfs": round(orig_rms_db, 2),
            "applied_gain_db": round(gain, 3),
            "leading_trim_sec": round(lead, 4),
            "trailing_trim_sec": round(trail, 4),
        }
    )
    return meta, None


def main():
    parser = argparse.ArgumentParser(description="Resample + capped loudness-normalize audio")
    parser.add_argument("--manifest", default="data/manifest.jsonl")
    parser.add_argument("--out-manifest", default="data/processed/manifest_norm.jsonl")
    parser.add_argument("--out-wav-dir", default="data/processed/wavs")
    parser.add_argument("--sample-rate", type=int, default=24000)
    parser.add_argument("--target-dbfs", type=float, default=-27.0)
    parser.add_argument("--max-gain-db", type=float, default=12.0)
    parser.add_argument("--min-gain-db", type=float, default=-6.0)
    parser.add_argument("--remove-clipped", action="store_true")
    parser.add_argument("--clip-ratio-threshold", type=float, default=0.001)
    parser.add_argument("--trim", action="store_true", help="trim only leading/trailing silence")
    parser.add_argument("--trim-dbfs", type=float, default=-50.0)
    parser.add_argument("--trim-max-sec", type=float, default=0.5)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    with open(args.manifest, "r", encoding="utf-8") as f:
        items = [json.loads(line) for line in f if line.strip()]
    if args.limit:
        items = items[: args.limit]

    os.makedirs(args.out_wav_dir, exist_ok=True)
    os.makedirs(os.path.dirname(args.out_manifest) or ".", exist_ok=True)

    kept, skipped = [], {"missing_wav": 0, "empty": 0, "clipped": 0}
    for item in tqdm(items, desc="normalize", unit="utt"):
        meta, reason = process_one(item, args.sample_rate, args)
        if meta is None:
            skipped[reason] = skipped.get(reason, 0) + 1
        else:
            kept.append(meta)

    with open(args.out_manifest, "w", encoding="utf-8") as f:
        for row in kept:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    total_hours = sum(r["duration"] for r in kept) / 3600.0
    gains = [r["applied_gain_db"] for r in kept]
    print(f"kept {len(kept)} / {len(items)} utterances -> {args.out_manifest}")
    print(f"skipped: {skipped}")
    print(f"total hours: {total_hours:.3f}")
    if gains:
        g = np.array(gains)
        print(
            f"gain dB: p5 {np.percentile(g,5):.2f} | p50 {np.percentile(g,50):.2f} | "
            f"p95 {np.percentile(g,95):.2f}"
        )


if __name__ == "__main__":
    main()
