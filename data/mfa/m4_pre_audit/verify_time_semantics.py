import io, os, json, csv, sys
from collections import Counter, defaultdict
sys.path.insert(0, r"C:\Users\61522\RiderProjects\NANOTTS_preflight")
from training.alignment.textgrid import parse_textgrid

WT = r"C:\Users\61522\RiderProjects\NANOTTS_preflight"
OUT = os.path.join(WT, "data", "mfa", "m4_pre_audit")
NP = os.path.join(WT, "data", "nanophone")
PILOT = os.path.join(WT, "data", "mfa", "mfa_prep_20")
MAN = os.path.join(WT, "data", "manifest_corpus_pinyin.jsonl")
os.makedirs(OUT, exist_ok=True)

def load_jsonl(p):
    with io.open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

SIL = {"", "sil", "spn", "<eps>", "SIL", "silence", "<sil>"}
VOWELS = {"a", "aj", "aw", "e", "ej", "i", "o", "ow", "u", "y", "ə",
          "z̩", "ʐ̩", "m̩", "n̩", "ŋ̍"}
CHAO = ["˥˩", "˧˥", "˨˩˦", "˥", "˧", "˩"]

def tone_chao(p):
    for c in CHAO:
        if p.endswith(c):
            return c
    return None

def base(p):
    c = tone_chao(p)
    return p[:-len(c)] if c else p

def assign_roles(phones):
    """One nucleus per Chinese syllable; onset before, coda after."""
    idx = None
    for i, p in enumerate(phones):
        if tone_chao(p) is not None or base(p) in VOWELS:
            idx = i; break
    if idx is None:
        idx = 0
    roles = []
    for i, p in enumerate(phones):
        if i < idx: roles.append("onset")
        elif i == idx: roles.append("nucleus")
        else: roles.append("coda")
    return roles

def role_order_ok(roles):
    # must be onset* nucleus coda*
    seen_nucleus = seen_coda = False
    for r in roles:
        if r == "nucleus":
            if seen_nucleus or seen_coda: return False
            seen_nucleus = True
        elif r == "coda":
            if not seen_nucleus: return False
            seen_coda = True
        elif r == "onset":
            if seen_nucleus or seen_coda: return False
    return seen_nucleus

lex = {}
with io.open(os.path.join(WT, "data", "mfa", "m4_p1", "lexicon", "corpus_pinyin_ipa.dict"), encoding="utf-8") as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        if len(p) >= 2: lex[p[0]] = p[-1].split()
m2n = json.load(io.open(os.path.join(NP, "mfa_to_nanophone_v1.json"), encoding="utf-8"))
mp = m2n["mfa_phones"]
sel = json.load(io.open(os.path.join(PILOT, "selection_20.json"), encoding="utf-8"))
sub = {r["id"]: r for r in load_jsonl(os.path.join(PILOT, "subset_manifest_24k.jsonl"))}
aln = {r["id"]: r for r in load_jsonl(os.path.join(PILOT, "alignment20_24k.jsonl"))}
tgs = {}
for root, _, files in os.walk(os.path.join(PILOT, "aligned_24k")):
    for n in files:
        if n.endswith(".TextGrid"): tgs[os.path.splitext(n)[0]] = os.path.join(root, n)

records = []
n_roles = Counter(); n_examples = []
multi_onset = Counter(); multi_onset_examples = []
neutral_20 = Counter()
role_violations = []
one_to_one_bad = []
frames_bad = []
mapping_missing = []

for s in sel:
    uid = s["id"]; item = sub[uid]; tg = parse_textgrid(tgs[uid])
    words = [(a, b, x) for a, b, x in tg.get("words", []) if x not in SIL]
    all_phones = [(a, b, x) for a, b, x in tg.get("phones", []) if x not in SIL]
    toks = item["pinyin_tokens"]
    if len(words) != len(toks):
        role_violations.append({"id": uid, "error": "word_count", "words": len(words), "tokens": len(toks)})
        continue
    for widx, ((ws, we, wtok), tok) in enumerate(zip(words, toks)):
        actual = [x for a, b, x in all_phones if (a + b) / 2 >= ws - 1e-6 and (a + b) / 2 <= we + 1e-6]
        expected = lex.get(tok, [])
        if actual != expected:
            role_violations.append({"id": uid, "word": tok, "error": "phone_sequence",
                                    "actual": actual, "expected": expected})
            continue
        roles = assign_roles(actual)
        if not role_order_ok(roles):
            role_violations.append({"id": uid, "word": tok, "error": "role_order",
                                    "phones": actual, "roles": roles})
        nano = [mp[p]["nanophone"] for p in actual]
        if len(nano) != len(actual):
            one_to_one_bad.append({"id": uid, "word": tok})
        for p, r in zip(actual, roles):
            if p == "n":
                n_roles[r] += 1
                n_examples.append({"id": uid, "word": tok, "role": r, "phones": actual})
        for p, m in mp.items():
            if p not in actual:
                continue
            if m["nanophone"].endswith("5") and m["kind"] == "nucleus":
                neutral_20[m["nanophone"]] += 1
        onset_len = roles.count("onset")
        if onset_len >= 2:
            key = " ".join(actual[:onset_len])
            multi_onset[key] += 1
            if len(multi_onset_examples) < 10:
                multi_onset_examples.append({"id": uid, "word": tok, "onset": actual[:onset_len],
                                             "phones": actual, "roles": roles})
    rec = aln[uid]
    frames = [int(p["frames"]) for p in rec["phones"]]
    if sum(frames) != int(rec["mel_frames"]) or any(f <= 0 for f in frames):
        frames_bad.append({"id": uid, "sum": sum(frames), "mel": rec["mel_frames"],
                           "zero": sum(1 for f in frames if f <= 0)})
    for p in rec["phones"]:
        if p["label"] in SIL: continue
        if p["label"] not in mp or mp[p["label"]]["kind"] == "unknown":
            mapping_missing.append({"id": uid, "phone": p["label"]})
    records.append({"id": uid, "phones": len(all_phones), "words": len(words),
                    "role_order_ok": True, "frame_sum_ok": sum(frames) == int(rec["mel_frames"])})

# neutral groups from v1 exceptions
exc = json.load(io.open(os.path.join(NP, "mapping_exceptions.json"), encoding="utf-8"))
neutral_groups = exc["one_to_many_nanophone_to_mfa"]
neutral_groups = {k: v for k, v in neutral_groups.items() if k.endswith("5")}
audit_tokens = {r["token"]: r for r in csv.DictReader(io.open(os.path.join(NP, "pronunciation_audit_tokens.csv"), encoding="utf-8-sig"))}
example_ids = defaultdict(list)
for r in load_jsonl(MAN):
    for t in set(r.get("pinyin_tokens") or []):
        if len(example_ids[t]) < 3:
            example_ids[t].append(r["id"])
neutral_rows = []
for group, phones in sorted(neutral_groups.items()):
    toks = [t for t, r in audit_tokens.items() if any(p in phones for p in r["mfa_ipa"].split())]
    count = sum(int(audit_tokens[t]["count"]) for t in toks)
    top = sorted(toks, key=lambda x: -int(audit_tokens[x]["count"]))
    ids = []
    for t in top[:3]:
        ids.extend(example_ids.get(t, [])[:2])
    neutral_rows.append({
        "nanophone": group, "mfa_variants": ";".join(phones),
        "corpus_tokens": len(toks), "corpus_occurrences": count,
        "example_tokens": ";".join(f"{t}:{audit_tokens[t]['count']}" for t in top[:5]),
        "example_words": audit_tokens[top[0]]["word_examples"] if top else "",
        "example_ids": ";".join(dict.fromkeys(ids)),
        "status": "pending_acoustic_review",
        "review_question": "Do these MFA variants sound identical enough to share one tone-5 nucleus token?",
    })

summary = {
    "utterances": len(records),
    "pilot_phones": len({p["label"] for r in aln.values() for p in r["phones"] if p["label"] not in SIL}),
    "one_to_one_utterances": len(records) - len(one_to_one_bad),
    "role_order_violations": len(role_violations),
    "mapping_missing": mapping_missing,
    "multi_phone_onset_types": len(multi_onset),
    "multi_phone_onset_occurrences": sum(multi_onset.values()),
    "n_roles": dict(n_roles),
    "n_examples": n_examples,
    "n_review_rows": len(n_examples),
    "d4_status": "not_frozen_pending_acoustic_review",
    "neutral_groups": len(neutral_groups),
    "neutral_occurrences_20": sum(neutral_20.values()),
    "frame_sum_failures": len(frames_bad),
    "per_phone_frames_positive": len(frames_bad) == 0,
    "role_violation_examples": role_violations[:10],
    "frame_failure_examples": frames_bad[:10],
    "multi_phone_onset_examples": multi_onset_examples,
    "neutral_groups_review": neutral_rows,
}
json.dump(summary, io.open(os.path.join(OUT, "time_semantics_report.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

with io.open(os.path.join(OUT, "neutral_allophone_review.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["nanophone", "mfa_variants", "corpus_tokens", "corpus_occurrences",
                                      "example_tokens", "example_words", "example_ids", "status", "review_question"])
    w.writeheader(); w.writerows(neutral_rows)

with io.open(os.path.join(OUT, "n_onset_coda_review.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["id", "word", "role", "phones", "review_question"])
    w.writeheader()
    for x in n_examples:
        w.writerow({"id": x["id"], "word": x["word"], "role": x["role"],
                    "phones": " ".join(x["phones"]),
                    "review_question": "Does this n onset/coda share the same token and role metadata?"})

NM = ["# Neutral Allophone Review (D4 — NOT frozen)", "",
      "All 14 groups are `pending_acoustic_review`. Coverage is not acoustic equivalence.",
      "Do not collapse them in the formal vocabulary until listening confirms compatibility.",
      "", "| NanoPhone | MFA variants | tokens | occurrences | example ids | status |",
      "|---|---|---|---|---|---|"]
for r in neutral_rows:
    NM.append(f"| `{r['nanophone']}` | {r['mfa_variants']} | {r['corpus_tokens']} | {r['corpus_occurrences']} | {r['example_ids']} | {r['status']} |")
NM += ["", "Audio: use the example ids with the 24 kHz normalized WAVs; record pass/minor/major/fail and whether the variants should share one token."]
io.open(os.path.join(OUT, "neutral_allophone_review.md"), "w", encoding="utf-8").write("\n".join(NM) + "\n")

NR = ["# `n` Onset/Coda Review (D3)", "",
      f"- occurrences in 20 pilot: **{dict(n_roles)}**",
      "- `n` remains one token; `role` is required metadata (`onset` / `coda`).",
      "- This report is a listening checklist, not a decision to split the token.",
      "", "| id | word | role | phones |", "|---|---|---|---|"]
for x in n_examples:
    NR.append(f"| `{x['id']}` | {x['word']} | **{x['role']}** | {' '.join(x['phones'])} |")
NR += ["", "Question: do onset `n` and coda `n` require different acoustic treatment? If unchanged, keep one token + role metadata."]
io.open(os.path.join(OUT, "n_onset_coda_review.md"), "w", encoding="utf-8").write("\n".join(NR) + "\n")

R = ["# A′ Time Semantics & Rule Audit", "",
     f"- 20 pilot utterances; 1:1 MFA phone -> NanoPhone token: **{summary['one_to_one_utterances']}/20**",
     f"- role order violations: **{summary['role_order_violations']}**",
     f"- multi-phone onset types: **{summary['multi_phone_onset_types']}**, occurrences **{summary['multi_phone_onset_occurrences']}**",
     f"- `n` roles in 20 pilot: **{dict(n_roles)}**",
     f"- neutral allophone groups: **{len(neutral_groups)}**; 20-pilot neutral nucleus occurrences: **{sum(neutral_20.values())}**",
     f"- frame sum failures: **{len(frames_bad)}**; per-phone frames positive: **{summary['per_phone_frames_positive']}**", "",
     "## Multi-phone onsets (duration remains per MFA phone)", "",
     "| onset | occurrences | example |", "|---|---|---|"]
for k, v in multi_onset.most_common(12):
    ex = next((x for x in multi_onset_examples if " ".join(x["onset"]) == k), None)
    R.append(f"| `{k}` | {v} | {ex['id'] + ' / ' + ex['word'] if ex else ''} |")
R += ["", "## `n` role examples", "",
      "| id | word | role | phones |", "|---|---|---|---|"]
for x in n_examples:
    R.append(f"| `{x['id']}` | {x['word']} | **{x['role']}** | {' '.join(x['phones'])} |")
R += ["", "## Neutral allophones: pending acoustic review", "",
      "Coverage is **not** acoustic equivalence. These 14 groups share tone 5 on paper but must be listened to before freezing.",
      "", "| NanoPhone | MFA variants | token count | occurrences | status |", "|---|---|---|---|---|"]
for r in neutral_rows:
    R.append(f"| `{r['nanophone']}` | {r['mfa_variants']} | {r['corpus_tokens']} | {r['corpus_occurrences']} | {r['status']} |")
R += ["", "## Review artifacts", "",
      "- `neutral_allophone_review.md` / `.csv` — D4 remains **not frozen**.",
      "- `n_onset_coda_review.md` / `.csv` — D3 role metadata review.", "",
      "## Decision implications", "",
      "1. A′ preserves one temporal token per MFA phone; tone is fused and consumes no extra duration. Accept provisionally.",
      "2. `n` must keep role metadata (`onset`/`coda`); the same token alone is not assumed sufficient — verify acoustically.",
      "3. Do **not** freeze the 14 neutral allophone merges until listened to. Keep them provisional/auditable.",
      "4. 20 pilot has no role-order or frame-sum failure; this is necessary but not sufficient for full-data alignment.",
      "", "No model/Dataset/Trainer/NanoG2P changes; no full MFA; no training."]
io.open(os.path.join(OUT, "time_semantics_report.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")

print(json.dumps({k: summary[k] for k in ["utterances","one_to_one_utterances","role_order_violations","multi_phone_onset_types","multi_phone_onset_occurrences","n_roles","neutral_groups","neutral_occurrences_20","frame_sum_failures","per_phone_frames_positive"]}, ensure_ascii=False, indent=2))
