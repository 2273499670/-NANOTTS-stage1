import io, os, json, random
from collections import defaultdict, Counter

ROOT = r"C:\Users\61522\RiderProjects\NANOTTS_preflight"
MAN = os.path.join(ROOT, "data", "manifest_corpus_pinyin.jsonl")
SPK = os.path.join(ROOT, "data", "raw", "spk-info.txt")
OUT = os.path.join(ROOT, "data", "mfa", "mfa_prep_20")
os.makedirs(OUT, exist_ok=True)
EDGE = {"pou1", "shei3", "zhei4", "shei2", "sen3", "ca2", "e4", "wanr2", "dianr3", "ger1"}

accent = {}
with io.open(SPK, encoding="utf-8", errors="ignore") as f:
    for line in f:
        p = line.strip().split("\t")
        if len(p) >= 4:
            accent[p[0]] = p[3].strip()

rows = []
with io.open(MAN, encoding="utf-8") as f:
    for line in f:
        if line.strip():
            rows.append(json.loads(line))

def features(r):
    toks = r.get("pinyin_tokens") or []
    text = r.get("text", "")
    erhua = any(t.endswith("r") for t in toks) or "儿" in text
    neutral = any(t.endswith("5") for t in toks)
    edge = [t for t in toks if t in EDGE]
    return erhua, neutral, edge

cands = {"edge": [], "erhua": [], "neutral": [], "south": [], "normal": []}
for r in rows:
    erhua, neutral, edge = features(r)
    rec = {"id": r["id"], "speaker": r["speaker"], "text": r.get("text", ""),
           "tokens": r.get("pinyin_tokens") or [], "accent": accent.get(r["speaker"], "unknown")}
    if edge:
        cands["edge"].append({**rec, "edge": edge})
    if erhua:
        cands["erhua"].append(rec)
    if neutral:
        cands["neutral"].append(rec)
    if rec["accent"] == "south":
        cands["south"].append(rec)
    if not erhua and not neutral and not edge:
        cands["normal"].append(rec)

rng = random.Random(2026)
chosen = []; chosen_ids = set(); speaker_used = Counter()
def add(rec, why):
    if rec["id"] in chosen_ids: return False
    chosen.append({**rec, "reason": why}); chosen_ids.add(rec["id"])
    speaker_used[rec["speaker"]] += 1
    return True

def pick(pool, n, why, prefer=None):
    pool = [r for r in pool if r["id"] not in chosen_ids]
    rng.shuffle(pool)
    if prefer:
        pool.sort(key=prefer)
    pool.sort(key=lambda r: speaker_used[r["speaker"]])
    k = 0
    for r in pool:
        if k >= n: break
        if add(r, why): k += 1
    return k

# edge first: guarantee shei3 if present, then fill pou1/other edge cases
shei = [r for r in cands["edge"] if "shei3" in r["edge"]]
if shei:
    add(shei[0], "edge_shei3")
smart = sorted(cands["edge"], key=lambda r: (0 if set(r["edge"]) & {"pou1", "shei3"} else 1, r["speaker"]))
for r in smart:
    if len([c for c in chosen if c["reason"].startswith("edge")]) >= 4: break
    add(r, "edge")
pick(cands["erhua"], 5, "erhua")
pick(cands["neutral"], 4, "neutral")
pick(cands["south"], 4, "south")
# force the 滁 chu1 case before filling normal
if "SSB03090402" not in chosen_ids:
    r = next(x for x in rows if x["id"] == "SSB03090402")
    add({"id": r["id"], "speaker": r["speaker"], "text": r["text"],
         "tokens": r["pinyin_tokens"], "accent": accent.get(r["speaker"], "unknown")}, "forced_chu1")
pick(cands["normal"], 20 - len(chosen), "normal")
# fill to 20
allc = [{"id": r["id"], "speaker": r["speaker"], "text": r["text"],
         "tokens": r["pinyin_tokens"], "accent": accent.get(r["speaker"], "unknown")} for r in rows]
rng.shuffle(allc)
for r in allc:
    if len(chosen) >= 20: break
    add(r, "fill")
chosen = chosen[:20]

# write subset manifest
sel_ids = {r["id"] for r in chosen}
with io.open(os.path.join(OUT, "subset_manifest.jsonl"), "w", encoding="utf-8") as f:
    for r in rows:
        if r["id"] in sel_ids:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
with io.open(os.path.join(OUT, "selection_20.json"), "w", encoding="utf-8") as f:
    json.dump(chosen, f, ensure_ascii=False, indent=2)

R = ["# MFA Prep: 20 Real Corpus Utterances", "",
     "Selected from the 88,035-row corpus-pinyin manifest; all rows have actual AISHELL-3 pinyin.",
     "No audio or model was modified. This is a small alignment check, not full MFA.", "",
     "| # | id | speaker | accent | reason | text | pinyin |", "|---|---|---|---|---|---|---|"]
for i, r in enumerate(chosen, 1):
    R.append(f"| {i} | `{r['id']}` | {r['speaker']} | {r['accent']} | {r['reason']} | {r['text']} | {' '.join(r['tokens'])} |")
R += ["", f"Counts: {dict(Counter(r['reason'] for r in chosen))}"]
io.open(os.path.join(OUT, "selection_20.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")
print("selected", len(chosen), "reasons", dict(Counter(r["reason"] for r in chosen)))
for r in chosen:
    print(r["id"], r["speaker"], r["accent"], r["reason"], "|", r["text"], "|", " ".join(r["tokens"]))
