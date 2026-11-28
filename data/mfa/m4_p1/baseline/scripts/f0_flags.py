import io, os, json, csv, re, sys
from collections import Counter, defaultdict
import numpy as np
import librosa
sys.path.insert(0, r"C:\Users\61522\RiderProjects\NANO_NTS")
sys.path.insert(0, r"C:\Users\61522\RiderProjects\NANO_TTS")
from training.alignment.textgrid import parse_textgrid

ROOT = r"C:\Users\61522\RiderProjects\NANO_TTS"
M4 = os.path.join(ROOT, "data", "mfa", "m4_p1")
SEL = os.path.join(M4, "selection", "selection_1000.json")
ALIGNED = os.path.join(M4, "aligned")
OUT = os.path.join(M4, "quality")
SIL = {"", "sil", "sp", "spn", "<eps>"}
CHAO = set("˥˦˧˨˩")

sel = json.load(io.open(SEL, encoding="utf-8"))
man = {}
with io.open(os.path.join(ROOT, "data", "processed", "manifest_norm.jsonl"), encoding="utf-8") as f:
    for line in f:
        if line.strip():
            r = json.loads(line); man[r["id"]] = r

def find_tg(uid):
    for base, _, files in os.walk(ALIGNED):
        for n in files:
            if n == uid + ".TextGrid":
                return os.path.join(base, n)
    return None

def tone_digit(tok):
    m = re.search(r"(\d)$", tok); return m.group(1) if m else "5"

def guess_tone(f0):
    if len(f0) < 4: return "?"
    st = 12 * np.log2(f0 / np.median(f0)); n = len(st)
    first = float(np.mean(st[:max(1, n // 4)])); last = float(np.mean(st[3 * n // 4:]))
    mid = float(np.mean(st[n // 4:3 * n // 4])) if n >= 4 else float(np.mean(st))
    rng = float(st.max() - st.min())
    slope = float(np.polyfit(np.linspace(0, 1, n), st, 1)[0]) if n >= 2 else 0.0
    if rng < 1.6: g = "1"
    elif last - first > 1.6 and slope > 0: g = "2"
    elif first - last > 1.6 and slope < 0: g = "4"
    elif mid < first - 0.8 and mid < last - 0.8: g = "3"
    else: g = "?"
    return g, rng, slope, first, mid, last

rows = []
for s in sel:
    uid = s["id"]; tg = find_tg(uid)
    if not tg: continue
    t = parse_textgrid(tg)
    words = [(a, b, x) for a, b, x in t.get("words", []) if x not in SIL]
    phones = [(a, b, x) for a, b, x in t.get("phones", []) if x not in SIL]
    y, sr = librosa.load(man[uid]["wav"], sr=None, mono=True)
    for (ws, we, tok) in words:
        # nucleus phone interval if any
        inside = [(a, b, x) for a, b, x in phones if (a + b) / 2 >= ws - 1e-6 and (a + b) / 2 <= we + 1e-6]
        toned = [(a, b, x) for a, b, x in inside if any(c in CHAO for c in x)]
        a, b = (toned[0][0], toned[0][1]) if toned else (ws, we)
        seg = y[int(a * sr):int(b * sr)]
        if len(seg) < int(0.04 * sr):
            rows.append({"utterance_id": uid, "speaker": s["speaker"], "accent": s["accent"], "split": s["split"],
                         "token": tok, "corpus_tone": tone_digit(tok), "start": round(ws, 3), "end": round(we, 3),
                         "f0_median": "", "range": "", "slope": "", "first": "", "mid": "", "last": "",
                         "f0_guess": "", "status": "too_short"})
            continue
        try:
            f0, _, _ = librosa.pyin(seg, fmin=60, fmax=500, sr=sr, frame_length=1024, hop_length=256, fill_na=np.nan)
            f0 = f0[~np.isnan(f0)]
        except Exception:
            f0 = np.array([])
        ct = tone_digit(tok)
        if len(f0) < 4:
            g = "?"; rng = slope = first = mid = last = ""
        else:
            g, rng, slope, first, mid, last = guess_tone(f0)
        if ct == "5":
            status = "neutral"
        elif g == "?":
            status = "ambiguous"
        elif g == ct:
            status = "match"
        else:
            status = "mismatch"
        rows.append({"utterance_id": uid, "speaker": s["speaker"], "accent": s["accent"], "split": s["split"],
                     "token": tok, "corpus_tone": ct, "start": round(ws, 3), "end": round(we, 3),
                     "f0_median": round(float(np.median(f0)), 1) if len(f0) else "",
                     "range": round(float(rng), 2) if rng != "" else "",
                     "slope": round(float(slope), 2) if slope != "" else "",
                     "first": round(float(first), 2) if first != "" else "",
                     "mid": round(float(mid), 2) if mid != "" else "",
                     "last": round(float(last), 2) if last != "" else "",
                     "f0_guess": g, "status": status})

with io.open(os.path.join(OUT, "f0_flags.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

tot = len(rows)
status = Counter(r["status"] for r in rows)
by_tone = defaultdict(Counter)
by_accent = defaultdict(Counter)
for r in rows:
    by_tone[r["corpus_tone"]][r["status"]] += 1
    by_accent[r["accent"]][r["status"]] += 1
mism = [r for r in rows if r["status"] == "mismatch"]
summary = {"tokens": tot, "status": dict(status), "by_tone": {k: dict(v) for k, v in by_tone.items()},
           "by_accent": {k: dict(v) for k, v in by_accent.items()},
           "mismatch_examples": mism[:50],
           "note": "F0 flags only; corpus pinyin is never modified."}
json.dump(summary, io.open(os.path.join(OUT, "f0_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

R = ["# M4-P1 F0 Tone Review Flags", "",
     f"- tokens analysed: **{tot}**", f"- status: {dict(status)}", "",
     "| corpus tone | match | mismatch | ambiguous | neutral | too_short |", "|---|---|---|---|---|---|"]
for t in sorted(by_tone):
    c = by_tone[t]
    R.append(f"| {t} | {c.get('match',0)} | {c.get('mismatch',0)} | {c.get('ambiguous',0)} | {c.get('neutral',0)} | {c.get('too_short',0)} |")
R += ["", "## By accent", "", "| accent | match | mismatch | ambiguous | neutral |", "|---|---|---|---|---|"]
for a in sorted(by_accent):
    c = by_accent[a]
    R.append(f"| {a} | {c.get('match',0)} | {c.get('mismatch',0)} | {c.get('ambiguous',0)} | {c.get('neutral',0)} |")
R += ["", "## Mismatch examples (top 20)", "", "| utt | token | tone | F0 guess | range | slope |", "|---|---|---|---|---|---|"]
for r in mism[:20]:
    R.append(f"| {r['utterance_id']} | {r['token']} | {r['corpus_tone']} | {r['f0_guess']} | {r['range']} | {r['slope']} |")
R += ["", "F0 只是复核标记，不自动修改 corpus 拼音；ambiguous/mismatch 需人工复核。"]
io.open(os.path.join(OUT, "f0_report.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")
print(json.dumps({"tokens": tot, "status": dict(status), "mismatch": len(mism)}, ensure_ascii=False, indent=2))
