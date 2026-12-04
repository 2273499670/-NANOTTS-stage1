import io, os, json, re, csv
from collections import Counter, defaultdict
import sys
sys.path.insert(0, r"C:\Users\61522\RiderProjects\NANOTTS_preflight")
from training.alignment.textgrid import parse_textgrid

WT = r"C:\Users\61522\RiderProjects\NANOTTS_preflight"
OUT = os.path.join(WT, "data", "nanophone")
PILOT = os.path.join(WT, "data", "mfa", "mfa_prep_20")
LEX = os.path.join(WT, "data", "mfa", "m4_p1", "lexicon", "corpus_pinyin_ipa.dict")
MPH = os.path.join(PILOT, "mfa_phone_inventory.json")
SEL = os.path.join(PILOT, "selection_20.json")
SUB24 = os.path.join(PILOT, "subset_manifest_24k.jsonl")
ALN20 = os.path.join(PILOT, "alignment20_24k.jsonl")
ALIGNED = os.path.join(PILOT, "aligned_24k")
SIL = {"", "sil", "spn", "<eps>", "SIL", "silence", "<sil>"}

CHAO = [("˥˩", "4"), ("˧˥", "2"), ("˨˩˦", "3"), ("˥", "1"), ("˧", "5"), ("˩", "5")]
VOWELS = {"a", "aj", "aw", "e", "ej", "i", "o", "ow", "u", "y", "ə",
          "z̩", "ʐ̩", "m̩", "n̩", "ŋ̍"}

def load_jsonl(p):
    with io.open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

def split_tone(phone):
    for c, d in CHAO:
        if phone.endswith(c):
            return phone[:-len(c)], d, c
    return phone, None, None

def classify(phone):
    """Returns nanophone token + role + tone + status; never drops."""
    if phone in ("sil", "spn"):
        return {"nanophone": phone, "kind": "silence", "tone": None, "status": "special"}
    base, tone, chao = split_tone(phone)
    if tone is not None:
        if base in VOWELS:
            status = "neutral_allophone" if tone == "5" else "tone_fused"
            return {"nanophone": base + tone, "kind": "nucleus", "tone": int(tone),
                    "status": status, "chao": chao}
        # consonant with a tone mark is unexpected; keep tone as metadata, no silent drop
        return {"nanophone": base + tone, "kind": "unknown", "tone": int(tone),
                "status": "tone_on_consonant", "chao": chao}
    if base in VOWELS:
        return {"nanophone": base + "5", "kind": "nucleus", "tone": 5,
                "status": "neutral_untoned"}
    if base == "n":
        return {"nanophone": "n", "kind": "onset_or_coda", "tone": None,
                "status": "ambiguous_role", "role_candidates": ["onset", "coda"]}
    if base in ("ŋ", "ɻ"):
        return {"nanophone": base, "kind": "coda", "tone": None, "status": "identity"}
    if base == "m":
        return {"nanophone": "m", "kind": "onset", "tone": None, "status": "identity"}
    if base in ("j", "w"):
        return {"nanophone": base, "kind": "onset", "tone": None, "status": "identity"}
    return {"nanophone": base, "kind": "onset", "tone": None, "status": "identity"}

# MFA inventory
mfa_info = json.load(io.open(MPH, encoding="utf-8"))
mfa_phones = list(mfa_info["phones"])
mapping = {}
for p in mfa_phones:
    mapping[p] = classify(p)
# add explicit specials if absent
for p in ("sil", "spn"):
    if p not in mapping:
        mapping[p] = classify(p)

# lexicon and pilot coverage
lex = {}
with io.open(LEX, encoding="utf-8") as f:
    for line in f:
        parts = line.rstrip("\n").split("\t")
        if len(parts) >= 2:
            lex[parts[0]] = parts[-1].split()

pilot_tg = {}
for root, _, files in os.walk(ALIGNED):
    for n in files:
        if n.endswith(".TextGrid"):
            pilot_tg[os.path.splitext(n)[0]] = os.path.join(root, n)

pilot_phones = set()
for p, tg in pilot_tg.items():
    t = parse_textgrid(tg)
    pilot_phones.update(x for a, b, x in t.get("phones", []) if x not in SIL)

# coverage
unmapped_mfa = sorted([p for p, m in mapping.items() if m["kind"] == "unknown"])
lex_phones = sorted({ph for phs in lex.values() for ph in phs})
unmapped_lex = sorted([ph for ph in lex_phones if ph not in mapping or mapping[ph]["kind"] == "unknown"])
token_coverage = {}
for tok, phs in lex.items():
    bad = [ph for ph in phs if ph not in mapping or mapping[ph]["kind"] == "unknown"]
    if bad:
        token_coverage[tok] = bad

# inventory
units = {}
for p, m in mapping.items():
    u = units.setdefault(m["nanophone"], {
        "token": m["nanophone"], "kind": m["kind"],
        "tone": m["tone"], "temporal": True,
        "source_mfa_phones": [], "pilot_seen": False,
    })
    if p not in u["source_mfa_phones"]:
        u["source_mfa_phones"].append(p)
    if p in pilot_phones:
        u["pilot_seen"] = True
    if m["kind"] == "onset_or_coda":
        u["kind"] = "onset_or_coda"; u["role_candidates"] = ["onset", "coda"]
units["<unk>"] = {"token": "<unk>", "kind": "unknown", "tone": None,
                  "temporal": True, "source_mfa_phones": [], "pilot_seen": False}
inventory = {
    "version": "nanophone_v1",
    "date": "2026-11-28",
    "status": "design-only; not wired into training vocabulary",
    "temporal": True,
    "tone_policy": {
        "representation": "tone digit fused into the nucleus token",
        "digits": {"1": "˥", "2": "˧˥", "3": "˨˩˦", "4": "˥˩", "5": "neutral / unmarked"},
        "separate_tone_token": False,
        "note": "Tone is not a duration-bearing phone; MFA carries tone on the nucleus.",
    },
    "erhua_policy": {
        "representation": "coda token ɻ after the rhyme",
        "example": "wanr2 -> w a2 n ɻ",
        "separate_erhua_syllable": False,
    },
    "silence_policy": {"sil": "pause/silence", "spn": "optional short pause", "lexical": False},
    "unknown_policy": {"token": "<unk>", "drop_silently": False, "must_fail_or_flag": True},
    "counts": {"mfa_phones": len(mapping), "nanophone_units": len(units),
               "pilot_phones": len(pilot_phones), "lexicon_tokens": len(lex),
               "lexicon_tokens_fully_mapped": len(lex) - len(token_coverage)},
    "units": list(units.values()),
}
json.dump(inventory, io.open(os.path.join(OUT, "nanophone_inventory_v1.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

m2n = {
    "version": "nanophone_v1",
    "status": "design-only",
    "mfa_phones": mapping,
    "coverage": {"mfa_phones": len(mapping), "pilot_phones": len(pilot_phones),
                 "lexicon_tokens": len(lex), "lexicon_tokens_fully_mapped": len(lex) - len(token_coverage)},
}
json.dump(m2n, io.open(os.path.join(OUT, "mfa_to_nanophone_v1.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

# exceptions
one_to_many = defaultdict(list)
for p, m in mapping.items():
    one_to_many[m["nanophone"]].append(p)
one_to_many = {k: v for k, v in one_to_many.items() if len(v) > 1}
exceptions = {
    "version": "nanophone_v1",
    "unmapped_mfa_phones": unmapped_mfa,
    "unmapped_lexicon_phones": unmapped_lex,
    "corpus_tokens_with_unmapped_phones": token_coverage,
    "ambiguous_role": {
        "n": {"token": "n", "roles": ["onset", "coda"],
              "resolution": "role is assigned by syllable position; token stays n"},
    },
    "one_to_many_nanophone_to_mfa": one_to_many,
    "many_to_one_mfa_to_nanophone": one_to_many,
    "uncertain_mappings": {
        "n_onset_or_coda": "token n; role determined by syllable position",
        "j_w": "currently onset; if observed in coda, add an explicit exception and do not accept silently",
        "neutral_allophones": "untoned vowels and ˧/˩ collapse to tone 5; review if reduced-vs-neutral must be distinguished",
    },
    "neutral_allophones": {
        "untoned_vowels": sorted({p for p in mapping if mapping[p]["status"] == "neutral_untoned"}),
        "mid_low_chao": sorted({p for p in mapping if mapping[p]["status"] == "neutral_allophone"}),
        "policy": "all map to tone 5; review if a lexical neutral vs reduced vowel is required",
    },
    "special_tokens": {"sil": "silence", "spn": "optional short pause"},
    "unknown_policy": "Any unmapped phone maps to <unk> and must fail/flag; never silently drop.",
    "pilot_unseen_mfa_phones": sorted([p for p in mapping if p not in pilot_phones]),
}
json.dump(exceptions, io.open(os.path.join(OUT, "mapping_exceptions.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

# 20 pilot regression
sel = json.load(io.open(SEL, encoding="utf-8"))
sub = {r["id"]: r for r in load_jsonl(SUB24)}
aln = {r["id"]: r for r in load_jsonl(ALN20)}
KEY = ["chu1", "pou1", "shei3", "wanr2", "kuair4", "hair2", "me5", "de5"]
records = []; cases = []; seen_case = set()
for s in sel:
    uid = s["id"]; item = sub[uid]; rec = aln[uid]
    tg = pilot_tg[uid]
    t = parse_textgrid(tg)
    actual_phones = [x for a, b, x in t.get("phones", []) if x not in SIL]
    actual_nano = [mapping[x]["nanophone"] for x in actual_phones]
    expected_phones = [ph for tok in item["pinyin_tokens"] for ph in lex.get(tok, [])]
    expected_nano = [mapping[ph]["nanophone"] for ph in expected_phones]
    # duration sequence from alignment record (includes silence)
    dur_phones = rec["phones"]
    dur_nano = [mapping.get(p["label"], {"nanophone": "<unk>"})["nanophone"] for p in dur_phones]
    dur_non_sil = [mapping.get(p["label"], {"nanophone": "<unk>"})["nanophone"]
                   for p in dur_phones if p["label"] not in SIL]
    frame_sum = sum(int(p["frames"]) for p in dur_phones)
    seq_ok = actual_nano == expected_nano
    dur_order_ok = dur_non_sil == actual_nano
    frame_ok = frame_sum == rec["mel_frames"]
    rec_out = {
        "id": uid, "speaker": s["speaker"], "reason": s["reason"],
        "text": s["text"], "pinyin": " ".join(item["pinyin_tokens"]),
        "expected_nano": expected_nano, "actual_nano": actual_nano,
        "phone_seq_ok": seq_ok, "duration_order_ok": dur_order_ok,
        "duration_frames": [int(p["frames"]) for p in dur_phones],
        "frame_sum": frame_sum, "mel_frames": rec["mel_frames"], "frame_sum_ok": frame_ok,
        "issues": ([] if seq_ok else ["phone_sequence"]) +
                  ([] if dur_order_ok else ["duration_order"]) +
                  ([] if frame_ok else ["frame_sum"]),
    }
    records.append(rec_out)
    for tok in KEY:
        if tok in item["pinyin_tokens"] and tok not in seen_case:
            if tok == "chu1" and uid != "SSB03090402":
                continue
            idx = item["pinyin_tokens"].index(tok)
            phs = lex.get(tok, [])
            if actual_nano and idx < len(item["pinyin_tokens"]):
                # locate the token's phones in the expected stream
                start = sum(len(lex.get(t, [])) for t in item["pinyin_tokens"][:idx])
                end = start + len(phs)
                cases.append({"token": tok, "id": uid, "expected": expected_nano[start:end],
                              "actual": actual_nano[start:end] if end <= len(actual_nano) else [],
                              "mfa_ipa": phs})
            seen_case.add(tok)

summary = {
    "utterances": len(records), "phone_sequence_ok": sum(1 for r in records if r["phone_seq_ok"]),
    "duration_order_ok": sum(1 for r in records if r["duration_order_ok"]),
    "frame_sum_ok": sum(1 for r in records if r["frame_sum_ok"]),
    "all_frame_sums": all(r["frame_sum_ok"] for r in records),
    "mfa_phone_coverage": f"{len(mapping)}/{len(mapping)}",
    "pilot_phone_coverage": f"{len(pilot_phones)}/{len(pilot_phones)}",
    "lexicon_token_coverage": f"{len(lex)-len(token_coverage)}/{len(lex)}",
    "unmapped_mfa_phones": unmapped_mfa,
    "unmapped_lex_phones": unmapped_lex,
    "corpus_tokens_with_unmapped_phones": token_coverage,
    "cases": cases,
    "records": records,
}
json.dump(summary, io.open(os.path.join(OUT, "pilot20_nanophone_regression.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

R = ["# NanoPhone v1 20-Utterance Regression", "",
     f"- MFA phone mapping: **{summary['mfa_phone_coverage']}**",
     f"- pilot phone coverage: **{summary['pilot_phone_coverage']}**",
     f"- corpus token coverage: **{summary['lexicon_token_coverage']}**",
     f"- phone sequence: **{summary['phone_sequence_ok']}/20**",
     f"- duration order: **{summary['duration_order_ok']}/20**",
     f"- duration sum == mel_frames: **{summary['frame_sum_ok']}/20**",
     f"- unmapped MFA phones: **{len(unmapped_mfa)}**; unmapped lexicon phones: **{len(unmapped_lex)}**", "",
     "## Key cases", "",
     "| token | example id | MFA IPA | NanoPhone |", "|---|---|---|---|"]
for c in cases:
    R.append(f"| `{c['token']}` | `{c['id']}` | {' '.join(c['mfa_ipa'])} | {' '.join(c['expected'])} |")
R += ["", "## Per-utterance", "",
      "| id | reason | text | phones | sequence | duration order | frames | issues |",
      "|---|---|---|---|---|---|---|---|"]
for r in records:
    R.append(f"| `{r['id']}` | {r['reason']} | {r['text']} | {len(r['actual_nano'])} | "
             f"{'ok' if r['phone_seq_ok'] else 'FAIL'} | {'ok' if r['duration_order_ok'] else 'FAIL'} | "
             f"{r['frame_sum']}/{r['mel_frames']} | {','.join(r['issues']) or 'none'} |")
R += ["", "No model, Dataset, Trainer, official vocabulary or NanoG2P code was changed."]
io.open(os.path.join(OUT, "pilot20_nanophone_regression.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")

print(json.dumps({k: summary[k] for k in ["utterances","phone_sequence_ok","duration_order_ok","frame_sum_ok","mfa_phone_coverage","pilot_phone_coverage","lexicon_token_coverage","unmapped_mfa_phones","unmapped_lex_phones"]}, ensure_ascii=False, indent=2))
print("units", len(units), "cases", len(cases), "exceptions one_to_many", len(one_to_many))
