import io, os, json, csv, re, sys
from collections import Counter, defaultdict
import numpy as np
sys.path.insert(0, r"C:\Users\61522\RiderProjects\NANO_TTS")
from training.alignment.textgrid import parse_textgrid
import wave

ROOT = r"C:\Users\61522\RiderProjects\NANO_TTS"
M4 = os.path.join(ROOT, "data", "mfa", "m4_p1")
SEL = os.path.join(M4, "selection", "selection_1000.json")
CORPUS = os.path.join(M4, "corpus")
ALIGNED = os.path.join(M4, "aligned")
OUT = os.path.join(M4, "quality")
os.makedirs(OUT, exist_ok=True)
SIL = {"", "sil", "sp", "spn", "<eps>"}

sel = json.load(io.open(SEL, encoding="utf-8"))
man = {}
with io.open(os.path.join(ROOT, "data", "processed", "manifest_norm.jsonl"), encoding="utf-8") as f:
    for line in f:
        if line.strip():
            r = json.loads(line); man[r["id"]] = r

def audio_dur(p):
    with wave.open(p) as w:
        return w.getnframes() / float(w.getframerate())

def find_tg(uid):
    for base, _, files in os.walk(ALIGNED):
        for n in files:
            if n == uid + ".TextGrid":
                return os.path.join(base, n)
    return None

recs = []
issues = Counter()
tone_tokens = Counter()
for s in sel:
    uid = s["id"]; tg = find_tg(uid)
    if not tg:
        issues["missing_textgrid"] += 1; continue
    t = parse_textgrid(tg)
    words = t.get("words", []); phones = t.get("phones", [])
    non_sil = [(a, b, x) for a, b, x in phones if x not in SIL]
    ws = [(a, b, x) for a, b, x in words if x not in SIL]
    durs = [b - a for a, b, x in non_sil if b - a > 0]
    dur = audio_dur(man[uid]["wav"])
    zero = sum(1 for a, b, x in non_sil if b - a <= 1e-6)
    first = min((a for a, b, x in phones), default=0.0)
    last = max((b for a, b, x in phones), default=0.0)
    timeline = sum(max(0, b - a) for a, b, x in phones)
    speech = sum(durs)
    mono = True; prev = None; ovl = 0; gaps = 0
    for a, b, x in phones:
        if a < -1e-6 or b < a: mono = False
        if prev is not None:
            if a < prev - 1e-6: ovl += 1
            elif a > prev + 1e-6: gaps += 1
        prev = max(prev, b) if prev is not None else b
    iss = []
    if not non_sil: iss.append("missing_phones")
    if last > dur + 0.05 or first < -0.01: iss.append("out_of_range")
    if dur and speech / dur < 0.5: iss.append("low_coverage")
    if non_sil and zero / len(non_sil) > 0.2: iss.append("many_zero")
    if durs and max(durs) > 2.0: iss.append("abnormal_long")
    if not mono: iss.append("non_monotonic")
    if ovl: iss.append("overlaps")
    lab = os.path.join(CORPUS, s["speaker"], uid + ".lab")
    n_lab = len(io.open(lab, encoding="utf-8").read().split()) if os.path.exists(lab) else None
    if n_lab is not None and len(ws) != n_lab:
        iss.append("word_count_mismatch")
    for a, b, x in ws:
        m = re.search(r"(\d)$", x)
        if m: tone_tokens[m.group(1)] += 1
    for i in iss: issues[i] += 1
    recs.append({"id": uid, "speaker": s["speaker"], "accent": s["accent"], "split": s["split"],
                 "dur": dur, "words": len(ws), "phones": len(non_sil), "zero": zero,
                 "max": max(durs) if durs else 0.0, "cov": speech / dur if dur else 0.0,
                 "tcov": timeline / dur if dur else 0.0, "issues": iss,
                 "testgrid": tg})

json.dump({"aligned": len(recs), "selected": len(sel), "issues": dict(issues),
           "mean_phones": round(float(np.mean([r["phones"] for r in recs])), 2),
           "zero_total": int(sum(r["zero"] for r in recs)),
           "max_phone": round(float(max(r["max"] for r in recs)), 4),
           "mean_coverage": round(float(np.mean([r["cov"] for r in recs])), 4),
           "mean_timeline_coverage": round(float(np.mean([r["tcov"] for r in recs])), 4),
           "tone_tokens": dict(tone_tokens)},
          io.open(os.path.join(OUT, "alignment_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def agg(key):
    d = defaultdict(lambda: {"utts": 0, "hours": 0.0, "phones": 0, "zero": 0, "cov": [], "tcov": [], "issues": Counter()})
    for r in recs:
        k = key(r); a = d[k]
        a["utts"] += 1; a["hours"] += r["dur"] / 3600.0; a["phones"] += r["phones"]; a["zero"] += r["zero"]
        a["cov"].append(r["cov"]); a["tcov"].append(r["tcov"])
        for i in r["issues"]: a["issues"][i] += 1
    out = {}
    for k, a in d.items():
        out[k] = {"utterances": a["utts"], "hours": round(a["hours"], 3), "phones": a["phones"],
                  "zero": a["zero"], "mean_coverage": round(float(np.mean(a["cov"])), 4),
                  "mean_timeline_coverage": round(float(np.mean(a["tcov"])), 4),
                  "issues": dict(a["issues"])}
    return out

by_speaker = agg(lambda r: r["speaker"])
by_accent = agg(lambda r: r["accent"])
by_split = agg(lambda r: r["split"])

with io.open(os.path.join(OUT, "by_speaker.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["speaker", "utterances", "hours", "phones", "zero", "mean_coverage", "mean_timeline_coverage", "issues"])
    for k, v in sorted(by_speaker.items()):
        w.writerow([k, v["utterances"], v["hours"], v["phones"], v["zero"], v["mean_coverage"], v["mean_timeline_coverage"], v["issues"]])
with io.open(os.path.join(OUT, "by_accent.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["accent", "utterances", "hours", "phones", "zero", "mean_coverage", "mean_timeline_coverage", "issues"])
    for k, v in sorted(by_accent.items()):
        w.writerow([k, v["utterances"], v["hours"], v["phones"], v["zero"], v["mean_coverage"], v["mean_timeline_coverage"], v["issues"]])
with io.open(os.path.join(OUT, "by_split.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["split", "utterances", "hours", "phones", "zero", "mean_coverage", "mean_timeline_coverage", "issues"])
    for k, v in sorted(by_split.items()):
        w.writerow([k, v["utterances"], v["hours"], v["phones"], v["zero"], v["mean_coverage"], v["mean_timeline_coverage"], v["issues"]])

R = ["# M4-P1 Alignment Quality (1,000 utterances)", "",
     f"- aligned: **{len(recs)}/{len(sel)}**; issues: {dict(issues) or 'none'}",
     f"- phone tokens: {sum(r['phones'] for r in recs)}; zero-duration: {sum(r['zero'] for r in recs)}",
     f"- mean speech coverage: {round(float(np.mean([r['cov'] for r in recs])), 4)}; timeline: {round(float(np.mean([r['tcov'] for r in recs])), 4)}",
     f"- tone token counts: {dict(tone_tokens)}", "",
     "## By accent", "", "| accent | utts | hours | phones | zero | mean cov | timeline | issues |",
     "|---|---|---|---|---|---|---|---|"]
for k, v in sorted(by_accent.items()):
    R.append(f"| {k} | {v['utterances']} | {v['hours']} | {v['phones']} | {v['zero']} | {v['mean_coverage']} | {v['mean_timeline_coverage']} | {v['issues']} |")
R += ["", "## Notes", "",
      "- Corpus pinyin (actual pronunciation) + generated pinyin->IPA lexicon; no OOV in this run.",
      "- Word-level pinyin is preserved; word count is compared to the pinyin lab token count.",
      "- This is not the full 88,030 alignment and no official duration is generated."]
io.open(os.path.join(OUT, "alignment_report.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")
print(json.dumps({"aligned": len(recs), "issues": dict(issues), "zero": sum(r["zero"] for r in recs),
                  "mean_cov": round(float(np.mean([r["cov"] for r in recs])), 4)}, ensure_ascii=False, indent=2))
