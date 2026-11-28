import argparse
import json
import os
import random
from collections import Counter, defaultdict

import numpy as np
import soundfile as sf

from training.text.normalize import normalize_text


def _load_jsonl(path):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _pct(values, p):
    return round(float(np.percentile(values, p)), 4) if values else 0.0


def main():
    parser = argparse.ArgumentParser(description="Stage-1 preprocess + split report")
    parser.add_argument("--source-manifest", default="data/manifest.jsonl")
    parser.add_argument("--manifest", default="data/processed/manifest_norm.jsonl")
    parser.add_argument("--split", default="data/splits/stage1_split.json")
    parser.add_argument("--sample-audio", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--out-dir", default="data/reports")
    args = parser.parse_args()

    source = {row["id"]: row for row in _load_jsonl(args.source_manifest)}
    processed = _load_jsonl(args.manifest)
    with open(args.split, "r", encoding="utf-8-sig") as f:
        split = json.load(f)

    rng = random.Random(args.seed)
    sample = processed if len(processed) <= args.sample_audio else rng.sample(processed, args.sample_audio)

    sr_hist = Counter()
    channel_hist = Counter()
    peaks, rms_db = [], []
    resample_ok = 0
    resample_checked = 0
    duration_ratio_errors = []

    for row in sample:
        out_wav = row["wav"]
        try:
            info = sf.info(out_wav)
        except Exception:
            continue
        sr_hist[info.samplerate] += 1
        channel_hist[info.channels] += 1
        data, sr = sf.read(out_wav, dtype="float32", always_2d=False)
        if data.ndim > 1:
            data = data.mean(axis=1)
        if data.size:
            peaks.append(float(np.max(np.abs(data))))
            r = float(np.sqrt(np.mean(data.astype(np.float64) ** 2)))
            rms_db.append(20.0 * np.log10(max(r, 1e-8)))

        src = source.get(row["id"])
        if src and os.path.exists(src["wav"]):
            src_info = sf.info(src["wav"])
            src_dur = src_info.frames / float(src_info.samplerate)
            out_dur = len(data) / float(sr)
            expected = out_dur + row.get("leading_trim_sec", 0.0) + row.get("trailing_trim_sec", 0.0)
            resample_checked += 1
            if abs(src_dur - expected) <= 0.05:
                resample_ok += 1
            else:
                duration_ratio_errors.append((row["id"], round(src_dur, 3), round(expected, 3)))

    set_stats = defaultdict(lambda: {"utterances": 0, "seconds": 0.0, "speakers": set()})
    id_count = Counter()
    for row in processed:
        name = split["utterance"].get(row["id"], "unassigned")
        id_count[row["id"]] += 1
        s = set_stats[name]
        s["utterances"] += 1
        s["seconds"] += float(row.get("duration", 0.0))
        s["speakers"].add(row.get("speaker", "unknown"))

    duplicated_utt = [uid for uid, n in id_count.items() if n > 1]
    missing_from_split = [row["id"] for row in processed if row["id"] not in split["utterance"]]

    by_split = {k: set(v) for k, v in split.get("speakers_by_split", {}).items()}
    train_spk = by_split.get("train", set())
    val_spk = by_split.get("val", set())
    test_spk = by_split.get("test", set())

    wav_paths = Counter(row["wav"] for row in processed)
    duplicate_wav_paths = [p for p, n in wav_paths.items() if n > 1]

    train_texts = {
        normalize_text(row.get("text", ""))
        for row in processed
        if split["utterance"].get(row["id"]) == "train"
    }
    unseen_ids = set(split.get("unseen_text_ids", []))
    text_by_id = {row["id"]: row.get("text", "") for row in processed}
    unseen_leak = [
        uid for uid in unseen_ids
        if normalize_text(text_by_id.get(uid, "")) in train_texts
    ]

    total_seconds = sum(float(r.get("duration", 0.0)) for r in processed)
    gains = [r.get("applied_gain_db", 0.0) for r in processed]

    report = {
        "counts": {
            "source_utterances": len(source),
            "processed_utterances": len(processed),
            "removed": len(source) - len(processed),
            "total_hours_processed": round(total_seconds / 3600.0, 4),
        },
        "audio": {
            "sample_rate_histogram": {str(k): v for k, v in sorted(sr_hist.items())},
            "channel_histogram": {str(k): v for k, v in sorted(channel_hist.items())},
            "resample_checked": resample_checked,
            "resample_ok": resample_ok,
            "resample_mismatch_examples": duration_ratio_errors[:10],
            "peak": {"p50": _pct(peaks, 50), "p95": _pct(peaks, 95),
                     "p99": _pct(peaks, 99), "max": round(max(peaks), 4) if peaks else 0.0},
            "rms_dbfs": {"p5": _pct(rms_db, 5), "p50": _pct(rms_db, 50), "p95": _pct(rms_db, 95)},
            "applied_gain_db": {"p5": _pct(gains, 5), "p50": _pct(gains, 50), "p95": _pct(gains, 95)},
        },
        "splits": {
            name: {
                "utterances": s["utterances"],
                "hours": round(s["seconds"] / 3600.0, 4),
                "speakers": len(s["speakers"]),
            }
            for name, s in set_stats.items()
        },
        "leakage": {
            "utterance_multiset": duplicated_utt,
            "processed_missing_from_split": len(missing_from_split),
            "train_val_speaker_overlap": sorted(train_spk & val_spk),
            "train_test_speaker_overlap": sorted(train_spk & test_spk),
            "val_test_speaker_overlap": sorted(val_spk & test_spk),
            "duplicate_output_wav_paths": len(duplicate_wav_paths),
            "unseen_text_count": len(unseen_ids),
            "unseen_text_leaked": len(unseen_leak),
            "unseen_text_leaked_examples": unseen_leak[:10],
        },
        "speaker_distribution": {
            "train": len(train_spk),
            "seenval_from_train": len(train_spk),
            "val": len(val_spk),
            "test": len(test_spk),
        },
    }

    os.makedirs(args.out_dir, exist_ok=True)
    json_path = os.path.join(args.out_dir, "preprocess_report.json")
    md_path = os.path.join(args.out_dir, "preprocess_report.md")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    c, a, lk = report["counts"], report["audio"], report["leakage"]
    lines = [
        "# Stage-1 Preprocess + Split Report",
        "",
        f"- source utterances: {c['source_utterances']}",
        f"- processed utterances: {c['processed_utterances']}",
        f"- removed (clipped/other): {c['removed']}",
        f"- total hours (24 kHz, after trim): {c['total_hours_processed']} h",
        "",
        "## Audio",
        f"- sample-rate histogram: {a['sample_rate_histogram']}",
        f"- channel histogram: {a['channel_histogram']}",
        f"- resample duration check: {a['resample_ok']}/{a['resample_checked']} ok",
        f"- peak: p50 {a['peak']['p50']} | p95 {a['peak']['p95']} | p99 {a['peak']['p99']} | max {a['peak']['max']}",
        f"- RMS dBFS: p5 {a['rms_dbfs']['p5']} | p50 {a['rms_dbfs']['p50']} | p95 {a['rms_dbfs']['p95']}",
        f"- applied gain dB: p5 {a['applied_gain_db']['p5']} | p50 {a['applied_gain_db']['p50']} | p95 {a['applied_gain_db']['p95']}",
        "",
        "## Splits",
    ]
    for name, s in report["splits"].items():
        lines.append(f"- {name}: {s['utterances']} utts, {s['hours']} h, {s['speakers']} speakers")
    lines += [
        "",
        "## Leakage checks",
        f"- duplicate utterances across sets: {len(lk['utterance_multiset'])}",
        f"- processed utterances missing from split: {lk['processed_missing_from_split']}",
        f"- train/val speaker overlap: {len(lk['train_val_speaker_overlap'])}",
        f"- train/test speaker overlap: {len(lk['train_test_speaker_overlap'])}",
        f"- val/test speaker overlap: {len(lk['val_test_speaker_overlap'])}",
        f"- duplicate output wav paths: {lk['duplicate_output_wav_paths']}",
        f"- unseen-text utterances: {lk['unseen_text_count']}",
        f"- unseen-text leaked into train: {lk['unseen_text_leaked']}",
        "",
    ]
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"processed {c['processed_utterances']} / {c['source_utterances']} "
          f"({c['removed']} removed), {c['total_hours_processed']} h")
    print(f"split leakage: {json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in lk.items()})}")
    print(f"report: {json_path}")
    print(f"summary: {md_path}")


if __name__ == "__main__":
    main()
