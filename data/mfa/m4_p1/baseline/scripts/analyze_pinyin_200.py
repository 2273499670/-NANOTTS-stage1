import io, os, json, sys
import numpy as np
sys.path.insert(0, r"C:\Users\61522\RiderProjects\NANO_TTS")
from training.alignment.textgrid import parse_textgrid
import wave

ROOT = r"C:\Users\61522\RiderProjects\NANO_TTS"
BASE = os.path.join(ROOT, "data", "mfa", "pinyin_pilot_200")
SEL = json.load(io.open(os.path.join(ROOT, "data", "mfa", "m3_analysis", "m3_selection.json"), encoding="utf-8"))
SIL = {"", "sil", "sp", "spn", "<eps>"}

def audio_dur(p):
    with wave.open(p) as w:
        return w.getnframes() / float(w.getframerate())

def find_tg(uid):
    for base, _, files in os.walk(os.path.join(BASE, "aligned")):
        for n in files:
            if n == uid + ".TextGrid":
                return os.path.join(base, n)
    return None

recs = []; issues = {}
for r in SEL:
    tg = find_tg(r["id"])
    if not tg:
        issues.setdefault("missing", []).append(r["id"]); continue
    t = parse_textgrid(tg)
    phones = t.get("phones", []); words = t.get("words", [])
    non_sil = [(s, e, x) for s, e, x in phones if x not in SIL]
    durs = [e - s for s, e, x in non_sil if e - s > 0]
    dur = audio_dur(r["wav"])
    zero = sum(1 for s, e, x in non_sil if e - s <= 1e-6)
    first = min((s for s, e, x in phones), default=0.0)
    last = max((e for s, e, x in phones), default=0.0)
    timeline = sum(max(0, e - s) for s, e, x in phones)
    speech = sum(durs)
    mono = True; prev = None; ovl = 0; gaps = 0
    for s, e, x in phones:
        if s < -1e-6 or e < s: mono = False
        if prev is not None:
            if s < prev - 1e-6: ovl += 1
            elif s > prev + 1e-6: gaps += 1
        prev = max(prev, e) if prev is not None else e
    iss = []
    if not non_sil: iss.append("missing_phones")
    if last > dur + 0.05 or first < -0.01: iss.append("out_of_range")
    if dur and speech / dur < 0.5: iss.append("low_coverage")
    if non_sil and zero / len(non_sil) > 0.2: iss.append("many_zero")
    if durs and max(durs) > 2.0: iss.append("abnormal_long")
    if not mono: iss.append("non_monotonic")
    if ovl: iss.append("overlaps")
    lab = os.path.join(BASE, "corpus", r["speaker"], r["id"] + ".lab")
    n_lab = len(io.open(lab, encoding="utf-8").read().split()) if os.path.exists(lab) else len(r["chars"])
    if len([1 for s, e, x in words if x not in SIL]) != n_lab:
        iss.append("word_count_mismatch")
    for i in iss: issues[i] = issues.get(i, 0) + 1
    recs.append({"id": r["id"], "dur": dur, "phones": len(non_sil), "zero": zero,
                 "max": max(durs) if durs else 0, "cov": speech / dur if dur else 0,
                 "tcov": timeline / dur if dur else 0, "last": last, "issues": iss})

print("aligned", len(recs), "/", len(SEL))
print("issues", issues)
for k in ["phones", "zero", "max", "cov", "tcov"]:
    a = np.array([r[k] for r in recs])
    print(k, "mean", round(float(a.mean()), 4), "p50", round(float(np.percentile(a, 50)), 4),
          "p95", round(float(np.percentile(a, 95)), 4), "max", round(float(a.max()), 4))
print("zero total", sum(r["zero"] for r in recs), "phones total", sum(r["phones"] for r in recs))

# 滁 case
tg = find_tg("SSB03090402")
t = parse_textgrid(tg)
print("SSB03090402 words:", [(round(s,2), round(e,2), x) for s,e,x in t["words"] if x][:4])
print("SSB03090402 phones:", [(round(s,2), round(e,2), x) for s,e,x in t["phones"][:4]])

report = {"aligned": len(recs), "total": len(SEL), "issues": issues,
          "mean_phones": round(float(np.mean([r["phones"] for r in recs])), 2),
          "zero_total": sum(r["zero"] for r in recs),
          "max_phone": round(float(max(r["max"] for r in recs)), 4),
          "mean_coverage": round(float(np.mean([r["cov"] for r in recs])), 4),
          "mean_timeline_coverage": round(float(np.mean([r["tcov"] for r in recs])), 4)}
json.dump(report, io.open(os.path.join(BASE, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

R = ["# Pinyin-mode Alignment Pilot (200 utterances)", "",
     "使用 AISHELL-3 `content.txt` 的实际拼音（含方言/非标准读音）+ 生成的拼音→IPA 词表对齐；**不隔离数据**。", "",
     f"- aligned: **{len(recs)}/{len(SEL)}**",
     f"- issue counts: {issues or 'none'}",
     f"- mean phones/utt: {report['mean_phones']}; zero-duration total: {report['zero_total']}; max phone: {report['max_phone']}s",
     f"- mean speech coverage: {report['mean_coverage']}; mean timeline coverage: {report['mean_timeline_coverage']}",
     "", "## 对比", "",
     "| mode | aligned | note |", "|---|---|---|",
     "| char A (standard dict) | 160/200 | OOV 40 句被忽略 |",
     "| char C (G2P add_words) | 200/200 | 标准读音 + G2P 补词 |",
     f"| pinyin (actual) | {len(recs)}/200 | 实际拼音，无需 G2P/隔离 |",
     "", "## 「滁」", "",
     "- `SSB03090402` 的 `chu1` 对齐为 `ʈʂʰ u˥`（tone1），与音频 F0（平）一致；char 模式为 `u˧˥`（tone2，错误）。",
     "", "## 注意", "",
     "- corpus 拼音的声调也可能是变调/标注约定（如本句「起」标 `qi2`，F0 不明确），建议后续对声调用 F0 做二次校验/人工复核。",
     "- 本节只做 200 句验证；未跑全量、未生成正式 Duration。"]
io.open(os.path.join(BASE, "report.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")
print("wrote", os.path.join(BASE, "report.md"))
