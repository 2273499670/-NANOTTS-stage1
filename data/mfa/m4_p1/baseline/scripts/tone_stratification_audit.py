import io, os, json, re, csv
from collections import Counter, defaultdict
ROOT = r"C:\Users\61522\RiderProjects\NANO_TTS"
M4 = os.path.join(ROOT, "data", "mfa", "m4_p1")
SEL = os.path.join(M4, "selection", "selection_1000.json")
OUT = os.path.join(M4, "selection")

sel = json.load(io.open(SEL, encoding="utf-8"))
freq = Counter()
for sub in ("train", "test"):
    p = os.path.join(ROOT, "data", "raw", sub, "content.txt")
    if not os.path.exists(p): continue
    with io.open(p, encoding="utf-8", errors="ignore") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2: continue
            toks = parts[1].split()
            for i in range(0, len(toks) - 1, 2):
                w, py = toks[i], toks[i + 1]
                if w and all("\u4e00" <= c <= "\u9fff" for c in w):
                    freq[py] += 1

def tone(t):
    m = re.search(r"(\d)$", t); return m.group(1) if m else "5"

corpus_tone = Counter()
for t, n in freq.items(): corpus_tone[tone(t)] += n

sel_tone = Counter(); contain = Counter(); primary = Counter(); by_accent = defaultdict(Counter)
for r in sel:
    cnt = Counter(tone(t) for t in r["pinyin"])
    for t, n in cnt.items():
        sel_tone[t] += n
        contain[t] += 1
    dom = cnt.most_common(1)[0][0] if cnt else None
    primary[dom] += 1
    by_accent[r["accent"]][dom] += 1

def pct(a, b): return round(100.0 * a / b, 4) if b else 0
report = {
    "note": "The committed selection_1000.json was generated before the select_1000.py tone-stratification fix. This audit reports the actual tone distribution of the existing set; no re-selection was performed.",
    "utterances": len(sel),
    "corpus_tone_tokens": dict(corpus_tone),
    "selected_tone_tokens": dict(sel_tone),
    "selected_tone_token_share_pct": {k: pct(sel_tone[k], sum(sel_tone.values())) for k in sorted(sel_tone)},
    "corpus_tone_token_share_pct": {k: pct(corpus_tone[k], sum(corpus_tone.values())) for k in sorted(corpus_tone)},
    "utterances_containing_tone": dict(contain),
    "primary_tone_distribution": dict(primary),
    "primary_tone_by_accent": {a: dict(c) for a, c in by_accent.items()},
}
json.dump(report, io.open(os.path.join(OUT, "tone_stratification_audit.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

R = ["# M4-P1 Tone Stratification Audit (existing 1,000 selection)", "",
     "The committed selection was produced before the `select_1000.py` tone fix.",
     "This audit reports the actual tone distribution; **no re-selection or re-alignment was performed**.", "",
     "| tone | corpus token share | selected token share | utterances containing |", "|---|---|---|---|"]
for t in sorted(set(corpus_tone) | set(sel_tone)):
    R.append(f"| {t} | {report['corpus_tone_token_share_pct'].get(t,0)}% | "
             f"{report['selected_tone_token_share_pct'].get(t,0)}% | {contain.get(t,0)} |")
R += ["", "## Primary tone of selected utterances", "", "| primary tone | utterances |", "|---|---|"]
for t, n in sorted(primary.items(), key=lambda x: str(x[0])):
    R.append(f"| {t} | {n} |")
R += ["", "## Notes", "",
      "- `primary tone` = the most frequent tone among the utterance's pinyin tokens.",
      "- The fixed `select_1000.py` now picks the tone quota evenly across primary tones 1-5;",
      "  it is intended for future selections, not a re-run of this completed M4-P1 set."]
io.open(os.path.join(OUT, "tone_stratification_audit.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")
print(json.dumps(report["primary_tone_distribution"], ensure_ascii=False))
