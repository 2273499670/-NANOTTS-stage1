import io, os, json, re, csv, sys
from collections import Counter
sys.path.insert(0, os.path.join(r"C:\Users\61522\RiderProjects\NANO_TTS", "data", "mfa", "m4_p1", "baseline", "scripts"))
from pinyin_ipa import INITIAL_IPA, build as build_variants, base as py_base, split_initial, replace_tone, syl_tone

ROOT = r"C:\Users\61522\RiderProjects\NANO_TTS"
M4 = os.path.join(ROOT, "data", "mfa", "m4_p1", "lexicon")
SRC_LEX = os.path.join(ROOT, "data", "mfa", "pinyin_lexicon", "corpus_pinyin_ipa.dict")
SRC_COV = os.path.join(ROOT, "data", "mfa", "pinyin_lexicon", "coverage.csv")
OFF = os.path.join(M4, "mandarin_pinyin.dict")
AC = os.path.join(ROOT, "data", "mfa", "m3_final_validation", "acoustic_phone_inventory.json")
CHAO = set("˥˦˧˨˩")
def strip_chao(p): return "".join(c for c in p if c not in CHAO)
MANUAL = {"pou1": ["pʰ", "ow˥"], "shei3": ["ʂ", "ej˨˩˦"]}

ac_phones = set(json.load(io.open(AC, encoding="utf-8"))["phones"]) | {"sil", "spn"}
MP = json.load(io.open(os.path.join(ROOT, "data", "mfa", "m3_analysis", "phoneme_mapping.json"), encoding="utf-8"))
ALLOPH = {k: set(p for t in v for p in t["value"]) for k, v in MP["initials"].items()}

def norm(s): return s.replace("ü", "v").replace("u:", "v").lower()
def base(s): return re.sub(r"\d$", "", s)
def tone_digit(s):
    m = re.search(r"(\d)$", s); return m.group(1) if m else "5"
def ipa_tone(ipa):
    t = "".join(c for c in "".join(ipa) if c in CHAO)
    return {"˥": "1", "˧˥": "2", "˨˩˦": "3", "˥˩": "4"}.get(t, "5")

# our lexicon
our = {}
with io.open(SRC_LEX, encoding="utf-8") as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        if len(p) >= 2: our[p[0]] = p[-1].split()
for k, v in MANUAL.items(): our[k] = v
src = {}
for r in csv.DictReader(io.open(SRC_COV, encoding="utf-8-sig")):
    src[r["syllable"]] = r["source"]
for k in MANUAL: src[k] = "manual"

# validate/fix initial consistency against the learned allophone sets
_syl_map, _variants = build_variants(os.path.join(ROOT, "data", "mfa", "mandarin_china_mfa.dict"))
APICAL = {"r", "zh", "ch", "sh", "z", "c", "s"}
fixed = {}
for syl, ipa in list(our.items()):
    if syl in MANUAL or not ipa:
        continue
    ini, _ = split_initial(syl)
    if ini not in INITIAL_IPA:
        continue
    apical = ini in APICAL and py_base(syl).endswith("i") and strip_chao(ipa[0]) in ("ʐ̩", "z̩")
    if ipa[0] in ALLOPH[ini] or apical:
        continue
    b = py_base(syl); t = syl_tone(syl)
    cands = [(ph, n) for ph, n in _variants.get(b, {}).items() if ph and ph[0] in ALLOPH[ini]]
    cands.sort(key=lambda x: -x[1])
    for ph, _ in cands:
        rep = replace_tone(list(ph), t)
        if rep:
            fixed[syl] = {"old": " ".join(ipa), "new": " ".join(rep)}
            our[syl] = rep
            src[syl] = "corrected_initial"
            break

# official pinyin G2P units
off = {}
with io.open(OFF, encoding="utf-8", errors="ignore") as f:
    for line in f:
        p = line.split()
        if p: off[p[0]] = p[1:]

# corpus tokens
cnt = Counter()
for sub in ("train", "test"):
    path = os.path.join(ROOT, "data", "raw", sub, "content.txt")
    if not os.path.exists(path): continue
    with io.open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2: continue
            toks = parts[1].split()
            for i in range(0, len(toks) - 1, 2):
                w, py = toks[i], toks[i + 1]
                if w and all("\u4e00" <= c <= "\u9fff" for c in w):
                    cnt[norm(py)] += 1

rows = []
for syl, n in cnt.most_common():
    ipa = our.get(syl)
    units = off.get(syl)
    t = tone_digit(syl)
    issues = []
    if not ipa:
        issues.append("missing_ours")
    if not units:
        issues.append("missing_official")
    if ipa:
        if ipa_tone(ipa) != (t if t != "5" else "5"):
            issues.append("tone_mismatch")
        if any(p not in ac_phones for p in ipa):
            issues.append("invalid_phones")
        ini, _ = "", ""
        # compare initial only when official first unit is a known initial
        if units and units[0] in ALLOPH:
            apical = units[0] in APICAL and base(syl).endswith("i") and ipa and strip_chao(ipa[0]) in ("ʐ̩", "z̩")
            if (not ipa or ipa[0] not in ALLOPH[units[0]]) and not apical:
                issues.append("initial_mismatch")
    status = "manual_added" if syl in MANUAL else ("match" if not issues else ";".join(issues))
    rows.append({
        "token": syl, "count": n, "tone": t,
        "official_units": " ".join(units) if units else "",
        "our_ipa": " ".join(ipa) if ipa else "",
        "our_source": src.get(syl, "manual" if syl in MANUAL else "unknown"),
        "tone_ok": "" if not ipa else ("Y" if ipa_tone(ipa) == t or (t == "5" and ipa_tone(ipa) == "5") else "N"),
        "phones_valid": "" if not ipa else ("Y" if all(p in ac_phones for p in ipa) else "N"),
        "status": status,
    })

# write patched lexicon (all corpus tokens with IPA)
with io.open(os.path.join(M4, "corpus_pinyin_ipa.dict"), "w", encoding="utf-8") as f:
    for r in rows:
        if r["our_ipa"]:
            f.write(r["token"] + "\t" + r["our_ipa"] + "\n")
with io.open(os.path.join(M4, "official_vs_ours.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
oov = [r for r in rows if not r["our_ipa"]]
with io.open(os.path.join(M4, "oov.csv"), "w", encoding="utf-8-sig", newline="") as f:
    if oov:
        w = csv.DictWriter(f, fieldnames=["token", "count", "official_units"]); w.writeheader()
        for r in oov: w.writerow({"token": r["token"], "count": r["count"], "official_units": r["official_units"]})

by_status = Counter(r["status"] for r in rows)
invalid = [r for r in rows if "invalid_phones" in r["status"]]
tone_bad = [r for r in rows if "tone_mismatch" in r["status"]]
init_bad = [r for r in rows if "initial_mismatch" in r["status"]]
off_missing = [r for r in rows if r["status"] == "missing_official" or "missing_official" in r["status"]]
summary = {
    "distinct_tokens": len(rows), "total_occurrences": sum(cnt.values()),
    "by_status": dict(by_status), "oov_count": len(oov),
    "invalid_phone_tokens": len(invalid), "tone_mismatch_tokens": len(tone_bad),
    "initial_mismatch_tokens": len(init_bad),     "official_missing_tokens": len(off_missing),
    "fixed_initial_tokens": len(fixed),
    "fixed_initial_examples": fixed,
    "pou1": next((r for r in rows if r["token"] == "pou1"), None),
    "shei3": next((r for r in rows if r["token"] == "shei3"), None),
    "top_issues": [r for r in rows if r["status"] not in ("match", "manual_added")][:40],
}
json.dump(summary, io.open(os.path.join(M4, "lexicon_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

R = ["# M4-P1 Lexicon & Phone Validation", "",
     "Three-way check: official Mandarin pinyin G2P (`mandarin_pinyin.dict`) vs our pinyin->IPA vs MFA v3 phone set.", "",
     f"- distinct corpus pinyin tokens: **{len(rows)}**; total occurrences: **{sum(cnt.values())}**",
     f"- status: {dict(by_status)}",
     f"- OOV / missing IPA: **{len(oov)}** (never dropped; listed in `oov.csv`)",
     f"- invalid phones (not in MFA v3 142-phone set): **{len(invalid)}**",
     f"- tone mismatches vs token tone: **{len(tone_bad)}**",
     f"- initial mismatches vs official pinyin units: **{len(init_bad)}**",
     f"- official dictionary missing token: **{len(off_missing)}**",
     f"- corrected by initial-allophone validation: **{len(fixed)}**", "",
     "## pou1 / shei3", ""]
for k in ("pou1", "shei3"):
    r = summary[k]
    R.append(f"- `{k}`: official `{r['official_units']}`; our IPA `{r['our_ipa']}`; status **{r['status']}**")
R += ["", "## Top inconsistencies", ""]
for r in summary["top_issues"][:30]:
    R.append(f"- `{r['token']}` (n={r['count']}): official `{r['official_units']}`; ours `{r['our_ipa']}`; {r['status']}")
R += ["", "## Notes", "",
      "- `pou1`: official `p ou1` -> `pʰ ow˥` (manual, tone 1).",
      "- `shei3`: official `sh ei3` -> `ʂ ej˨˩˦` (manual, tone 3).",
      "- Manual additions are marked `manual_added`; original corpus pinyin is preserved.",
      "- `tone_mismatch` compares our IPA Chao tone to the corpus token tone; a neutral tone is treated as tone 5.",
      "- Full per-token comparison: `official_vs_ours.csv`."]
io.open(os.path.join(M4, "lexicon_report.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")

# phone set check
ps = {"acoustic_phone_count": len(ac_phones), "invalid_tokens": len(invalid),
      "examples": [{"token": r["token"], "ipa": r["our_ipa"]} for r in invalid[:20]]}
json.dump(ps, io.open(os.path.join(M4, "phone_set_check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps(summary, ensure_ascii=False, indent=2)[:2500])
