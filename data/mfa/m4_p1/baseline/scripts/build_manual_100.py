import io, os, json, re, random, shutil, base64, sys
import numpy as np
import soundfile as sf
sys.path.insert(0, r"C:\Users\61522\RiderProjects\NANO_TTS")
from training.alignment.textgrid import parse_textgrid

ROOT = r"C:\Users\61522\RiderProjects\NANO_TTS"
M4 = os.path.join(ROOT, "data", "mfa", "m4_p1")
SEL = os.path.join(M4, "selection", "selection_1000.json")
RAW = os.path.join(ROOT, "data", "raw")
ALIGNED = os.path.join(M4, "aligned")
MAN = os.path.join(ROOT, "data", "processed", "manifest_norm.jsonl")
SPK = os.path.join(ROOT, "data", "raw", "spk-info.txt")
OUT = os.path.join(M4, "manual_workbench")
AUD = os.path.join(OUT, "audio")
TPL = os.path.join(OUT, "template.html")
os.makedirs(AUD, exist_ok=True)
if not os.path.exists(TPL):
    raise FileNotFoundError(f"workbench template missing: {TPL}")
SIL = {"", "sil", "sp", "spn", "<eps>"}
STOP = {"p","pʰ","pʲ","pʷ","t","tʰ","tʲ","tʷ","k","kʰ","kʷ","ts","tsʰ",
        "tɕ","tɕʰ","tɕʷ","ʈʂ","ʈʂʰ","ʔ"}

sel = json.load(io.open(SEL, encoding="utf-8"))
accent = {}
with io.open(SPK, encoding="utf-8", errors="ignore") as f:
    for line in f:
        p = line.strip().split("\t")
        if len(p) >= 4: accent[p[0]] = p[3].strip()
man = {}
with io.open(MAN, encoding="utf-8") as f:
    for line in f:
        if line.strip():
            r = json.loads(line); man[r["id"]] = r
entries = {}
for sub in ("train", "test"):
    p = os.path.join(RAW, sub, "content.txt")
    if not os.path.exists(p): continue
    with io.open(p, encoding="utf-8", errors="ignore") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2: continue
            uid = os.path.splitext(parts[0])[0]
            toks = parts[1].split(); pairs = []
            for i in range(0, len(toks) - 1, 2):
                w, py = toks[i], toks[i + 1]
                if w and all("\u4e00" <= c <= "\u9fff" for c in w):
                    pairs.append((w, py))
            if pairs: entries[uid] = pairs

# pick 100 stratified
rng = random.Random(2026)
chosen = []; cs = set()
def add(s, why):
    if s["id"] in cs: return
    chosen.append((s, why)); cs.add(s["id"])
def pick(pred, n, why):
    pool = [s for s in sel if s["id"] not in cs and pred(s)]
    rng.shuffle(pool)
    for s in pool[:n]: add(s, why)
pick(lambda s: s["accent"] == "south", 30, "south")
pick(lambda s: s["erhua"], 20, "erhua")
pick(lambda s: s["neutral"], 20, "neutral")
pick(lambda s: s["nonstd"] > 0, 20, "nonstd")
pick(lambda s: s["accent"] == "north", 10, "north")
pool = [s for s in sel if s["id"] not in cs]
rng.shuffle(pool)
for s in pool:
    if len(chosen) >= 100: break
    add(s, "fill")
chosen = chosen[:100]

def find_tg(uid):
    for base, _, files in os.walk(ALIGNED):
        for n in files:
            if n == uid + ".TextGrid":
                return os.path.join(base, n)
    return None

_c = {}
def env(src):
    if src in _c: return _c[src]
    x, sr = sf.read(src, dtype="float32", always_2d=False)
    if x.ndim > 1: x = x[:, 0]
    frame = max(1, int(0.005 * sr)); hop = max(1, int(0.001 * sr))
    n = max(1, (len(x) - frame) // hop + 1)
    e = np.array([np.sqrt(np.mean(x[i*hop:i*hop+frame]**2)) for i in range(n)])
    if n >= 5: e = np.convolve(e, np.ones(5)/5, mode="same")
    _c[src] = (x, sr, e, frame, hop)
    return _c[src]

def valley(src, t, side, allow_in, allow_out):
    x, sr, e, frame, hop = env(src)
    if side == "start":
        lo = t - (0.08 if allow_out else 0.005)
        hi = t + (0.10 if allow_in else 0.005)
        lctx = (t-0.15, t); rctx = (t, t+0.25)
    else:
        lo = t - (0.04 if allow_in else 0.005)
        hi = t + (0.14 if allow_out else 0.005)
        lctx = (t-0.25, t); rctx = (t, t+0.15)
    ix = lambda z: max(0, min(len(e), int(round(z*sr/hop))))
    a, b = ix(lo), ix(hi)
    if b <= a: return None
    m = a + int(np.argmin(e[a:b]))
    val = float(e[m])
    lmax = float(e[ix(lctx[0]):ix(lctx[1])].max()) if ix(lctx[1]) > ix(lctx[0]) else 1e-9
    rmax = float(e[ix(rctx[0]):ix(rctx[1])].max()) if ix(rctx[1]) > ix(rctx[0]) else 1e-9
    ratio = val / (min(lmax, rmax) or 1e-9)
    w = 0; j = m
    while j >= 0 and e[j] < 0.03: w += 1; j -= 1
    j = m + 1
    while j < len(e) and e[j] < 0.03: w += 1; j += 1
    if ratio <= 0.35 and w*hop/sr*1000 >= 12:
        return (m*hop + frame/2)/sr
    return None

records = []
unique = []
for i, (s, why) in enumerate(chosen, 1):
    uid = s["id"]; tg = find_tg(uid)
    if not tg: continue
    t = parse_textgrid(tg)
    words = [(a, b, x) for a, b, x in t.get("words", []) if x not in SIL]
    phones = [(a, b, x) for a, b, x in t.get("phones", []) if x not in SIL]
    pairs = entries.get(uid, [])
    if len(words) != len(pairs) or not pairs: continue
    idx = max(range(len(pairs)), key=lambda j: len(pairs[j][0]))
    word, py = pairs[idx]
    ws, we, wtok = words[idx]
    ins = [(a, b, x) for a, b, x in phones if (a+b)/2 >= ws-1e-6 and (a+b)/2 <= we+1e-6]
    if not ins: continue
    nxt = next((x for a, b, x in phones if a >= we-0.01), None)
    first = ins[0][2]
    allow_in = (first in STOP)
    allow_out = (nxt in STOP or nxt is None)
    auto_s = ws; auto_e = we
    if ws > 0.005:
        v = valley(man[uid]["wav"], ws, "start", allow_in, True)
        if v: auto_s = v
    x, sr, e, frame, hop = env(man[uid]["wav"]); dur = len(x)/sr
    if we < dur - 0.005:
        v = valley(man[uid]["wav"], we, "end", True, allow_out)
        if v: auto_e = v
    if auto_e - auto_s < 0.06:
        auto_s, auto_e = ws, we
    char_index = sum(len(w) for w, _ in pairs[:idx])
    records.append({
        "key": f"m4p1_{i:03d}", "source": "m4p1", "review_id": i, "uid": uid, "utterance_id": uid,
        "speaker": s["speaker"], "target_char": word, "char_index": char_index,
        "sentence_text": man[uid].get("text", ""), "context": word,
        "mfa_start": round(ws, 4), "mfa_end": round(we, 4),
        "auto_start": round(auto_s, 4), "auto_end": round(auto_e, 4),
        "manual_start": round(auto_s, 4), "manual_end": round(auto_e, 4),
        "final_start": round(auto_s, 4), "final_end": round(auto_e, 4),
        "review_status": "pending", "reviewer_note": "", "updated_at": "",
        "auto_status": "pinyin_mode", "auto_reason": f"corpus pinyin; reason={why}",
        "pypinyin": py, "nano_phonemes": py, "mfa_phones": " ".join(x for _, _, x in ins),
        "audio": "audio/full_" + uid + ".wav", "wav_source": man[uid]["wav"],
    })
    if uid not in unique: unique.append(uid)

print("records", len(records), "unique", len(unique))

# PCM + peaks + audio copies
pcm_js = {}
for uid in unique:
    src = man[uid]["wav"]; dst = os.path.join(AUD, "full_" + uid + ".wav")
    if not os.path.exists(dst): shutil.copy2(src, dst)
    data, sr = sf.read(src, dtype="int16", always_2d=False)
    if data.ndim > 1: data = data[:, 0]
    dur = len(data) / sr
    N = min(4000, max(1, len(data)))
    idx = np.linspace(0, len(data), N + 1).astype(np.int64)
    peaks = np.zeros(N)
    for j in range(N):
        a, b = idx[j], max(idx[j] + 1, idx[j + 1])
        peaks[j] = np.max(np.abs(data[a:b].astype(np.int32)))
    m = peaks.max() or 1
    pcm_js[uid] = {"sr": int(sr), "duration": round(dur, 6),
                   "peaks": np.round(peaks / m * 255).astype(np.uint8).tolist(),
                   "pcm": base64.b64encode(data.tobytes()).decode("ascii")}
with io.open(os.path.join(OUT, "waveform_data.js"), "w", encoding="utf-8") as f:
    f.write("window.NANOTTS_PCM = ")
    json.dump(pcm_js, f, ensure_ascii=False, separators=(",", ":"))
    f.write(";\n")

json.dump(records, io.open(os.path.join(OUT, "records.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
tpl = io.open(TPL, encoding="utf-8").read()
html = tpl.replace("__RECORDS__", json.dumps(records, ensure_ascii=False).replace("</", "<\\/"))
io.open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(html)

# initial boundaries + template
import csv
F = ["key", "utterance_id", "speaker", "target_char", "pypinyin", "mfa_start", "mfa_end",
     "auto_start", "auto_end", "manual_start", "manual_end", "final_start", "final_end", "review_status", "reviewer_note"]
with io.open(os.path.join(OUT, "manual_reference_template.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=F); w.writeheader()
    for r in records: w.writerow({k: r.get(k, "") for k in F})

# automatic proxy error vs MFA
errs = []
for r in records:
    errs.append({"key": r["key"], "speaker": r["speaker"],
                 "start_err_ms": round((r["auto_start"] - r["mfa_start"]) * 1000, 1),
                 "end_err_ms": round((r["auto_end"] - r["mfa_end"]) * 1000, 1),
                 "mfa_dur": round(r["mfa_end"] - r["mfa_start"], 4),
                 "auto_dur": round(r["auto_end"] - r["auto_start"], 4)})
se = np.array([abs(x["start_err_ms"]) for x in errs]); ee = np.array([abs(x["end_err_ms"]) for x in errs])
summary = {"n": len(records), "start_abs_ms_mean": round(float(se.mean()), 2),
           "start_abs_ms_p50": round(float(np.percentile(se, 50)), 2),
           "start_abs_ms_p90": round(float(np.percentile(se, 90)), 2),
           "end_abs_ms_mean": round(float(ee.mean()), 2),
           "end_abs_ms_p50": round(float(np.percentile(ee, 50)), 2),
           "end_abs_ms_p90": round(float(np.percentile(ee, 90)), 2),
           "human_reference_status": "PENDING — use manual_workbench/index.html to adjust 100 boundaries and export manual_boundaries.json"}
json.dump(summary, io.open(os.path.join(M4, "quality", "manual_boundary_proxy_error.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

R = ["# M4-P1 Manual Boundary Reference (100 sentences)", "",
     "The waveform workbench is provided; **human reference boundaries are PENDING** (I cannot listen/drag).",
     "As an interim, an automatic energy-valley proxy is compared with MFA pinyin-mode boundaries.", "",
     f"- records: **{len(records)}**",
     f"- MFA start vs auto proxy abs error: mean **{summary['start_abs_ms_mean']} ms**, p50 {summary['start_abs_ms_p50']}, p90 {summary['start_abs_ms_p90']}",
     f"- MFA end   vs auto proxy abs error: mean **{summary['end_abs_ms_mean']} ms**, p50 {summary['end_abs_ms_p50']}, p90 {summary['end_abs_ms_p90']}",
     "", "## How to produce the human reference", "",
     "1. Open `data/mfa/m4_p1/manual_workbench/index.html` (Chrome/Edge/Firefox).",
     "2. For each record, adjust the orange selection to the true word boundaries; use loop playback.",
     "3. Confirm/save, then export `manual_boundaries.json`.",
     "4. Re-run the error comparison script with the exported file (human vs MFA).",
     "", "Automatic proxy is **not** a human reference; it is only an interim estimate of MFA boundary error.",
     "Files: `manual_reference_template.csv`, `records.json`, `manual_boundary_proxy_error.json`."]
io.open(os.path.join(M4, "quality", "manual_boundary_error_report.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")
print(json.dumps(summary, ensure_ascii=False, indent=2))
