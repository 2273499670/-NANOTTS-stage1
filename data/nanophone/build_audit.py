import io, os, json, csv, re, sys
from collections import Counter, defaultdict
from pypinyin import lazy_pinyin, Style

WT = r"C:\Users\61522\RiderProjects\NANOTTS_preflight"
OUT = os.path.join(WT, "data", "nanophone")
MAN = os.path.join(WT, "data", "manifest_corpus_pinyin.jsonl")
SPK = os.path.join(WT, "data", "raw", "spk-info.txt")
LEX = os.path.join(WT, "data", "mfa", "m4_p1", "lexicon", "corpus_pinyin_ipa.dict")
LEXCSV = os.path.join(WT, "data", "mfa", "m4_p1", "lexicon", "official_vs_ours.csv")
LEXSUM = os.path.join(WT, "data", "mfa", "m4_p1", "lexicon", "lexicon_summary.json")
os.makedirs(OUT, exist_ok=True)

def load_jsonl(p):
    with io.open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

def is_cjk(ch):
    return "\u4e00" <= ch <= "\u9fff"

def base_syllable(tok):
    return re.sub(r"\d$", "", tok)

def tone_digit(tok):
    m = re.search(r"(\d)$", tok)
    return m.group(1) if m else "5"

def is_erhua(tok):
    b = base_syllable(tok)
    return b.endswith("r") and b != "er"

# MOFA lexicon metadata
lex = {}
with io.open(LEX, encoding="utf-8") as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        if len(p) >= 2:
            lex[p[0]] = p[-1].split()
lex_status = {}
with io.open(LEXCSV, encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        lex_status[row["token"]] = row
lexsum = json.load(io.open(LEXSUM, encoding="utf-8"))
manual_tokens = {"pou1", "shei3"}
corrected_tokens = set(lexsum.get("fixed_initial_examples", {}).keys())
missing_official = {t for t, r in lex_status.items() if r.get("status") == "missing_official"}
manual_added = {t for t, r in lex_status.items() if r.get("status") == "manual_added"}

# accent map
accent = {}
with io.open(SPK, encoding="utf-8", errors="ignore") as f:
    for line in f:
        p = line.strip().split("\t")
        if len(p) >= 4:
            accent[p[0]] = p[3].strip()

rows = load_jsonl(MAN)
word_occ = defaultdict(lambda: {"count": 0, "speakers": set(), "accents": Counter(), "ids": []})
char_readings = defaultdict(Counter)
word_readings = defaultdict(lambda: defaultdict(lambda: {"count": 0, "accents": Counter(), "ids": []}))
token_counts = Counter(); token_speakers = defaultdict(set); token_words = defaultdict(Counter)
token_sentences = defaultdict(set)
total_tokens = 0

def std_of(text):
    return tuple(lazy_pinyin(text, style=Style.TONE3, neutral_tone_with_five=True, errors="ignore"))

for r in rows:
    uid = r["id"]; spk = r["speaker"]; ac = accent.get(spk, "unknown")
    text = r.get("text", ""); toks = tuple(r.get("pinyin_tokens") or [])
    if not toks: continue
    total_tokens += len(toks)
    for w in r.get("word_pronunciations") or []:
        wt = w.get("text", ""); seq = tuple(w.get("pinyin_tokens") or [])
        if not wt or not seq: continue
        key = (wt, seq)
        rec = word_occ[key]
        rec["count"] += 1; rec["speakers"].add(spk); rec["accents"][ac] += 1
        if len(rec["ids"]) < 5: rec["ids"].append(uid)
        if len(wt) == len(seq):
            for ch, tok in zip(wt, seq):
                if is_cjk(ch): char_readings[ch][tok] += 1
        wr = word_readings[wt][seq]
        wr["count"] += 1; wr["accents"][ac] += 1
        if len(wr["ids"]) < 3: wr["ids"].append(uid)
    for tok in toks:
        token_counts[tok] += 1; token_speakers[tok].add(spk); token_words[tok][text] += 1
        token_sentences[tok].add(uid)

# word-level audit
word_rows = []
source_priority = ["manual_override", "corrected_initial", "erhua_rule",
                   "missing_official", "speaker_variant_candidate", "corpus_variant", "standard"]
for (wt, seq), rec in word_occ.items():
    std = std_of(wt)
    diff = seq != std
    reasons = []
    if any(t in manual_tokens for t in seq): reasons.append("manual_override")
    if any(t in corrected_tokens for t in seq): reasons.append("corrected_initial")
    if any(is_erhua(t) and t in missing_official for t in seq): reasons.append("erhua_rule")
    if any(t in missing_official for t in seq): reasons.append("missing_official")
    if any(t.endswith("5") for t in seq): reasons.append("neutral")
    if any(is_erhua(t) for t in seq): reasons.append("erhua")
    south = rec["accents"].get("south", 0)
    south_share = south / rec["count"] if rec["count"] else 0
    if diff:
        if south_share >= 0.5 and south > 0:
            reasons.append("speaker_variant_candidate")
        else:
            reasons.append("corpus_variant")
    if not reasons: reasons.append("standard")
    source = next((s for s in source_priority if s in reasons), "standard")
    mfa_ipa = " ".join(p for t in seq for p in lex.get(t, []))
    need = bool(diff or any(x in reasons for x in
                ("manual_override", "corrected_initial", "erhua_rule", "missing_official", "speaker_variant_candidate")))
    word_rows.append({
        "word": wt, "corpus_pinyin": " ".join(seq), "standard_pypinyin": " ".join(std),
        "mfa_ipa": mfa_ipa, "count": rec["count"], "speaker_count": len(rec["speakers"]),
        "accents": ",".join(f"{k}:{v}" for k, v in rec["accents"].most_common()),
        "south_share": round(south_share, 3),
        "source_class": source, "reasons": ";".join(reasons),
        "needs_review": "Y" if need else "N", "example_ids": ";".join(rec["ids"]),
    })
word_rows.sort(key=lambda r: (-r["count"], r["word"], r["corpus_pinyin"]))

# token-level audit
token_std = defaultdict(Counter)
for r in word_rows:
    for t in r["corpus_pinyin"].split():
        token_std[t][r["standard_pypinyin"]] += r["count"]
token_rows = []
for tok, count in token_counts.items():
    src = "standard"
    if tok in manual_tokens: src = "manual_override"
    elif tok in corrected_tokens: src = "corrected_initial"
    elif is_erhua(tok) and tok in missing_official: src = "erhua_rule"
    elif tok in missing_official: src = "missing_official"
    status = lex_status.get(tok, {}).get("status", "unknown")
    token_rows.append({
        "token": tok, "base": base_syllable(tok), "tone": tone_digit(tok),
        "count": count, "speaker_count": len(token_speakers[tok]),
        "word_examples": ";".join(w for w, _ in token_words[tok].most_common(5)),
        "standard_word_forms": ";".join(s for s, _ in token_std[tok].most_common(5)),
        "mfa_ipa": " ".join(lex.get(tok, [])),
        "lexicon_status": status, "source_class": src,
        "needs_review": "Y" if src != "standard" or tok.endswith("5") else "N",
    })
token_rows.sort(key=lambda r: (-r["count"], r["token"]))

# supplementary tables
erhua = []
for tok, count in token_counts.items():
    if is_erhua(tok):
        erhua.append({"token": tok, "count": count, "mfa_ipa": " ".join(lex.get(tok, [])),
                      "words": ";".join(w for w, _ in token_words[tok].most_common(5))})
neutral = [{"token": t, "count": c, "mfa_ipa": " ".join(lex.get(t, [])),
            "words": ";".join(w for w, _ in token_words[t].most_common(5))}
           for t, c in token_counts.items() if t.endswith("5")]
poly_chars = []
for ch, readings in char_readings.items():
    if len(readings) > 1:
        poly_chars.append({"char": ch, "reading_count": len(readings),
                           "readings": ";".join(f"{t}:{c}" for t, c in readings.most_common())})
poly_words = []
for wt, readings in word_readings.items():
    if len(readings) > 1:
        poly_words.append({"word": wt, "reading_count": len(readings),
                           "readings": ";".join(f"{' '.join(seq)}:{r['count']}" for seq, r in
                                                sorted(readings.items(), key=lambda kv: -kv[1]["count"]))})
speaker_candidates = [r for r in word_rows if r["source_class"] == "speaker_variant_candidate"]
gaps = []
for tok, r in lex_status.items():
    if r.get("status") in ("missing_official", "manual_added") or tok in corrected_tokens:
        gaps.append({"token": tok, "count": token_counts.get(tok, 0), "status": r.get("status"),
                     "our_source": r.get("our_source"), "mfa_ipa": r.get("our_ipa", " ".join(lex.get(tok, [])))})

def write_csv(name, rows, fields):
    with io.open(os.path.join(OUT, name), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
        for r in rows: w.writerow({k: r.get(k) for k in fields})

write_csv("pronunciation_audit.csv", word_rows,
          ["word", "corpus_pinyin", "standard_pypinyin", "mfa_ipa", "count", "speaker_count",
           "accents", "south_share", "source_class", "reasons", "needs_review", "example_ids"])
write_csv("pronunciation_audit_tokens.csv", token_rows,
          ["token", "base", "tone", "count", "speaker_count", "word_examples", "standard_word_forms", "mfa_ipa",
           "lexicon_status", "source_class", "needs_review"])
write_csv("erhua_tokens.csv", erhua, ["token", "count", "mfa_ipa", "words"])
write_csv("neutral_tokens.csv", neutral, ["token", "count", "mfa_ipa", "words"])
write_csv("polyphonic_chars.csv", poly_chars, ["char", "reading_count", "readings"])
write_csv("multi_reading_words.csv", poly_words, ["word", "reading_count", "readings"])
write_csv("speaker_variant_candidates.csv", speaker_candidates,
          ["word", "corpus_pinyin", "standard_pypinyin", "count", "accents", "south_share", "mfa_ipa", "example_ids"])
write_csv("mfa_lexicon_gaps.csv", gaps, ["token", "count", "status", "our_source", "mfa_ipa"])

diff_rows = [r for r in word_rows if r["corpus_pinyin"] != r["standard_pypinyin"]]
diff_occ = sum(r["count"] for r in diff_rows)
summary = {
    "utterances": len(rows), "speakers": len({r["speaker"] for r in rows}),
    "corpus_token_occurrences": total_tokens, "corpus_unique_tokens": len(token_counts),
    "unique_words": len(word_readings), "unique_word_pronunciations": len(word_rows),
    "word_pronunciation_diff_rows": len(diff_rows), "word_diff_occurrences": diff_occ,
    "word_diff_rate": round(diff_occ / sum(r["count"] for r in word_rows), 4) if word_rows else 0,
    "erhua_tokens": len(erhua), "erhua_occurrences": sum(r["count"] for r in erhua),
    "neutral_tokens": len(neutral), "neutral_occurrences": sum(r["count"] for r in neutral),
    "polyphonic_chars": len(poly_chars), "multi_reading_words": len(poly_words),
    "speaker_variant_candidate_rows": len(speaker_candidates),
    "speaker_variant_candidate_occurrences": sum(r["count"] for r in speaker_candidates),
    "mfa_lexicon_gaps": len(gaps), "official_missing_tokens": len(missing_official),
    "manual_tokens": sorted(manual_tokens), "corrected_tokens": sorted(corrected_tokens),
    "needs_review_rows": sum(1 for r in word_rows if r["needs_review"] == "Y"),
    "source_class_counts": dict(Counter(r["source_class"] for r in word_rows)),
    "top_diff": diff_rows[:25],
    "top_speaker_variants": sorted(speaker_candidates, key=lambda r: -r["count"])[:20],
    "top_polyphonic_chars": sorted(poly_chars, key=lambda r: -r["reading_count"])[:20],
}
json.dump(summary, io.open(os.path.join(OUT, "pronunciation_audit_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

M = ["# AISHELL-3 Pronunciation Audit (NanoPhone v1 input)", "",
     f"- utterances: **{summary['utterances']}**; speakers: **{summary['speakers']}**",
     f"- corpus token occurrences: **{total_tokens}**; unique tokens: **{len(token_counts)}**",
     f"- unique word pronunciations: **{len(word_rows)}**; unique words: **{len(word_readings)}**",
     f"- word pronunciation differences (corpus vs standard pypinyin): **{len(diff_rows)}** rows / **{diff_occ}** occurrences (**{summary['word_diff_rate']*100:.2f}%**)",
     f"- erhua tokens: **{len(erhua)}** / **{sum(r['count'] for r in erhua)}** occurrences",
     f"- neutral-tone tokens: **{len(neutral)}** / **{sum(r['count'] for r in neutral)}** occurrences",
     f"- polyphonic characters: **{len(poly_chars)}**; multi-reading words: **{len(poly_words)}**",
     f"- speaker-variant candidates: **{len(speaker_candidates)}** rows / **{sum(r['count'] for r in speaker_candidates)}** occurrences",
     f"- MFA lexicon gaps/manual/corrected: **{len(gaps)}** tokens (official missing {len(missing_official)}, manual {len(manual_tokens)}, corrected {len(corrected_tokens)})",
     f"- rows marked for review: **{summary['needs_review_rows']}**", "",
     "Tables: `pronunciation_audit.csv` (word level), `pronunciation_audit_tokens.csv` (token level), `erhua_tokens.csv`, `neutral_tokens.csv`, `polyphonic_chars.csv`, `multi_reading_words.csv`, `speaker_variant_candidates.csv`, `mfa_lexicon_gaps.csv`.", "",
     "## Top corpus-vs-standard differences", "",
     "| word | corpus | standard | count | source | south share |", "|---|---|---|---|---|---|"]
for r in diff_rows[:25]:
    M.append(f"| {r['word']} | {r['corpus_pinyin']} | {r['standard_pypinyin']} | {r['count']} | {r['source_class']} | {r['south_share']} |")
M += ["", "## Notes", "",
      "- `standard_pypinyin` uses pypinyin TONE3 with neutral tone 5; it is a reference, not ground truth.",
      "- Corpus pronunciation is AISHELL-3 content.txt actual word-level annotation.",
      "- `speaker_variant_candidate` is heuristic: corpus != standard and ≥50% occurrences from south-accent speakers.",
      "- Erhua detection uses a token base ending in `r` (e.g. `wanr2`, `kuair4`), not the character 儿 alone.",
      "- No corpus special reading is promoted into the standard dictionary; source labels are preserved.",
      "- MFA IPA is from the generated corpus-pinyin IPA lexicon, not from a character dictionary."]
io.open(os.path.join(OUT, "pronunciation_audit_report.md"), "w", encoding="utf-8").write("\n".join(M) + "\n")

print(json.dumps({k: summary[k] for k in ["utterances","speakers","corpus_token_occurrences","corpus_unique_tokens","unique_words","word_pronunciation_diff_rows","word_diff_occurrences","word_diff_rate","erhua_tokens","neutral_tokens","polyphonic_chars","multi_reading_words","speaker_variant_candidate_rows","mfa_lexicon_gaps","needs_review_rows","source_class_counts"]}, ensure_ascii=False, indent=2))
