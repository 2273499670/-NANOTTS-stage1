import json, io, os
from collections import Counter
ROOT = r"C:\Users\61522\RiderProjects\NANO_TTS"
sel = json.load(io.open(os.path.join(ROOT, "data", "mfa", "m4_p1", "selection", "selection_1000.json"), encoding="utf-8"))
summ = json.load(io.open(os.path.join(ROOT, "data", "mfa", "m4_p1", "selection", "selection_summary.json"), encoding="utf-8"))
freq = Counter()
for sub in ("train", "test"):
    p = os.path.join(ROOT, "data", "raw", sub, "content.txt")
    with io.open(p, encoding="utf-8", errors="ignore") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2: continue
            toks = parts[1].split()
            for i in range(0, len(toks) - 1, 2):
                w, py = toks[i], toks[i + 1]
                if w and all("\u4e00" <= c <= "\u9fff" for c in w):
                    freq[py] += 1
sel_tokens = set(t for r in sel for t in r["pinyin"])
tot = sum(freq.values()); cov = sum(freq[t] for t in sel_tokens)
unc = sorted(((freq[t], t) for t in set(freq) - sel_tokens), reverse=True)
print("token occurrence coverage %.3f%%" % (100 * cov / tot), "covered", cov, "total", tot)
print("uncovered distinct", len(unc), "occurrences", sum(n for n, _ in unc),
      "%.3f%%" % (100 * sum(n for n, _ in unc) / tot))
print("top uncovered", unc[:20])
summ["token_occurrence_coverage"] = round(cov / tot, 6)
summ["uncovered_token_occurrences"] = sum(n for n, _ in unc)
summ["top_uncovered_tokens"] = [{"token": t, "freq": n} for n, t in unc[:30]]
json.dump(summ, io.open(os.path.join(ROOT, "data", "mfa", "m4_p1", "selection", "selection_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
