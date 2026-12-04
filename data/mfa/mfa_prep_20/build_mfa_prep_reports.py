import io, os, json, re, sys, shutil
from collections import Counter, defaultdict
import numpy as np
import soundfile as sf
sys.path.insert(0, r"C:\Users\61522\RiderProjects\NANOTTS_preflight")
from training.alignment.textgrid import parse_textgrid
from training.text.g2p import chinese_to_phonemes
from pypinyin import lazy_pinyin, Style

WT = r"C:\Users\61522\RiderProjects\NANOTTS_preflight"
ROOT = r"C:\Users\61522\RiderProjects\NANO_TTS"
BASE = os.path.join(WT, "data", "mfa", "mfa_prep_20")
MAN = os.path.join(WT, "data", "manifest_corpus_pinyin.jsonl")
SEL = os.path.join(BASE, "selection_20.json")
SUB24 = os.path.join(BASE, "subset_manifest_24k.jsonl")
ALIGNED = os.path.join(BASE, "aligned_24k")
ALIGN20 = os.path.join(BASE, "alignment20_24k.jsonl")
LEX = os.path.join(WT, "data", "mfa", "m4_p1", "lexicon", "corpus_pinyin_ipa.dict")
LEXSUM = os.path.join(WT, "data", "mfa", "m4_p1", "lexicon", "lexicon_summary.json")
OFF = os.path.join(BASE, "reference", "mandarin_pinyin.dict")
MPH = os.path.join(BASE, "mfa_phone_inventory.json")
SIL = {"", "sil", "sp", "spn", "<eps>", "SIL", "silence"}
CHAO = set("˥˦˧˨˩")
INITIALS = {"zh","ch","sh","b","p","m","f","d","t","n","l","g","k","h","j","q","x","r","z","c","s"}
TONE_CHAO = {"1":"˥","2":"˧˥","3":"˨˩˦","4":"˥˩"}

def load_jsonl(p):
    with io.open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

def strip_tone(p): return "".join(c for c in p if c not in CHAO)
def tone_letters(p): return "".join(c for c in p if c in CHAO)
def tone_digit(tok):
    m = re.search(r"(\d)$", tok); return m.group(1) if m else "5"

# lexical data
lex = {}
with io.open(LEX, encoding="utf-8") as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        if len(p) >= 2: lex[p[0]] = p[-1].split()
lexsum = json.load(io.open(LEXSUM, encoding="utf-8"))
off = {}
with io.open(OFF, encoding="utf-8", errors="ignore") as f:
    for line in f:
        p = line.split()
        if p: off[p[0]] = p[1:]
mfa_info = json.load(io.open(MPH, encoding="utf-8"))
mfa_phones = set(mfa_info["phones"])

# NanoG2P inventory (standard pypinyin frontend) over the full corpus
nano_inv = Counter()
man = load_jsonl(MAN)
for r in man:
    nano_inv.update(chinese_to_phonemes(r.get("text", "")))
nano_tokens = set(nano_inv)

# semantic mapping corpus pinyin -> MFA IPA
init_map = defaultdict(Counter); final_map = defaultdict(Counter); tone_map = defaultdict(Counter)
neutral = Counter(); erhua = Counter(); official_missing = 0; mapped_tokens = 0
for tok, ipa in lex.items():
    idx = next((i for i, p in enumerate(ipa) if tone_letters(p)), None)
    if idx is None:
        onset, rhyme, chao = tuple(ipa), tuple(), ""
    else:
        onset = tuple(ipa[:idx]); nucleus = strip_tone(ipa[idx]); coda = tuple(ipa[idx+1:])
        rhyme = (nucleus,) + coda; chao = tone_letters(ipa[idx])
    if re.sub(r"\d$", "", tok).endswith("r"):
        erhua[tuple(ipa)] += 1
    if tone_digit(tok) == "5":
        neutral[chao] += 1
    units = off.get(tok)
    if not units:
        official_missing += 1
        continue
    mapped_tokens += 1
    first = units[0] if units[0] in INITIALS else "<zero>"
    fin_units = units[1:] if first != "<zero>" else units
    fbase = "".join(re.sub(r"\d$", "", u) for u in fin_units)
    init_map[first][onset] += 1
    final_map[fbase][rhyme] += 1
    tone_map[tone_digit(tok)][chao] += 1

def top(counter, n=6):
    total = sum(counter.values())
    return [{"value": list(k) if isinstance(k, tuple) else k, "count": v,
             "pct": round(100.0 * v / total, 2) if total else 0} for k, v in counter.most_common(n)]

# 20 corpus check
sel = json.load(io.open(SEL, encoding="utf-8"))
sub = {r["id"]: r for r in load_jsonl(SUB24)}
aln = {r["id"]: r for r in load_jsonl(ALIGN20)}
os.makedirs(os.path.join(BASE, "sample_alignment"), exist_ok=True)
records = []
std_diff = []
key_checks = []
key_seen = set()
KEY_TOKENS = ["chu1", "pou1", "shei3", "wanr2", "kuair4", "hair2"]
for s in sel:
    uid = s["id"]; item = sub[uid]
    tg = None
    for base_, _, files in os.walk(ALIGNED):
        for n in files:
            if n == uid + ".TextGrid":
                tg = os.path.join(base_, n)
    if not tg:
        records.append({"id": uid, "status": "missing_textgrid"}); continue
    t = parse_textgrid(tg)
    words = [(a, b, x) for a, b, x in t.get("words", []) if x not in SIL]
    all_phones = [(a, b, x) for a, b, x in t.get("phones", [])]
    phones = [(a, b, x) for a, b, x in all_phones if x not in SIL]
    lab = item.get("pinyin_tokens") or []
    word_seq = [x for _, _, x in words]
    word_ok = word_seq == lab
    phone_bad = []
    for ws, we, tok in words:
        got = tuple(x for a, b, x in all_phones
                    if x not in SIL and (a + b) / 2 >= ws - 1e-6 and (a + b) / 2 <= we + 1e-6)
        exp = tuple(lex.get(tok, []))
        if got != exp:
            phone_bad.append({"token": tok, "expected": list(exp), "got": list(got)})
    intervals = sorted((a, b) for a, b, x in all_phones)
    union = 0.0; gap = 0.0; overlap = 0.0; prev = 0.0
    for a, b in intervals:
        if a > prev + 1e-6: gap += a - prev
        elif a < prev - 1e-6: overlap += min(prev, b) - a
        union += max(0.0, b - max(a, prev)); prev = max(prev, b)
    dur = sf.info(item["wav"]).frames / sf.info(item["wav"]).samplerate
    first_start = intervals[0][0] if intervals else 0.0
    last_end = prev
    gap_total = max(0.0, first_start) + gap + max(0.0, dur - last_end)
    zero = sum(1 for a, b, x in phones if b - a <= 1e-6)
    durs = [b - a for a, b, x in phones if b - a > 0]
    rec = aln.get(uid, {})
    frame_ok = rec.get("total_frames") == rec.get("mel_frames")
    issues = []
    if not phones: issues.append("missing_phones")
    if last_end > dur + 0.05 or first_start < -0.01: issues.append("out_of_range")
    if not word_ok: issues.append("word_sequence_mismatch")
    if phone_bad: issues.append("phone_sequence_mismatch")
    if zero: issues.append("zero_duration")
    if gap_total > 0.01: issues.append("timeline_gaps")
    if overlap > 0.01: issues.append("timeline_overlaps")
    if not frame_ok: issues.append("frame_sum_mismatch")
    rec_out = {
        "id": uid, "speaker": s["speaker"], "accent": s["accent"], "reason": s["reason"],
        "text": s["text"], "pinyin": " ".join(lab), "words": len(words), "expected_words": len(lab),
        "phones": len(phones), "zero": zero, "max_phone": round(max(durs), 4) if durs else 0,
        "speech_coverage": round(sum(durs) / dur, 4) if dur else 0,
        "timeline_union_coverage": round(union / dur, 4) if dur else 0,
        "gap_total": round(gap_total, 4), "overlap_total": round(overlap, 4),
        "word_seq_ok": word_ok, "phone_seq_bad": len(phone_bad),
        "mel_frames": rec.get("mel_frames"), "total_frames": rec.get("total_frames"),
        "frame_ok": frame_ok, "issues": issues, "textgrid": os.path.relpath(tg, WT).replace("\\", "/"),
    }
    records.append(rec_out)
    shutil.copy2(tg, os.path.join(BASE, "sample_alignment", uid + ".TextGrid"))
    for tok in KEY_TOKENS:
        if tok in lab and tok not in key_seen:
            if tok == "chu1" and uid != "SSB03090402":
                continue
            for ws, we, wt in words:
                if wt == tok:
                    ph = [x for a, b, x in all_phones
                          if x not in SIL and (a + b) / 2 >= ws - 1e-6 and (a + b) / 2 <= we + 1e-6]
                    key_checks.append({"token": tok, "id": uid, "phones": ph, "expected": lex.get(tok, [])})
                    key_seen.add(tok)
                    break
    # standard pypinyin syllables vs corpus pinyin (whole syllables)
    std = lazy_pinyin(s["text"], style=Style.TONE3, neutral_tone_with_five=True, errors="ignore")
    if std != lab:
        std_diff.append({"id": uid, "standard": std, "corpus": lab})

# aggregate corpus20
aligned = [r for r in records if r.get("status") != "missing_textgrid"]
issue_counts = Counter(i for r in aligned for i in r["issues"])
corpus_summary = {
    "selected": len(sel), "aligned": len(aligned), "oov": 0,
    "issues": dict(issue_counts),
    "zero_total": sum(r["zero"] for r in aligned),
    "max_phone": round(max((r["max_phone"] for r in aligned), default=0), 4),
    "mean_speech_coverage": round(float(np.mean([r["speech_coverage"] for r in aligned])), 4),
    "mean_timeline_union_coverage": round(float(np.mean([r["timeline_union_coverage"] for r in aligned])), 4),
    "total_gap": round(sum(r["gap_total"] for r in aligned), 4),
    "total_overlap": round(sum(r["overlap_total"] for r in aligned), 4),
    "word_sequence_mismatches": sum(1 for r in aligned if not r["word_seq_ok"]),
    "phone_sequence_mismatches": sum(1 for r in aligned if r["phone_seq_bad"]),
    "frame_sum_mismatches": sum(1 for r in aligned if not r["frame_ok"]),
    "standard_vs_corpus_diff_utts": len(std_diff),
    "key_phone_checks": key_checks,
    "records": records,
}
json.dump(corpus_summary, io.open(os.path.join(BASE, "corpus20_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

C = ["# MFA Corpus Check: 20 Real Utterances", "",
     "Built from **normalized 24 kHz** copies; MFA pinyin-mode alignment; no full alignment and no training.", "",
     f"- aligned **{len(aligned)}/20**, OOV **0**, issues: {dict(issue_counts) or 'none'}",
     f"- zero-duration phones **{corpus_summary['zero_total']}**; max phone {corpus_summary['max_phone']}s",
     f"- mean speech coverage {corpus_summary['mean_speech_coverage']}; mean timeline union coverage {corpus_summary['mean_timeline_union_coverage']}",
     f"- total gap {corpus_summary['total_gap']}s; total overlap {corpus_summary['total_overlap']}s",
     f"- strict word sequence mismatches **{corpus_summary['word_sequence_mismatches']}**; strict phone sequence mismatches **{corpus_summary['phone_sequence_mismatches']}**",
     f"- `convert_duration`: **20/20**, 0 quarantined; frame sums match mel frames **{20 - corpus_summary['frame_sum_mismatches']}/20**",
     f"- standard pypinyin syllables vs corpus pinyin differ in **{len(std_diff)}/20** utterances", "",
     "## Important pipeline check", "",
     "A first attempt built the MFA corpus from the **raw 44.1 kHz import manifest**. MFA aligned 20/20, but `convert_duration` correctly quarantined all 20: `expected 24000 Hz audio, got 44100`. Rebuilding from the existing normalized 24 kHz Stage-1 copies fixed it: 20/20 aligned and 20/20 converted.",
     "",
     "## Per-utterance", "",
     "| # | id | speaker | reason | text | pinyin | words | phones | zero | max(s) | union cov | frames | issues |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for i, r in enumerate(records, 1):
    if r.get("status") == "missing_textgrid":
        C.append(f"| {i} | `{r['id']}` | - | - | - | - | - | - | - | - | - | - | missing_textgrid |")
        continue
    C.append(f"| {i} | `{r['id']}` | {r['speaker']} | {r['reason']} | {r['text']} | {r['pinyin']} | {r['words']}/{r['expected_words']} | {r['phones']} | {r['zero']} | {r['max_phone']} | {r['timeline_union_coverage']} | {r['total_frames']}/{r['mel_frames']} | {','.join(r['issues']) or 'ok'} |")
C += ["", "## Key phone checks", "",
      "| token | id | aligned phones | lexicon expected |", "|---|---|---|---|"]
for k in key_checks:
    C.append(f"| `{k['token']}` | `{k['id']}` | {' '.join(k['phones'])} | {' '.join(k['expected'])} |")
C += ["", "## Standard pypinyin syllables vs corpus pinyin (examples)", "",
      "| id | standard pypinyin syllables | corpus pinyin |", "|---|---|---|"]
for x in std_diff[:10]:
    C.append(f"| `{x['id']}` | {' '.join(x['standard'])} | {' '.join(x['corpus'])} |")
C += ["", "This is the P0 issue: the current inference frontend uses standard pypinyin, while training/MFA uses actual corpus pinyin. The two token sequences are not guaranteed to match.",
      "", "Files: `subset_manifest_24k.jsonl`, `corpus_24k/`, `aligned_24k/`, `alignment20_24k.jsonl`, `sample_alignment/`."]
io.open(os.path.join(BASE, "corpus20_report.md"), "w", encoding="utf-8").write("\n".join(C) + "\n")

# phone diff report
mfa_sorted = sorted(mfa_phones)
nano_sorted = sorted(nano_tokens)
overlap = sorted(mfa_phones & nano_tokens)
mfa_only = sorted(mfa_phones - nano_tokens)
nano_only = sorted(nano_tokens - mfa_phones)
one_to_many = sorted(((k, len(v), sum(v.values())) for k, v in final_map.items() if len(v) > 1), key=lambda x: -x[2])
init_variants = sorted(((k, len(v)) for k, v in init_map.items() if len(v) > 1), key=lambda x: -x[1])
phone_diff = {
    "meta": {"mfa_version": "3.4.5", "acoustic": "mandarin_mfa v3.0.0",
             "mfa_phone_count": len(mfa_phones), "nano_token_count": len(nano_tokens),
             "lexicon_tokens": len(lex), "official_pinyin_units_missing": official_missing},
    "inventory": {"overlap_count": len(overlap), "mfa_only_count": len(mfa_only), "nano_only_count": len(nano_only),
                  "overlap": overlap, "mfa_only": mfa_only[:200], "nano_only": nano_only[:200]},
    "initials": {k: top(v) for k, v in sorted(init_map.items(), key=lambda kv: -sum(kv[1].values()))},
    "finals": {k: top(v) for k, v in sorted(final_map.items(), key=lambda kv: -sum(kv[1].values()))},
    "tones": {k: dict(v) for k, v in tone_map.items()},
    "neutral": dict(neutral), "erhua": [{"phones": list(k), "count": v} for k, v in erhua.most_common(20)],
    "silence": {"mfa": sorted({mfa_info.get("oov_phone"), mfa_info.get("optional_silence_phone")}), "nano": []},
    "one_to_many_finals": [{"final": k, "variants": c, "count": n} for k, c, n in one_to_many[:30]],
    "initials_with_variants": len(init_variants),
    "standard_vs_corpus_utts": len(std_diff),
}
json.dump(phone_diff, io.open(os.path.join(BASE, "phone_diff_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

D = ["# MFA vs NanoG2P Phone Difference Report", "",
     "MFA uses **IPA phones**; NanoG2P (current inference frontend) uses **pinyin initial + toned final**. String overlap is therefore not a usable mapping by itself.", "",
     f"- MFA acoustic phones: **{len(mfa_phones)}** (includes sil/spn)",
     f"- NanoG2P tokens: **{len(nano_tokens)}**",
     f"- raw string overlap: **{len(overlap)}**; mfa_only **{len(mfa_only)}**; nano_only **{len(nano_only)}**", "",
     "## Semantic mapping from corpus pinyin -> MFA IPA", "",
     "Derived from the 1,920-token corpus-pinyin lexicon, official pinyin units, and MFA IPA. This is the mapping the training pipeline actually uses; it is not string-similarity matching.", "",
     "### Initials", "", "| NanoG2P initial | top MFA onset | pct | alternatives |", "|---|---|---|---|"]
for k, tops in list(phone_diff["initials"].items())[:15]:
    if not tops: continue
    alts = "; ".join(" ".join(t["value"]) or "(empty)" for t in tops[1:3])
    D.append(f"| {k} | {' '.join(tops[0]['value']) or '(empty)'} | {tops[0]['pct']} | {alts} |")
D += ["", "### Finals", "", "| NanoG2P final | top MFA rhyme | pct | alternatives |", "|---|---|---|---|"]
for k, tops in list(phone_diff["finals"].items())[:25]:
    if not tops: continue
    alts = "; ".join(" ".join(t["value"]) or "(empty)" for t in tops[1:3])
    D.append(f"| {k} | {' '.join(tops[0]['value']) or '(empty)'} | {tops[0]['pct']} | {alts} |")
D += ["", "### Tone / neutral / erhua", "",
      f"- tone digit -> Chao: {phone_diff['tones']}",
      f"- neutral (tone 5) patterns: {phone_diff['neutral']}",
      f"- erhua readings (top): {phone_diff['erhua'][:6]}",
      f"- silence: MFA {phone_diff['silence']['mfa']}; NanoG2P none", "",
      "## One-to-many / many-to-one", "",
      f"- finals with >1 MFA rhyme variant: **{len(one_to_many)}**; examples: " +
      "; ".join(f"{k}->{c} variants" for k, c, _ in one_to_many[:8]),
      f"- initials with >1 MFA onset variant: **{len(init_variants)}**",
      "- NanoG2P medials/tones are not 1:1 with MFA phones; tone is carried by the nucleus.", "",
      "## Standard pypinyin syllables vs corpus pinyin", "",
      f"On the 20 selected utterances, standard pypinyin syllables differ from corpus pinyin in **{len(std_diff)}/20**. Examples:",
      "", "| id | standard pypinyin syllables | corpus pinyin |", "|---|---|---|"]
for x in std_diff[:10]:
    D.append(f"| `{x['id']}` | {' '.join(x['standard'])} | {' '.join(x['corpus'])} |")
D += ["", "Examples: `滁 chu1` (not standard `chu2`); `玩儿 wanr2` is one corpus token vs standard `wan2 er2`; `是 shi4` can be corpus `si4` in southern speech. This is the P0 unmatched frontend/training issue.", "",
      "## pou1 / shei3 (required checks)", "",
      "- `pou1 -> pʰ ow˥`; `shei3 -> ʂ ej˨˩˦` (manual additions, see `lexicon/official_vs_ours.csv`).",
      f"- official pinyin-unit dictionary had no entry for some erhua/colloquial tokens: **{official_missing}**; our lexicon generates them and lists them explicitly.", "",
      "## Limitation", "",
      "MFA phone set and NanoG2P pinyin tokens cannot be unified by string similarity. A single NanoG2P/NanoPhone vocabulary and explicit initial/final/tone/neutral/erhua rules are still required before training and inference can share one phone vocabulary."]
io.open(os.path.join(BASE, "phone_diff_report.md"), "w", encoding="utf-8").write("\n".join(D) + "\n")

# environment report
E = ["# MFA Environment & Mandarin Model/Dictionary Preparation", "",
     "## Environment", "",
     "- WSL2 Ubuntu; MFA **3.4.5**; conda env `mfa`; Python **3.14.10**.",
     "- MFA command works; acoustic and dictionary models are present locally.", "",
     "## Selected Mandarin models", "",
     f"- Acoustic: **mandarin_mfa v{mfa_info['version']}** ({mfa_info['architecture']}); "
     f"feature sample rate **{mfa_info['sample_frequency']} Hz**, frame shift {mfa_info['frame_shift']} ms, "
     f"**{mfa_info['phone_count']}** IPA model phones; OOV phone `{mfa_info['oov_phone']}`, "
     f"optional silence `{mfa_info['optional_silence_phone']}`.",
     "- Dictionary: **mandarin_china_mfa v3.0.0** (character/word -> IPA) for the MFA Mandarin model.",
     "- Pinyin reference: **mandarin_pinyin v2** (pinyin-unit dictionary; not directly compatible with the IPA acoustic model).",
     "- Alignment lexicon actually used: **generated `corpus_pinyin_ipa.dict`** (1,920 corpus pinyin tokens -> MFA IPA, 0 OOV, 244 official-pinyin-missing erhua/colloquial tokens generated, 2 manual additions pou1/shei3, 3 corrected initials).",
     "- Paths:",
     "  - `~/Documents/MFA/pretrained_models/acoustic/mandarin_mfa.zip`",
     "  - `~/Documents/MFA/pretrained_models/dictionary/mandarin_china_mfa.dict`",
     "  - `~/Documents/MFA/pretrained_models/dictionary/mandarin_pinyin.dict`",
     "  - `data/mfa/m4_p1/lexicon/corpus_pinyin_ipa.dict`", "",
     "## Why the generated lexicon", "",
     "`mandarin_china_mfa` is keyed by Chinese characters/words, while `mandarin_pinyin` uses pinyin phone units. The acoustic model is IPA-based. For actual corpus pinyin (including `chu1`, `wanr2`, `dianr3`) we generate a pinyin-keyed IPA lexicon from the MFA dictionary inventory + tone replacement + erhua rules. This is the lexicon used for the 20-utterance check.", "",
     "## 20-utterance check", "",
     f"- corpus: 20 real utterances, normalized **24 kHz**, word-level corpus pinyin",
     f"- aligned **{len(aligned)}/20**, 0 OOV, `convert_duration` **20/20**, 0 quarantined",
     f"- strict word/phone sequence mismatches: **{corpus_summary['word_sequence_mismatches']}/{corpus_summary['phone_sequence_mismatches']}**",
     f"- raw 44.1 kHz corpus attempt was correctly quarantined by `convert_duration` (all 20: expected 24000 Hz, got 44100); this confirms MFA corpus must be built after Normalize.",
     "", "No full MFA alignment, no official duration, no training and no model changes were performed.",
     "", "Reports: `corpus20_report.md`, `phone_diff_report.md`, `alignment20_24k.jsonl`, `aligned_24k/`."]
io.open(os.path.join(BASE, "environment_report.md"), "w", encoding="utf-8").write("\n".join(E) + "\n")

idx = ["# MFA Prep (20-utterance check)", "",
       "- `environment_report.md` — MFA version, acoustic model, dictionary, lexicon decision",
       "- `phone_diff_report.md` / `.json` — MFA IPA vs NanoG2P pinyin tokens, semantic mapping",
       "- `corpus20_report.md` / `.json` — 20 real corpus alignment, duration, strict checks",
       "- `selection_20.md` / `.json` — chosen utterances and why",
       "- `aligned_24k/` — 20 TextGrids; `sample_alignment/` — copies",
       "- `alignment20_24k.jsonl` — duration records; `quarantine_24k.jsonl` — empty",
       "- `corpus_24k/` — 20 hardlinked 24k wavs + pinyin labs",
       "- `subset_manifest_24k.jsonl` — 20 rows with actual corpus pinyin",
       "", "Note: the `corpus/` + `aligned/` 44.1 kHz attempt is retained for the pipeline lesson; do not use it for duration."]
io.open(os.path.join(BASE, "README.md"), "w", encoding="utf-8").write("\n".join(idx) + "\n")

print(json.dumps({k: corpus_summary[k] for k in ["aligned","oov","issues","zero_total","max_phone","mean_speech_coverage","mean_timeline_union_coverage","word_sequence_mismatches","phone_sequence_mismatches","frame_sum_mismatches","standard_vs_corpus_diff_utts"]}, ensure_ascii=False, indent=2))
print("mfa phones", len(mfa_phones), "nano tokens", len(nano_tokens), "overlap", len(overlap), "mfa_only", len(mfa_only), "nano_only", len(nano_only))
print("reports written to", BASE)
