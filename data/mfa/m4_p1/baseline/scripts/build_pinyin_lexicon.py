import io, os, json, re, sys, csv
from collections import Counter, defaultdict
sys.path.insert(0, r"C:\Users\61522\RiderProjects\NANO_TTS")
sys.path.insert(0, r"C:\Users\61522\AppData\Local\Temp\opencode")
from pinyin_ipa import build, ipa_for, norm, base, syl_tone

ROOT = r"C:\Users\61522\RiderProjects\NANO_TTS"
RAW = os.path.join(ROOT, "data", "raw")
DICT = os.path.join(ROOT, "data", "mfa", "mandarin_china_mfa.dict")
AC = os.path.join(ROOT, "data", "mfa", "m3_final_validation", "acoustic_phone_inventory.json")
OUT = os.path.join(ROOT, "data", "mfa", "pinyin_lexicon")
os.makedirs(OUT, exist_ok=True)

ac_phones = set(json.load(io.open(AC, encoding="utf-8"))["phones"]) | {"sil", "spn"}
syl_map, variants = build(DICT)
print("exact syllables in MFA dict:", len(syl_map))

# distinct corpus syllables
cnt = Counter()
for sub in ("train", "test"):
    p = os.path.join(RAW, sub, "content.txt")
    if not os.path.exists(p): continue
    with io.open(p, encoding="utf-8", errors="ignore") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2: continue
            toks = parts[1].split()
            for i in range(0, len(toks) - 1, 2):
                word, py = toks[i], toks[i + 1]
                if word and all("\u4e00" <= c <= "\u9fff" for c in word):
                    cnt[norm(py)] += 1

rows = []
for syl, n in cnt.most_common():
    ipa = ipa_for(syl, syl_map, variants)
    if syl in syl_map:
        src = "exact"
    elif base(syl) in variants:
        src = "base_fallback"
    elif ipa:
        src = "other"
    else:
        src = "missing"
    bad = [p for p in (ipa or []) if p not in ac_phones]
    rows.append({"syllable": syl, "count": n, "ipa": " ".join(ipa) if ipa else "",
                 "source": src, "invalid_phones": " ".join(bad)})

with io.open(os.path.join(OUT, "corpus_pinyin_ipa.dict"), "w", encoding="utf-8") as f:
    for r in rows:
        if r["ipa"]:
            f.write(r["syllable"] + "\t" + r["ipa"] + "\n")
with io.open(os.path.join(OUT, "coverage.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

tot = sum(r["count"] for r in rows)
missing = [r for r in rows if r["source"] == "missing"]
by_src = Counter(r["source"] for r in rows)
by_src_tokens = Counter()
for r in rows: by_src_tokens[r["source"]] += r["count"]
invalid = [r for r in rows if r["invalid_phones"]]
summary = {
    "distinct_corpus_syllables": len(rows),
    "total_tokens": tot,
    "by_source": dict(by_src), "by_source_tokens": dict(by_src_tokens),
    "coverage_exact_pct": round(100 * by_src_tokens["exact"] / tot, 3),
    "with_ipa": len(rows) - len(missing),
    "missing_syllables": len(missing),
    "invalid_phone_syllables": len(invalid),
    "examples": {s: next((r["ipa"] for r in rows if r["syllable"] == s), None)
                 for s in ["chu1", "chu2", "si4", "e4", "ca2", "sen3", "shen3", "you2", "wo2", "qi2", "le5", "de5"]},
    "top_missing": [r["syllable"] for r in missing[:50]],
    "top_invalid": [{"syllable": r["syllable"], "phones": r["invalid_phones"]} for r in invalid[:30]],
}
json.dump(summary, io.open(os.path.join(OUT, "coverage_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

R = ["# Corpus Pinyin -> IPA Lexicon Coverage", "",
     "由 AISHELL-3 `content.txt` 的实际拼音（含非标准读音）+ MFA 词典构建。",
     "**未改词典/音频/NanoG2P；只是新词表。**", "",
     f"- 不同拼音音节：**{len(rows)}**；总 token：**{tot}**",
     f"- 精确命中 MFA 词典：**{by_src_tokens['exact']}** ({100*by_src_tokens['exact']/tot:.2f}%)",
     f"- base 回退（换声调）：**{by_src_tokens['base_fallback']}** ({100*by_src_tokens['base_fallback']/tot:.2f}%)",
     f"- 无法生成：**{by_src_tokens['missing']}** ({100*by_src_tokens['missing']/tot:.2f}%)",
     f"- 音素不在声学模型：**{len(invalid)}** 个音节", "",
     "## 关键读音", "", "| pinyin | IPA |", "|---|---|"]
for s, ipa in summary["examples"].items():
    R.append(f"| {s} | {ipa or '(missing)'} |")
R += ["", "## 无法生成 / 需人工的 Top", ""]
R += [f"- `{x}`" for x in summary["top_missing"][:30]] or ["- 无"]
R += ["", "## 产物", "",
      "- `data/mfa/pinyin_lexicon/corpus_pinyin_ipa.dict`（全量拼音→IPA）",
      "- `data/mfa/pinyin_lexicon/coverage.csv` / `coverage_summary.json`",
      "", "说明：IPA 由 MFA 词典的标准读音 + 声调替换/声母一致性生成；非标准音节的音素已尽量落在声学模型音素集内。"]
io.open(os.path.join(OUT, "coverage_report.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")
print(json.dumps(summary, ensure_ascii=False, indent=2)[:2500])
