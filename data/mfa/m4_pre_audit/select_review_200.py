import io, os, json, csv, re, random
from collections import Counter, defaultdict
from pypinyin import lazy_pinyin, Style

WT = r"C:\Users\61522\RiderProjects\NANOTTS_preflight"
ROOT = r"C:\Users\61522\RiderProjects\NANO_TTS"
OUT = os.path.join(WT, "data", "mfa", "m4_pre_audit")
NP = os.path.join(WT, "data", "nanophone")
PILOT = os.path.join(WT, "data", "mfa", "mfa_prep_20")
MAN = os.path.join(WT, "data", "manifest_corpus_pinyin.jsonl")
NORM = os.path.join(ROOT, "data", "processed", "manifest_norm.jsonl")
os.makedirs(OUT, exist_ok=True)

def load_jsonl(p):
    with io.open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

def is_erhua(tok):
    b = re.sub(r"\d$", "", tok)
    return b.endswith("r") and b != "er"

def tone_digit(tok):
    m = re.search(r"(\d)$", tok)
    return m.group(1) if m else "5"

# pilot exclusions
pilot_ids = {r["id"] for r in json.load(io.open(os.path.join(PILOT, "selection_20.json"), encoding="utf-8"))}

# normalized 24k metadata
norm = {}
for r in load_jsonl(NORM):
    norm[r["id"]] = r

# audit metadata
token_counts = {}
for r in csv.DictReader(io.open(os.path.join(NP, "pronunciation_audit_tokens.csv"), encoding="utf-8-sig")):
    token_counts[r["token"]] = int(r["count"])
gaps = set()
for r in csv.DictReader(io.open(os.path.join(NP, "mfa_lexicon_gaps.csv"), encoding="utf-8-sig")):
    gaps.add(r["token"])
poly_chars = set(); strong_poly_chars = set()
for r in csv.DictReader(io.open(os.path.join(NP, "polyphonic_chars.csv"), encoding="utf-8-sig")):
    poly_chars.add(r["char"])
    bases = {re.sub(r"\d$", "", x.split(":")[0]) for x in r.get("readings", "").split(";") if x}
    if len(bases) > 1:
        strong_poly_chars.add(r["char"])
multi_words = set()
for r in csv.DictReader(io.open(os.path.join(NP, "multi_reading_words.csv"), encoding="utf-8-sig")):
    multi_words.add(r["word"])
COMMON_FUNC = set("的一不了着地得是个儿子什么是我你他她它们这那哪谁和在上下中里来去说要不要会能可就都也还又很太最更没无几多少大小好长重行只种发干为和差数量相当应分便难空间与给对把被比从向往到于关开过起出进回做看想知道觉")

# accent
accent = {}
with io.open(os.path.join(WT, "data", "raw", "spk-info.txt"), encoding="utf-8", errors="ignore") as f:
    for line in f:
        p = line.strip().split("\t")
        if len(p) >= 4: accent[p[0]] = p[3].strip()

std_cache = {}
def std_seq(word):
    if word not in std_cache:
        std_cache[word] = tuple(lazy_pinyin(word, style=Style.TONE3, neutral_tone_with_five=True, errors="ignore"))
    return std_cache[word]

QUOTA = {
    "normal": 24, "polyphonic": 24, "neutral": 22, "erhua": 22,
    "tone_sandhi": 22, "speaker_variant": 22, "low_coverage": 22,
    "mfa_gap": 22, "boundary_risk": 20,
}
FOCUS = {
    "normal": "onset/rhyme/coda and tone boundaries; no expected error",
    "polyphonic": "contextual reading vs text; onset/rhyme boundary",
    "neutral": "reduced nucleus, tone-5 duration and boundary",
    "erhua": "coda ɻ boundary and duration; rhyme must not absorb ɻ",
    "tone_sandhi": "actual tone realization vs corpus annotation",
    "speaker_variant": "accent-specific reading vs standard; do not promote to standard",
    "low_coverage": "rare phone/token coverage and boundary",
    "mfa_gap": "manual/corrected/erhua token boundary",
    "boundary_risk": "silence/trim/duration extreme; check boundary drift",
}

pools = defaultdict(list)
all_rows = []
for r in load_jsonl(MAN):
    uid = r["id"]
    if uid in pilot_ids or uid not in norm: continue
    nr = norm[uid]
    toks = tuple(r.get("pinyin_tokens") or [])
    if not toks: continue
    spk = r["speaker"]; ac = accent.get(spk, "unknown")
    words = r.get("word_pronunciations") or []
    diffs = []
    for w in words:
        wt = w.get("text", ""); seq = tuple(w.get("pinyin_tokens") or [])
        if wt and seq and seq != std_seq(wt):
            diffs.append((wt, seq))
    neutral = any(t.endswith("5") for t in toks)
    erhua = any(is_erhua(t) for t in toks)
    poly = any(w in multi_words and w not in COMMON_FUNC for w in [x.get("text", "") for x in words]) or any(ch in strong_poly_chars and ch not in COMMON_FUNC for ch in r.get("text", ""))
    rare = any(token_counts.get(t, 0) <= 5 for t in toks)
    gap = any(t in gaps for t in toks)
    diff = bool(diffs)
    speaker = diff and ac == "south"
    tone = diff and not speaker
    dur = float(nr.get("duration", 0) or 0)
    lead = float(nr.get("leading_trim_sec", 0) or 0)
    trail = float(nr.get("trailing_trim_sec", 0) or 0)
    gain = float(nr.get("applied_gain_db", 0) or 0)
    peak = float(nr.get("orig_peak", 0) or 0)
    boundary = (dur < 1.2 or dur > 15.0 or lead > 0.35 or trail > 0.35 or gain >= 12.0 or gain <= -6.0 or peak > 0.995)
    flags = []
    if neutral: flags.append("neutral")
    if erhua: flags.append("erhua")
    if poly: flags.append("polyphonic")
    if tone: flags.append("tone_sandhi")
    if speaker: flags.append("speaker_variant")
    if rare: flags.append("low_coverage")
    if gap: flags.append("mfa_gap")
    if boundary: flags.append("boundary_risk")
    normal = not (erhua or poly or gap or boundary or speaker)
    row = {
        "id": uid, "speaker": spk, "accent": ac, "text": r.get("text", ""),
        "pinyin": " ".join(toks), "standard_pypinyin": " ".join(lazy_pinyin(r.get("text", ""), style=Style.TONE3, neutral_tone_with_five=True, errors="ignore")),
        "word_diffs": "; ".join(f"{w}:{' '.join(s)}" for w, s in diffs[:4]),
        "source_flags": ";".join(flags) or "standard",
        "risk_flags": ";".join([x for x, ok in [("boundary", boundary), ("rare", rare), ("gap", gap)] if ok]) or "none",
        "duration": round(dur, 3), "audio_path": nr.get("wav", ""),
        "boundary_anomaly_slot": bool(boundary),
    }
    all_rows.append(row)
    if normal: pools["normal"].append(row)
    if poly: pools["polyphonic"].append(row)
    if neutral: pools["neutral"].append(row)
    if erhua: pools["erhua"].append(row)
    if tone: pools["tone_sandhi"].append(row)
    if speaker: pools["speaker_variant"].append(row)
    if rare: pools["low_coverage"].append(row)
    if gap: pools["mfa_gap"].append(row)
    if boundary: pools["boundary_risk"].append(row)

# deterministic, speaker-diverse selection
rng = random.Random(20261128)
chosen = []; chosen_ids = set(); speaker_used = Counter()
for cat, quota in QUOTA.items():
    pool = [r for r in pools[cat] if r["id"] not in chosen_ids]
    rng.shuffle(pool)
    pool.sort(key=lambda r: (speaker_used[r["speaker"]], rng.random()))
    k = 0
    for r in pool:
        if k >= quota: break
        if r["id"] in chosen_ids: continue
        rr = dict(r); rr["category"] = cat; rr["review_focus"] = FOCUS[cat]
        chosen.append(rr); chosen_ids.add(r["id"]); speaker_used[r["speaker"]] += 1; k += 1
    if k < quota:
        print(f"warning: category {cat} only {k}/{quota}")
# fill if needed
if len(chosen) < 200:
    rest = [r for r in all_rows if r["id"] not in chosen_ids]
    rng.shuffle(rest); rest.sort(key=lambda r: (speaker_used[r["speaker"]], rng.random()))
    for r in rest:
        if len(chosen) >= 200: break
        rr = dict(r); rr["category"] = "fill"; rr["review_focus"] = "general phone boundary review"
        chosen.append(rr); chosen_ids.add(r["id"]); speaker_used[r["speaker"]] += 1
# guarantee manual/gap key cases are represented in the 200
KEY_TOKENS = ["pou1", "shei3"]
for key in KEY_TOKENS:
    if any(key in r["pinyin"].split() for r in chosen):
        continue
    cand = next((r for r in all_rows if key in r["pinyin"].split() and r["id"] not in chosen_ids), None)
    if not cand:
        print(f"warning: no candidate for key token {key}")
        continue
    ridx = next((i for i in range(len(chosen) - 1, -1, -1)
                 if chosen[i]["category"] in ("mfa_gap", "low_coverage", "fill")
                 and not any(k in chosen[i]["pinyin"].split() for k in KEY_TOKENS)), None)
    if ridx is None:
        ridx = len(chosen) - 1
    old = chosen[ridx]
    chosen_ids.discard(old["id"]); speaker_used[old["speaker"]] -= 1
    rr = dict(cand); rr["category"] = "mfa_gap"; rr["review_focus"] = FOCUS["mfa_gap"]
    chosen[ridx] = rr; chosen_ids.add(rr["id"]); speaker_used[rr["speaker"]] += 1

chosen = chosen[:200]
for i, r in enumerate(chosen, 1):
    r["rank"] = i
    r["boundary_anomaly_slot"] = (r["category"] == "boundary_risk")
chosen.sort(key=lambda r: (list(QUOTA).index(r["category"]) if r["category"] in QUOTA else 99, r["rank"]))
for i, r in enumerate(chosen, 1):
    r["rank"] = i

fields = ["rank", "id", "speaker", "accent", "category", "text", "pinyin", "standard_pypinyin",
          "word_diffs", "source_flags", "risk_flags", "review_focus", "duration", "audio_path",
          "boundary_anomaly_slot"]
with io.open(os.path.join(OUT, "review_200_selection.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore"); w.writeheader(); w.writerows(chosen)
json.dump(chosen, io.open(os.path.join(OUT, "review_200_selection.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

# review bundle for the local UI; phones empty until full MFA
bundle = []
for r in chosen:
    bundle.append({
        "rank": r["rank"], "id": r["id"], "speaker": r["speaker"], "accent": r["accent"],
        "category": r["category"], "review_focus": r["review_focus"], "text": r["text"],
        "pinyin": r["pinyin"], "standard_pypinyin": r["standard_pypinyin"],
        "source_flags": r["source_flags"], "risk_flags": r["risk_flags"],
        "duration": r["duration"], "audio_url": f"/audio/{r['id']}.wav",
        "mfa_phones": [], "human_phones": [], "human_boundaries": [],
        "phones_available": False,
        "boundary_anomaly_slot": r["boundary_anomaly_slot"],
    })
json.dump(bundle, io.open(os.path.join(OUT, "review_bundle.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

cats = Counter(r["category"] for r in chosen)
M = ["# MFA 200-Utterance Human Boundary Review — Selection", "",
     f"- selected: **{len(chosen)}**; speakers: **{len({r['speaker'] for r in chosen})}**",
     f"- categories: **{dict(cats)}**", "",
     "Sampling is stratified, not random-only. It excludes the 20 pilot utterances and uses speaker diversity.",
     "The 20 `boundary_risk` slots are pre-alignment placeholders; after full MFA they should be replaced by samples with actual boundary anomalies (zero/short/long phone, gap/overlap, low coverage).", "",
     "| rank | id | speaker | category | text | pinyin | focus |", "|---|---|---|---|---|---|---|"]
for r in chosen:
    M.append(f"| {r['rank']} | `{r['id']}` | {r['speaker']} | {r['category']} | {r['text']} | {r['pinyin']} | {r['review_focus']} |")
M += ["", "Files: `review_200_selection.csv`, `review_200_selection.json`, `review_bundle.json`.",
      "Protocol: `review_200_protocol.md`. Local UI: `alignment_review.html` + `serve_review.py`."]
io.open(os.path.join(OUT, "review_200_selection.md"), "w", encoding="utf-8").write("\n".join(M) + "\n")

print(json.dumps({"selected": len(chosen), "speakers": len({r["speaker"] for r in chosen}), "categories": dict(cats)}, ensure_ascii=False, indent=2))
