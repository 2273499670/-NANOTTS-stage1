import io, os, json, hashlib, datetime
ROOT = r"C:\Users\61522\RiderProjects\NANO_TTS"
M4 = os.path.join(ROOT, "data", "mfa", "m4_p1")
INT = os.path.join(M4, "integrity")
os.makedirs(INT, exist_ok=True)

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

def rel(p): return os.path.relpath(p, ROOT).replace("\\", "/")
def rec(p):
    return {"path": rel(p), "sha256": sha256(p), "bytes": os.path.getsize(p)}

def agg(paths):
    lines = [f"{sha256(p)}  {rel(p)}" for p in sorted(paths)]
    return {"count": len(paths), "sha256": hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest(),
            "files": lines}

scripts = []
script_dir = os.path.join(M4, "baseline", "scripts")
for base, _, fs in os.walk(script_dir):
    for n in sorted(fs):
        if n.endswith(".pyc"): continue
        scripts.append(rec(os.path.join(base, n)))
scripts.sort(key=lambda x: x["path"])

artifact_paths = [
    "data/mfa/m4_p1/selection/selection_1000.json",
    "data/mfa/m4_p1/selection/selection_summary.json",
    "data/mfa/m4_p1/selection/selection_report.md",
    "data/mfa/m4_p1/selection/tone_stratification_audit.json",
    "data/mfa/m4_p1/selection/tone_stratification_audit.md",
    "data/mfa/m4_p1/lexicon/corpus_pinyin_ipa.dict",
    "data/mfa/m4_p1/lexicon/mandarin_pinyin.dict",
    "data/mfa/m4_p1/lexicon/official_vs_ours.csv",
    "data/mfa/m4_p1/lexicon/lexicon_summary.json",
    "data/mfa/m4_p1/lexicon/lexicon_report.md",
    "data/mfa/m4_p1/lexicon/phone_set_check.json",
    "data/mfa/m4_p1/lexicon/oov.csv",
    "data/mfa/m4_p1/quality/alignment_report.md",
    "data/mfa/m4_p1/quality/alignment_report.json",
    "data/mfa/m4_p1/quality/by_speaker.csv",
    "data/mfa/m4_p1/quality/by_accent.csv",
    "data/mfa/m4_p1/quality/by_split.csv",
    "data/mfa/m4_p1/quality/f0_flags.csv",
    "data/mfa/m4_p1/quality/f0_summary.json",
    "data/mfa/m4_p1/quality/f0_report.md",
    "data/mfa/m4_p1/quality/f0_confusion.json",
    "data/mfa/m4_p1/quality/manual_boundary_error_report.md",
    "data/mfa/m4_p1/quality/manual_boundary_proxy_error.json",
    "data/mfa/m4_p1/manual_workbench/records.json",
    "data/mfa/m4_p1/manual_workbench/manual_reference_template.csv",
    "data/mfa/m4_p1/manual_workbench/template.html",
    "data/mfa/m4_p1/manual_workbench/README.md",
    "data/mfa/m4_p1/reports/m4_p1_report.md",
    "data/mfa/m4_p1/reports/dictionary_coverage_report.md",
    "data/mfa/m4_p1/reports/phone_diff_report.md",
    "data/mfa/m4_p1/reports/quality_by_speaker_accent.md",
    "data/mfa/m4_p1/reports/f0_anomaly_report.md",
    "data/mfa/m4_p1/reports/manual_boundary_error_report.md",
    "data/mfa/m4_p1/reports/data_integrity_report.md",
    "data/mfa/m4_p1/align.log",
    "data/mfa/m4_p1/baseline/env.json",
    "data/mfa/m4_p1/baseline/baseline_manifest.json",
    "data/mfa/m4_p1/baseline/SHA256SUMS.txt",
    "data/mfa/m4_p1/baseline/mfa_model_sha256.txt",
]
artifacts = []
for f in artifact_paths:
    p = os.path.join(ROOT, f)
    if os.path.exists(p):
        artifacts.append(rec(p))

labs = []
for base, _, fs in os.walk(os.path.join(M4, "corpus")):
    for n in fs:
        if n.endswith(".lab"): labs.append(os.path.join(base, n))
tgs = []
for base, _, fs in os.walk(os.path.join(M4, "aligned")):
    for n in fs:
        if n.endswith(".TextGrid"): tgs.append(os.path.join(base, n))

manifest = {
    "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
    "scope": "M4-P1 execution",
    "note": ("The original freeze in data/mfa/m4_p1/baseline/SHA256SUMS.txt covers the initial "
             "pre-execution file set. This manifest additionally hashes every M4-P1 execution "
             "script and output artifact, without modifying the original baseline freeze."),
    "counts": {
        "scripts": len(scripts), "artifacts": len(artifacts),
        "corpus_labs": len(labs), "aligned_textgrids": len(tgs),
        "selected_utterances": 1000, "distinct_lexicon_tokens": 1920,
    },
    "scripts": scripts,
    "artifacts": artifacts,
    "aggregates": {
        "corpus_labs": agg(labs),
        "aligned_textgrids": agg(tgs),
    },
}
json.dump(manifest, io.open(os.path.join(INT, "execution_manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

lines = [f"{x['sha256']}  {x['path']}" for x in scripts]
lines += [f"{x['sha256']}  {x['path']}" for x in artifacts]
lines.append(f"{manifest['aggregates']['corpus_labs']['sha256']}  AGGREGATE_CORPUS_LABS ({len(labs)} files)")
lines.append(f"{manifest['aggregates']['aligned_textgrids']['sha256']}  AGGREGATE_ALIGNED_TEXTGRIDS ({len(tgs)} files)")
io.open(os.path.join(INT, "execution_SHA256SUMS.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

print(json.dumps({"scripts": len(scripts), "artifacts": len(artifacts),
                  "labs": len(labs), "textgrids": len(tgs)}, ensure_ascii=False))
