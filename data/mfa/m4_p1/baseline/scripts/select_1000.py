import io, os, json, re, random
from collections import Counter

# NOTE: the committed data/mfa/m4_p1/selection/selection_1000.json was generated
# before the tone-stratified fix below. Re-running this script would produce a
# different 1,000-utterance set and would require re-alignment. Do not re-run it
# for M4-P1 acceptance; the fixed logic is for future selections.

ROOT = r"C:\Users\61522\RiderProjects\NANO_TTS"
RAW = os.path.join(ROOT, "data", "raw")
MAN = os.path.join(ROOT, "data", "processed", "manifest_norm.jsonl")
SPLIT = os.path.join(ROOT, "data", "splits", "stage1_split.json")
SPK = os.path.join(ROOT, "data", "raw", "spk-info.txt")
FLAGS = os.path.join(ROOT, "data", "reports", "accent_audit", "utterance_flags.jsonl")
HIGH = os.path.join(ROOT, "data", "reports", "accent_audit", "high_accent_speakers.txt")
BASE200 = os.path.join(ROOT, "data", "mfa", "m3_analysis", "m3_selection.json")
OUT = os.path.join(ROOT, "data", "mfa", "m4_p1", "selection")
os.makedirs(OUT, exist_ok=True)

def load_jsonl(p):
    with io.open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

accent = {}
with io.open(SPK, encoding="utf-8", errors="ignore") as f:
    for line in f:
        p = line.strip().split("\t")
        if len(p) >= 4: accent[p[0]] = p[3].strip()
high = set(l.strip() for l in io.open(HIGH, encoding="utf-8") if l.strip())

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
                w, py = toks[i], toks[i+1]
                if w and all("\u4e00" <= c <= "\u9fff" for c in w):
                    pairs.append((w, py))
            if pairs: entries[uid] = pairs

rows = load_jsonl(MAN)
split = json.load(io.open(SPLIT, encoding="utf-8-sig"))
utt_split = split["utterance"]
flags = {x["utterance_id"]: x for x in load_jsonl(FLAGS)}
base_ids = [r["id"] for r in json.load(io.open(BASE200, encoding="utf-8"))]

freq = Counter()
for pairs in entries.values():
    for _, py in pairs: freq[py] += 1
ALL = set(freq)

F = {}
for r in rows:
    uid = r["id"]; pairs = entries.get(uid, [])
    toks = [py for _, py in pairs]; words = [w for w, _ in pairs]
    F[uid] = {
        "speaker": r.get("speaker"), "accent": accent.get(r.get("speaker"), "unknown"),
        "split": utt_split.get(uid, ""), "duration": float(r.get("duration", 0)),
        "tokens": toks, "tset": set(toks),
        "erhua": any(re.search(r"r\d$", t) for t in toks) or any(w.endswith("儿") for w in words),
        "neutral": any(t.endswith("5") for t in toks),
        "nonstd": flags.get(uid, {}).get("nonstd", 0),
        "rare": [t for t in set(toks) if freq[t] <= 10],
    }

chosen = []; cs = set(); reason = {}; spk_count = Counter()
def add(uid, why):
    if uid in cs or uid not in F: return False
    chosen.append(uid); cs.add(uid); reason[uid] = why
    spk_count[F[uid]["speaker"]] += 1
    return True

for uid in base_ids: add(uid, "base_200")
covered = set().union(*(F[u]["tset"] for u in chosen)) if chosen else set()
priority = ALL - covered
print("base", len(chosen), "covered", len(covered), "priority", len(priority))

# greedy set cover up to total 650
while priority and len(chosen) < 800:
    best, best_gain = None, 0.0
    for r in rows:
        uid = r["id"]
        if uid in cs: continue
        new = F[uid]["tset"] & priority
        if not new: continue
        gain = sum(1.0 / max(freq[t], 1) for t in new) + 0.02 / (1 + spk_count[F[uid]["speaker"]])
        if spk_count[F[uid]["speaker"]] >= 20:
            gain *= 0.15
        if gain > best_gain:
            best, best_gain = uid, gain
    if best is None: break
    add(best, "rare_cover")
    covered |= F[best]["tset"]; priority -= F[best]["tset"]
print("greedy ->", len(chosen), "covered", len(covered), "priority", len(priority))

def pick(pred, n, why):
    pool = [r["id"] for r in rows if r["id"] not in cs and pred(F[r["id"]])]
    random.Random(2026).shuffle(pool)
    pool.sort(key=lambda u: spk_count[F[u]["speaker"]])
    k = 0
    for uid in pool:
        if k >= n or len(chosen) >= 1000: break
        if add(uid, why): k += 1
    return k

def primary_tone(f):
    c = Counter(t[-1] for t in f["tokens"] if t and t[-1].isdigit())
    if not c: return None
    return c.most_common(1)[0][0]

def pick_tone(n):
    # Real tone stratification: group by the dominant tone of the utterance and
    # pick evenly across tones 1-5, instead of "any utterance with tokens".
    per = max(1, n // 5)
    left = n
    for tone in "12345":
        k = pick(lambda f, t=tone: primary_tone(f) == t, per, f"tone_{tone}")
        left -= k
    if left > 0:
        pick(lambda f: True, left, "tone_fill")

for why, n, pred in [
    ("erhua", 40, lambda f: f["erhua"]),
    ("neutral", 40, lambda f: f["neutral"]),
    ("south", 40, lambda f: f["accent"] == "south"),
    ("nonstd", 40, lambda f: f["nonstd"] > 0),
    ("high_accent", 15, lambda f: f["speaker"] in high),
    ("rare_token", 15, lambda f: len(f["rare"]) > 0),
]:
    k = pick(pred, n, why)
    print(why, k, "total", len(chosen))

pick_tone(10)

# fill to 1000
pool = [r["id"] for r in rows if r["id"] not in cs]
random.Random(2026).shuffle(pool)
pool.sort(key=lambda u: spk_count[F[u]["speaker"]])
for uid in pool:
    if len(chosen) >= 1000: break
    add(uid, "fill")
print("total", len(chosen))

# ensure missing tokens
sel_tokens = set().union(*(F[u]["tset"] for u in chosen))
for tok in ("pou1", "shei3"):
    if tok not in sel_tokens:
        cand = next((r["id"] for r in rows if r["id"] not in cs and tok in F[r["id"]]["tset"]), None)
        if cand:
            add(cand, "forced_missing_token")
            sel_tokens |= F[cand]["tset"]

# trim to 1000 if over (should not happen)
if len(chosen) > 1000:
    for uid in chosen[1000:]:
        reason.pop(uid, None)
    chosen = chosen[:1000]

out = []
for uid in chosen:
    f = F[uid]
    out.append({"id": uid, "speaker": f["speaker"], "accent": f["accent"], "split": f["split"],
                "duration": round(f["duration"], 3), "reason": reason.get(uid, "fill"),
                "erhua": f["erhua"], "neutral": f["neutral"], "nonstd": f["nonstd"],
                "rare_tokens": f["rare"], "tones": sorted({t[-1] for t in f["tokens"] if t[-1].isdigit()}),
                "pinyin": f["tokens"]})
json.dump(out, io.open(os.path.join(OUT, "selection_1000.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

sel_tokens = set().union(*(F[u]["tset"] for u in chosen))
uncovered = sorted(ALL - sel_tokens)
by_reason = Counter(reason.get(u, "fill") for u in chosen)
by_accent = Counter(F[u]["accent"] for u in chosen)
by_split = Counter(F[u]["split"] for u in chosen)
tone_counts = Counter()
for u in chosen:
    for t in F[u]["tokens"]:
        if t and t[-1].isdigit(): tone_counts[t[-1]] += 1
spk = Counter(F[u]["speaker"] for u in chosen)
summary = {
    "total": len(chosen), "base_200": len(base_ids), "added": len(chosen) - len(base_ids),
    "unique_speakers": len(spk), "speakers_min": min(spk.values()), "speakers_max": max(spk.values()),
    "speakers_median": sorted(spk.values())[len(spk)//2],
    "hours": round(sum(F[u]["duration"] for u in chosen) / 3600.0, 3),
    "by_reason": dict(by_reason), "by_accent": dict(by_accent), "by_split": dict(by_split),
    "tone_counts": dict(tone_counts),
    "distinct_tokens_total": len(ALL), "distinct_tokens_selected": len(sel_tokens),
    "uncovered_tokens": uncovered,
    "pou1_covered": "pou1" in sel_tokens, "shei3_covered": "shei3" in sel_tokens,
}
json.dump(summary, io.open(os.path.join(OUT, "selection_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

R = ["# M4-P1 Selection (1,000 utterances)", "",
     f"- total **{summary['total']}**: 200 base + {summary['added']} new",
     f"- speakers **{summary['unique_speakers']}**, hours **{summary['hours']}**",
     f"- by reason: {summary['by_reason']}",
     f"- by accent: {summary['by_accent']}",
     f"- by split: {summary['by_split']}",
     f"- tones: {summary['tone_counts']}",
     f"- distinct pinyin tokens covered: **{summary['distinct_tokens_selected']}/{summary['distinct_tokens_total']}**",
     f"- uncovered tokens: {summary['uncovered_tokens'][:200] or 'none'}",
     f"- pou1 covered: {summary['pou1_covered']}; shei3 covered: {summary['shei3_covered']}",
     "", "## Notes", "",
     "- Base 200 are the M3 pinyin-mode validation set; new 800 are stratified.",
     "- Selection is deterministic (seed 2026); no audio moved/deleted.",
     "- `selection_1000.json` records pinyin and selection reason per utterance."]
io.open(os.path.join(OUT, "selection_report.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")
print(json.dumps({k: v for k, v in summary.items() if k != "uncovered_tokens"}, ensure_ascii=False, indent=2))
print("uncovered", len(uncovered))
