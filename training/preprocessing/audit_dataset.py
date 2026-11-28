import argparse
import json
import math
import os
import random
from collections import Counter, defaultdict

import numpy as np
import soundfile as sf
from tqdm import tqdm

from training.text.g2p import chinese_to_phonemes
from training.text.normalize import normalize_text
from training.utils import resolve_path


def load_manifest(path):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _pct(values, p):
    return float(np.percentile(values, p)) if values else 0.0


def _dbfs(rms):
    return 20.0 * math.log10(max(rms, 1e-8))


def audio_stats(path, silence_frame_ms=20, silence_dbfs=-50.0):
    data, sr = sf.read(path, dtype="float32", always_2d=False)
    if data.ndim > 1:
        data = data.mean(axis=1)
    if data.size == 0:
        return {"peak": 0.0, "rms_dbfs": -120.0, "silent_ratio": 1.0, "clip_ratio": 0.0}

    peak = float(np.max(np.abs(data)))
    rms = float(np.sqrt(np.mean(data.astype(np.float64) ** 2)))
    clip_ratio = float(np.mean(np.abs(data) >= 0.999))

    frame_len = max(1, int(sr * silence_frame_ms / 1000.0))
    n_frames = data.size // frame_len
    if n_frames > 0:
        frames = data[: n_frames * frame_len].reshape(n_frames, frame_len)
        frame_rms = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1))
        silent_ratio = float(np.mean(20.0 * np.log10(np.maximum(frame_rms, 1e-8)) < silence_dbfs))
    else:
        silent_ratio = 1.0

    return {
        "peak": peak,
        "rms_dbfs": _dbfs(rms),
        "silent_ratio": silent_ratio,
        "clip_ratio": clip_ratio,
    }


def _load_spk_info(path):
    info = {}
    if not path or not os.path.exists(path):
        return info
    with open(path, "r", encoding="utf-8-sig", errors="ignore") as f:
        for line in f:
            parts = [p.strip() for p in line.replace(",", "\t").replace("|", "\t").split("\t")]
            parts = [p for p in parts if p]
            if len(parts) >= 2 and parts[0].startswith("SSB"):
                info[parts[0]] = parts[1:]
    return info


def _load_split(path):
    if not path:
        return None
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def _row_split(row, split):
    if not split:
        return "unassigned"
    speakers = split.get("speaker", {})
    utterances = split.get("utterance", {})
    if row.get("speaker") in speakers:
        return speakers[row["speaker"]]
    if row.get("id") in utterances:
        return utterances[row["id"]]
    return "unassigned"


def _propose_split(speaker_hours, val_speaker_count, seed=1234):
    speakers = sorted(speaker_hours)
    rng = random.Random(seed)
    if val_speaker_count >= len(speakers):
        val = set(speakers)
    else:
        val = set(rng.sample(speakers, val_speaker_count))
    return {
        "speaker": {s: ("val" if s in val else "train") for s in speakers},
        "utterance": {},
    }


def audit(
    manifest_path,
    expected_sample_rate=0,
    min_sec=0.5,
    max_sec=30.0,
    min_utt_per_speaker=20,
    audio_scan=True,
    audio_stats_enabled=False,
    clip_ratio_threshold=0.001,
    silence_dbfs=-50.0,
    max_files=None,
    spk_info_path=None,
    split_path=None,
    expect_speaker_disjoint=False,
    propose_split=False,
    val_speaker_count=20,
    seed=1234,
):
    rows = load_manifest(manifest_path)
    if max_files:
        rows = rows[:max_files]
    spk_info = _load_spk_info(spk_info_path)

    durations = []
    char_counts = []
    phoneme_counts = []
    sr_hist = Counter()
    channel_hist = Counter()
    peaks = []
    rms_dbfs = []
    silent_ratios = []
    dur_by_id = {}

    per_speaker = defaultdict(lambda: {"count": 0, "seconds": 0.0})

    flags = {
        "missing_wav": [],
        "unreadable_wav": [],
        "wrong_sample_rate": [],
        "multi_channel": [],
        "too_short": [],
        "too_long": [],
        "empty_text": [],
        "no_phonemes": [],
        "silent_audio": [],
        "clipped_audio": [],
    }

    seen_ids = Counter()
    seen_text = Counter()

    for row in tqdm(rows, desc="audit", unit="utt"):
        uid = row.get("id", "")
        speaker = row.get("speaker", "unknown")
        text = row.get("text", "")
        wav = resolve_path(row.get("wav", ""))

        seen_ids[uid] += 1
        seen_text[text] += 1

        norm = normalize_text(text)
        chars = len(norm.replace(" ", ""))
        char_counts.append(chars)
        phonemes = chinese_to_phonemes(text)
        phoneme_counts.append(len(phonemes))

        if chars == 0:
            flags["empty_text"].append(uid)
        if len(phonemes) == 0:
            flags["no_phonemes"].append(uid)

        per_speaker[speaker]["count"] += 1

        if not wav or not os.path.exists(wav):
            flags["missing_wav"].append(uid)
            continue

        if not audio_scan:
            continue

        try:
            info = sf.info(wav)
        except Exception:
            flags["unreadable_wav"].append(uid)
            continue

        sr_hist[info.samplerate] += 1
        channel_hist[info.channels] += 1
        if expected_sample_rate and info.samplerate != expected_sample_rate:
            flags["wrong_sample_rate"].append(uid)
        if info.channels > 1:
            flags["multi_channel"].append(uid)

        duration = info.frames / float(info.samplerate or 1)
        durations.append(duration)
        dur_by_id[uid] = duration
        per_speaker[speaker]["seconds"] += duration

        if duration < min_sec:
            flags["too_short"].append(uid)
        if duration > max_sec:
            flags["too_long"].append(uid)

        if audio_stats_enabled:
            try:
                stats = audio_stats(wav, silence_dbfs=silence_dbfs)
            except Exception:
                continue
            peaks.append(stats["peak"])
            rms_dbfs.append(stats["rms_dbfs"])
            silent_ratios.append(stats["silent_ratio"])
            if stats["peak"] <= 1e-4 or stats["silent_ratio"] >= 0.9:
                flags["silent_audio"].append(uid)
            if stats["clip_ratio"] > clip_ratio_threshold:
                flags["clipped_audio"].append(uid)

    speaker_stats = []
    for speaker, stats in per_speaker.items():
        speaker_stats.append(
            {
                "speaker": speaker,
                "utterances": stats["count"],
                "hours": round(stats["seconds"] / 3600.0, 4),
                "attributes": spk_info.get(speaker, []),
            }
        )
    speaker_stats.sort(key=lambda s: s["utterances"], reverse=True)

    low_speakers = [
        s["speaker"] for s in speaker_stats if s["utterances"] < min_utt_per_speaker
    ]
    duplicate_ids = [uid for uid, n in seen_ids.items() if n > 1]
    duplicate_texts = [
        {"text": t, "count": n} for t, n in seen_text.items() if n > 1 and t
    ]
    duplicate_texts.sort(key=lambda x: x["count"], reverse=True)

    total_seconds = float(sum(durations))
    anomalous = set().union(
        flags["missing_wav"], flags["unreadable_wav"],
        flags["too_short"], flags["too_long"], flags["silent_audio"],
    )
    effective_seconds = float(
        sum(d for uid, d in dur_by_id.items() if uid not in anomalous)
    )

    speaker_hours = [s["hours"] for s in speaker_stats]
    max_h = max(speaker_hours) if speaker_hours else 0.0
    min_h = min(speaker_hours) if speaker_hours else 0.0

    if propose_split:
        split = _propose_split(
            {s["speaker"]: s["hours"] for s in speaker_stats},
            val_speaker_count,
            seed,
        )
        split_source = "proposed"
    else:
        split = _load_split(split_path)
        split_source = os.path.abspath(split_path) if split_path else None

    split_report = None
    if split:
        split_speakers = defaultdict(set)
        split_counts = defaultdict(int)
        split_seconds = defaultdict(float)
        for row in rows:
            name = _row_split(row, split)
            split_speakers[name].add(row.get("speaker", "unknown"))
            split_counts[name] += 1
            split_seconds[name] += dur_by_id.get(row.get("id", ""), 0.0)
        named = {k: v for k, v in split_speakers.items() if k != "unassigned"}
        leakage = set()
        keys = list(named.keys())
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                leakage |= named[keys[i]] & named[keys[j]]
        split_report = {
            "source": split_source,
            "expect_speaker_disjoint": expect_speaker_disjoint,
            "splits": {
                name: {
                    "utterances": split_counts[name],
                    "hours": round(split_seconds[name] / 3600.0, 4),
                    "speakers": sorted(named.get(name, set())),
                }
                for name in split_counts
            },
            "leaked_speakers": sorted(leakage),
            "speaker_disjoint": len(leakage) == 0,
        }

    report = {
        "manifest": os.path.abspath(manifest_path),
        "config": {
            "expected_sample_rate": expected_sample_rate,
            "min_sec": min_sec,
            "max_sec": max_sec,
            "min_utt_per_speaker": min_utt_per_speaker,
            "audio_scanned": audio_scan,
            "audio_stats": audio_stats_enabled,
            "clip_ratio_threshold": clip_ratio_threshold,
            "silence_dbfs": silence_dbfs,
        },
        "totals": {
            "utterances": len(rows),
            "speakers": len(per_speaker),
            "total_hours": round(total_seconds / 3600.0, 3),
            "effective_hours": round(effective_seconds / 3600.0, 3),
            "audited_with_audio": len(durations),
            "anomalous_utterances": len(anomalous),
        },
        "duration_seconds": {
            "min": round(min(durations), 3) if durations else 0.0,
            "p1": round(_pct(durations, 1), 3),
            "p5": round(_pct(durations, 5), 3),
            "p50": round(_pct(durations, 50), 3),
            "p95": round(_pct(durations, 95), 3),
            "p99": round(_pct(durations, 99), 3),
            "max": round(max(durations), 3) if durations else 0.0,
            "mean": round(float(np.mean(durations)), 3) if durations else 0.0,
        },
        "speaker_hours": {
            "min": round(min_h, 4),
            "p50": round(_pct(speaker_hours, 50), 4),
            "p95": round(_pct(speaker_hours, 95), 4),
            "max": round(max_h, 4),
            "imbalance_ratio": round(max_h / min_h, 2) if min_h > 0 else None,
        },
        "audio_quality": {
            "peak_p50": round(_pct(peaks, 50), 4),
            "peak_p95": round(_pct(peaks, 95), 4),
            "peak_p99": round(_pct(peaks, 99), 4),
            "peak_max": round(max(peaks), 4) if peaks else 0.0,
            "rms_dbfs_p50": round(_pct(rms_dbfs, 50), 2),
            "rms_dbfs_p5": round(_pct(rms_dbfs, 5), 2),
            "rms_dbfs_p95": round(_pct(rms_dbfs, 95), 2),
            "silent_ratio_mean": round(float(np.mean(silent_ratios)), 4) if silent_ratios else 0.0,
            "clipped_count": len(flags["clipped_audio"]),
            "silent_count": len(flags["silent_audio"]),
        },
        "text": {
            "missing_rate": round(len(flags["empty_text"]) / len(rows), 6) if rows else 0.0,
            "char_min": min(char_counts) if char_counts else 0,
            "char_p50": round(_pct(char_counts, 50), 1),
            "char_p99": round(_pct(char_counts, 99), 1),
            "char_max": max(char_counts) if char_counts else 0,
            "phoneme_p50": round(_pct(phoneme_counts, 50), 1),
            "phoneme_p99": round(_pct(phoneme_counts, 99), 1),
            "phoneme_max": max(phoneme_counts) if phoneme_counts else 0,
        },
        "sample_rate_histogram": {str(k): v for k, v in sorted(sr_hist.items())},
        "channel_histogram": {str(k): v for k, v in sorted(channel_hist.items())},
        "speakers": {
            "low_utterance_speakers": low_speakers,
            "top10": speaker_stats[:10],
            "bottom10": speaker_stats[-10:],
            "full": speaker_stats,
        },
        "duplicates": {
            "duplicate_ids": duplicate_ids,
            "duplicate_text_count": len(duplicate_texts),
            "top_duplicate_texts": duplicate_texts[:20],
        },
        "split": split_report,
        "flags": flags,
        "flag_counts": {name: len(items) for name, items in flags.items()},
    }
    return report


def _write_markdown(report, path):
    t = report["totals"]
    d = report["duration_seconds"]
    sh = report["speaker_hours"]
    aq = report["audio_quality"]
    tx = report["text"]
    fc = report["flag_counts"]
    lines = [
        "# AISHELL-3 Audit Report",
        "",
        f"- manifest: `{report['manifest']}`",
        f"- total utterances: **{t['utterances']}**",
        f"- actual speakers: **{t['speakers']}**",
        f"- total hours: **{t['total_hours']} h**",
        f"- effective hours (excl. anomalies): **{t['effective_hours']} h**",
        f"- anomalous utterances: {t['anomalous_utterances']}",
        "",
        "## Duration (seconds)",
        f"- min {d['min']} | p1 {d['p1']} | p5 {d['p5']} | p50 {d['p50']} | "
        f"p95 {d['p95']} | p99 {d['p99']} | max {d['max']} | mean {d['mean']}",
        "",
        "## Speaker hours distribution",
        f"- min {sh['min']} | p50 {sh['p50']} | p95 {sh['p95']} | max {sh['max']} | "
        f"imbalance(max/min) {sh['imbalance_ratio']}",
        f"- low-utterance speakers (< {report['config']['min_utt_per_speaker']}): "
        f"{len(report['speakers']['low_utterance_speakers'])}",
        "",
        "## Audio quality",
        f"- peak p50 {aq['peak_p50']} | p95 {aq['peak_p95']} | p99 {aq['peak_p99']} | max {aq['peak_max']}",
        f"- RMS dBFS p5 {aq['rms_dbfs_p5']} | p50 {aq['rms_dbfs_p50']} | p95 {aq['rms_dbfs_p95']}",
        f"- mean silent ratio {aq['silent_ratio_mean']}",
        f"- silent utterances {aq['silent_count']} | clipped utterances {aq['clipped_count']}",
        "",
        "## Text",
        f"- missing rate {tx['missing_rate']}",
        f"- chars: min {tx['char_min']} | p50 {tx['char_p50']} | p99 {tx['char_p99']} | max {tx['char_max']}",
        f"- phonemes: p50 {tx['phoneme_p50']} | p99 {tx['phoneme_p99']} | max {tx['phoneme_max']}",
        "",
        "## Sample rate histogram",
        *[f"- {k} Hz: {v}" for k, v in report["sample_rate_histogram"].items()],
        "",
        "## Flags",
    ]
    for name in [
        "missing_wav", "unreadable_wav", "wrong_sample_rate", "multi_channel",
        "too_short", "too_long", "empty_text", "no_phonemes",
        "silent_audio", "clipped_audio",
    ]:
        lines.append(f"- {name}: {fc.get(name, 0)}")

    split = report.get("split")
    if split:
        lines += ["", "## Split check"]
        lines.append(f"- speaker-disjoint: {split['speaker_disjoint']}")
        if split["leaked_speakers"]:
            lines.append(f"- leaked speakers: {', '.join(split['leaked_speakers'])}")
        for name, info in split["splits"].items():
            lines.append(
                f"- {name}: {info['utterances']} utts, {info['hours']} h, "
                f"{len(info['speakers'])} speakers"
            )

    lines += [
        "",
        f"## Duplicate ids: {len(report['duplicates']['duplicate_ids'])}",
        f"## Duplicate texts: {report['duplicates']['duplicate_text_count']}",
        "",
    ]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description="Audit a NANOTTS manifest")
    parser.add_argument("--manifest", default="data/manifest.jsonl")
    parser.add_argument("--out-dir", default="data/reports")
    parser.add_argument(
        "--expected-sample-rate", type=int, default=0,
        help="flag audio not at this rate; 0 = autodetect only",
    )
    parser.add_argument("--min-sec", type=float, default=0.5)
    parser.add_argument("--max-sec", type=float, default=30.0)
    parser.add_argument("--min-utt-per-speaker", type=int, default=20)
    parser.add_argument("--no-audio-scan", action="store_true")
    parser.add_argument(
        "--audio-stats", action="store_true",
        help="decode audio for peak / clipping / silence stats (slower)",
    )
    parser.add_argument("--clip-ratio-threshold", type=float, default=0.001)
    parser.add_argument("--silence-dbfs", type=float, default=-50.0)
    parser.add_argument("--max-files", type=int, default=None)
    parser.add_argument("--spk-info", default=None)
    parser.add_argument("--split", default=None, help="split json for leakage check")
    parser.add_argument("--expect-speaker-disjoint", action="store_true")
    parser.add_argument("--propose-split", action="store_true")
    parser.add_argument("--val-speaker-count", type=int, default=20)
    parser.add_argument("--seed", type=int, default=1234)
    args = parser.parse_args()

    report = audit(
        args.manifest,
        expected_sample_rate=args.expected_sample_rate,
        min_sec=args.min_sec,
        max_sec=args.max_sec,
        min_utt_per_speaker=args.min_utt_per_speaker,
        audio_scan=not args.no_audio_scan,
        audio_stats_enabled=args.audio_stats,
        clip_ratio_threshold=args.clip_ratio_threshold,
        silence_dbfs=args.silence_dbfs,
        max_files=args.max_files,
        spk_info_path=args.spk_info,
        split_path=args.split,
        expect_speaker_disjoint=args.expect_speaker_disjoint,
        propose_split=args.propose_split,
        val_speaker_count=args.val_speaker_count,
        seed=args.seed,
    )

    os.makedirs(args.out_dir, exist_ok=True)
    json_path = os.path.join(args.out_dir, "audit_report.json")
    md_path = os.path.join(args.out_dir, "audit_report.md")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    _write_markdown(report, md_path)

    t = report["totals"]
    print(
        f"audit done: {t['utterances']} utterances, {t['speakers']} speakers, "
        f"{t['total_hours']} h total / {t['effective_hours']} h effective"
    )
    print(f"flags: {report['flag_counts']}")
    print(f"report: {json_path}")
    print(f"summary: {md_path}")


if __name__ == "__main__":
    main()
