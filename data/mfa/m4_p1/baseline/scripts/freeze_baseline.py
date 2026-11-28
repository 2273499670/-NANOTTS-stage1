import io, os, json, hashlib, datetime

ROOT = r"C:\Users\61522\RiderProjects\NANO_TTS"
BASE = os.path.join(ROOT, "data", "mfa", "m4_p1", "baseline")

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def rel(p):
    return os.path.relpath(p, ROOT).replace("\\", "/")

files = [
    "data/raw/train/content.txt",
    "data/raw/test/content.txt",
    "data/raw/spk-info.txt",
    "data/raw/phone_set.txt",
    "data/processed/manifest_norm.jsonl",
    "data/splits/stage1_split.json",
    "data/mfa/mandarin_china_mfa.dict",
    "data/mfa/pinyin_lexicon/corpus_pinyin_ipa.dict",
    "data/mfa/pinyin_lexicon/coverage.csv",
    "data/mfa/pinyin_lexicon/coverage_summary.json",
    "data/mfa/pinyin_lexicon/coverage_report.md",
    "data/mfa/pinyin_pilot_200/report.json",
    "data/mfa/pinyin_pilot_200/report.md",
    "data/mfa/m3_analysis/m3_selection.json",
]
lines = []
manifest = {}
for f in files:
    p = os.path.join(ROOT, f)
    if os.path.exists(p):
        h = sha256(p)
        lines.append(f"{h}  {f}")
        manifest[f] = {"sha256": h, "bytes": os.path.getsize(p)}
    else:
        lines.append(f"MISSING  {f}")

# script/config hashes
for base, _, fs in os.walk(os.path.join(BASE, "scripts")):
    for n in sorted(fs):
        p = os.path.join(base, n)
        h = sha256(p)
        lines.append(f"{h}  {rel(p)}")
        manifest[rel(p)] = {"sha256": h, "bytes": os.path.getsize(p)}

# 200 alignment aggregate
tg_root = os.path.join(ROOT, "data", "mfa", "pinyin_pilot_200", "aligned")
tgs = []
for base, _, fs in os.walk(tg_root):
    for n in fs:
        if n.endswith(".TextGrid"):
            tgs.append(os.path.join(base, n))
tgs.sort()
tg_lines = []
for p in tgs:
    tg_lines.append(f"{sha256(p)}  {rel(p)}")
agg = hashlib.sha256("\n".join(tg_lines).encode("utf-8")).hexdigest()
lines.append(f"{agg}  AGGREGATE_TEXTGRIDS_200 ({len(tgs)} files)")
manifest["_aggregate_textgrids_200"] = {"sha256": agg, "files": len(tgs)}

with io.open(os.path.join(BASE, "SHA256SUMS.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

env = {
    "frozen_at": datetime.datetime.now().isoformat(timespec="seconds"),
    "mfa": "3.4.5",
    "python": "3.14.10",
    "conda": "26.9.4",
    "os": "Ubuntu 24.04.4 LTS (WSL2)",
    "gpu": "NVIDIA RTX A4000",
    "acoustic_model": "mandarin_mfa v3.0.0",
    "dictionary_official": "mandarin_china_mfa v3.0.0",
    "dictionary_pinyin": "mandarin_pinyin v2",
    "pinyin_lexicon": "data/mfa/pinyin_lexicon/corpus_pinyin_ipa.dict (generated)",
    "baseline_200_aligned": "data/mfa/pinyin_pilot_200/aligned",
    "note": "Original raw data, normalize output, content.txt, split and the 200-utterance alignments are frozen here by SHA256.",
}
json.dump(env, io.open(os.path.join(BASE, "env.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump(manifest, io.open(os.path.join(BASE, "baseline_manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("files hashed", len(lines), "textgrids", len(tgs), "aggregate", agg[:16])
