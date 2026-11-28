import io, os, json, csv, re, sys
from collections import Counter, defaultdict
import numpy as np
sys.path.insert(0, r"C:\Users\61522\RiderProjects\NANO_TTS")
from training.alignment.textgrid import parse_textgrid
import wave

ROOT = r"C:\Users\61522\RiderProjects\NANO_TTS"
M4 = os.path.join(ROOT, "data", "mfa", "m4_p1")
SEL = os.path.join(M4, "selection", "selection_1000.json")
CORPUS = os.path.join(M4, "corpus")
ALIGNED = os.path.join(M4, "aligned")
LEX = os.path.join(M4, "lexicon", "corpus_pinyin_ipa.dict")
OUT = os.path.join(M4, "quality")
os.makedirs(OUT, exist_ok=True)
SIL = {"", "sil", "sp", "spn", "<eps>"}
EPS = 1e-6

# lexicon: token -> expected phone tuple
LEXICON = {}
with io.open(LEX, encoding="utf-8") as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        if len(p) >= 2:
            LEXICON[p[0]] = tuple(p[-1].split())

sel = json.load(io.open(SEL, encoding="utf-8"))
man = {}
with io.open(os.path.join(ROOT, "data", "processed", "manifest_norm.jsonl"), encoding="utf-8") as f:
    for line in f:
        if line.strip():
            r = json.loads(line); man[r["id"]] = r

def audio_dur(p):
    with wave.open(p) as w:
        return w.getnframes() / float(w.getframerate())

def find_tg(uid):
    for base, _, files in os.walk(ALIGNED):
        for n in files:
            if n == uid + ".TextGrid":
                return os.path.join(base, n)
    return None

def merge_stats(intervals, dur):
    """Union coverage plus internal gaps/overlaps and edge uncovered time."""
    if not intervals:
        return {"union": 0.0, "gap_internal": 0.0, "gap_count": 0,
                "overlap": 0.0, "overlap_count": 0, "leading": dur, "trailing": 0.0,
                "first_start": 0.0, "last_end": 0.0}
    intervals = sorted(intervals, key=lambda x: x[0])
    union = 0.0; gap_internal = 0.0; gap_count = 0
    overlap = 0.0; overlap_count = 0
    prev_end = 0.0
    for a, b in intervals:
        if a > prev_end + EPS:
            gap_internal += a - prev_end; gap_count += 1
        elif a < prev_end - EPS:
            overlap += min(prev_end, b) - a; overlap_count += 1
        union += max(0.0, b - max(a, prev_end))
        prev_end = max(prev_end, b)
    leading = max(0.0, intervals[0][0])
    trailing = max(0.0, dur - prev_end)
    return {"union": union, "gap_internal": gap_internal, "gap_count": gap_count,
            "overlap": overlap, "overlap_count": overlap_count,
            "leading": leading, "trailing": trailing,
            "first_start": intervals[0][0], "last_end": prev_end}

recs = []
issues = Counter()
tone_tokens = Counter()
word_bad_total = 0
phone_bad_total = 0
word_bad_examples = []
phone_bad_examples = []

for s in sel:
    uid = s["id"]; tg = find_tg(uid)
    if not tg:
        issues["missing_textgrid"] += 1; continue
    t = parse_textgrid(tg)
    all_words = t.get("words", [])
    all_phones = t.get("phones", [])
    words = [(a, b, x) for a, b, x in all_words if x not in SIL]
    phones = [(a, b, x) for a, b, x in all_phones if x not in SIL]
    dur = audio_dur(man[uid]["wav"])

    # strict word sequence vs lab
    lab = os.path.join(CORPUS, s["speaker"], uid + ".lab")
    lab_tokens = io.open(lab, encoding="utf-8").read().split() if os.path.exists(lab) else []
    word_seq = [x for _, _, x in words]
    word_seq_ok = (word_seq == lab_tokens)

    # strict phone sequence for each word vs lexicon
    phone_bad = []
    for (ws, we, tok) in words:
        got = tuple(x for a, b, x in all_phones
                    if x not in SIL and (a + b) / 2 >= ws - EPS and (a + b) / 2 <= we + EPS)
        exp = LEXICON.get(tok)
        if exp is None or got != exp:
            phone_bad.append({"token": tok, "expected": list(exp) if exp else None, "got": list(got)})
    if not word_seq_ok:
        issues["word_sequence_mismatch"] += 1
        if len(word_bad_examples) < 30:
            word_bad_examples.append({"id": uid, "expected": lab_tokens, "got": word_seq})
    if phone_bad:
        issues["phone_sequence_mismatch"] += 1
        phone_bad_total += len(phone_bad)
        if len(phone_bad_examples) < 30:
            phone_bad_examples.append({"id": uid, "mismatches": phone_bad[:10]})
    word_bad_total += 0 if word_seq_ok else 1

    # timeline union / gaps / overlaps
    intervals = [(a, b) for a, b, x in all_phones]
    ms = merge_stats(intervals, dur)
    gap_total = ms["leading"] + ms["gap_internal"] + ms["trailing"]
    union_cov = ms["union"] / dur if dur else 0.0
    speech = sum(b - a for a, b, x in phones if b - a > 0)
    zero = sum(1 for a, b, x in phones if b - a <= EPS)
    durs = [b - a for a, b, x in phones if b - a > 0]

    mono = True; prev = None
    for a, b, x in all_phones:
        if a < -EPS or b < a: mono = False
        if prev is not None and a < prev - EPS: mono = False
        prev = max(prev, b) if prev is not None else b

    iss = []
    if not phones: iss.append("missing_phones")
    if ms["last_end"] > dur + 0.05 or ms["first_start"] < -0.01: iss.append("out_of_range")
    if dur and speech / dur < 0.5: iss.append("low_coverage")
    if phones and zero / len(phones) > 0.2: iss.append("many_zero")
    if durs and max(durs) > 2.0: iss.append("abnormal_long")
    if not mono: iss.append("non_monotonic")
    if gap_total > 0.01: iss.append("timeline_gaps")
    if ms["overlap"] > 0.01: iss.append("timeline_overlaps")
    if not word_seq_ok: iss.append("word_sequence_mismatch")
    if phone_bad: iss.append("phone_sequence_mismatch")
    for i in iss: issues[i] += 1

    for _, _, x in words:
        m = re.search(r"(\d)$", x)
        if m: tone_tokens[m.group(1)] += 1

    recs.append({
        "id": uid, "speaker": s["speaker"], "accent": s["accent"], "split": s["split"],
        "dur": dur, "words": len(words), "phones": len(phones), "zero": zero,
        "max": max(durs) if durs else 0.0,
        "speech_cov": speech / dur if dur else 0.0,
        "timeline_union_cov": union_cov,
        "gap_total": gap_total, "gap_internal": ms["gap_internal"],
        "leading_uncovered": ms["leading"], "trailing_uncovered": ms["trailing"],
        "gap_count": ms["gap_count"], "overlap_total": ms["overlap"], "overlap_count": ms["overlap_count"],
        "first_start": ms["first_start"], "last_end": ms["last_end"],
        "word_seq_ok": word_seq_ok, "phone_seq_ok": not phone_bad,
        "phone_seq_bad": len(phone_bad), "issues": iss, "testgrid": tg,
    })

# summary
n = len(recs)
def mean(key): return round(float(np.mean([r[key] for r in recs])), 6) if recs else 0
summary = {
    "aligned": n, "selected": len(sel), "issues": dict(issues),
    "mean_phones": round(float(np.mean([r["phones"] for r in recs])), 2) if recs else 0,
    "zero_total": int(sum(r["zero"] for r in recs)),
    "max_phone": round(float(max(r["max"] for r in recs)), 4) if recs else 0,
    "mean_speech_coverage": mean("speech_cov"),
    "mean_timeline_union_coverage": mean("timeline_union_cov"),
    "mean_gap_sec": mean("gap_total"),
    "total_gap_sec": round(float(sum(r["gap_total"] for r in recs)), 4),
    "mean_overlap_sec": mean("overlap_total"),
    "total_overlap_sec": round(float(sum(r["overlap_total"] for r in recs)), 4),
    "utterances_with_gap_gt_10ms": sum(1 for r in recs if r["gap_total"] > 0.01),
    "utterances_with_overlap_gt_10ms": sum(1 for r in recs if r["overlap_total"] > 0.01),
    "word_sequence_mismatches": sum(1 for r in recs if not r["word_seq_ok"]),
    "phone_sequence_mismatched_utterances": sum(1 for r in recs if not r["phone_seq_ok"]),
    "phone_sequence_mismatched_tokens": phone_bad_total,
    "tone_tokens": dict(tone_tokens),
    "word_mismatch_examples": word_bad_examples,
    "phone_mismatch_examples": phone_bad_examples,
}
json.dump(summary, io.open(os.path.join(OUT, "alignment_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def agg(key):
    d = defaultdict(lambda: {"utts": 0, "hours": 0.0, "phones": 0, "zero": 0,
                             "speech": [], "union": [], "gap": [], "overlap": [],
                             "word_bad": 0, "phone_bad": 0, "issues": Counter()})
    for r in recs:
        k = key(r); a = d[k]
        a["utts"] += 1; a["hours"] += r["dur"] / 3600.0; a["phones"] += r["phones"]; a["zero"] += r["zero"]
        a["speech"].append(r["speech_cov"]); a["union"].append(r["timeline_union_cov"])
        a["gap"].append(r["gap_total"]); a["overlap"].append(r["overlap_total"])
        a["word_bad"] += 0 if r["word_seq_ok"] else 1
        a["phone_bad"] += 0 if r["phone_seq_ok"] else 1
        for i in r["issues"]: a["issues"][i] += 1
    out = {}
    for k, a in d.items():
        out[k] = {"utterances": a["utts"], "hours": round(a["hours"], 3), "phones": a["phones"],
                  "zero": a["zero"], "mean_speech_coverage": round(float(np.mean(a["speech"])), 4),
                  "mean_timeline_union_coverage": round(float(np.mean(a["union"])), 4),
                  "mean_gap_sec": round(float(np.mean(a["gap"])), 4),
                  "mean_overlap_sec": round(float(np.mean(a["overlap"])), 4),
                  "word_seq_mismatch_utts": a["word_bad"], "phone_seq_mismatch_utts": a["phone_bad"],
                  "issues": dict(a["issues"])}
    return out

by_speaker = agg(lambda r: r["speaker"])
by_accent = agg(lambda r: r["accent"])
by_split = agg(lambda r: r["split"])

def write_csv(path, label, data, headers):
    with io.open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(headers)
        for k, v in sorted(data.items()):
            w.writerow([k] + [v[h] for h in headers[1:]])
H = ["speaker", "utterances", "hours", "phones", "zero", "mean_speech_coverage",
     "mean_timeline_union_coverage", "mean_gap_sec", "mean_overlap_sec",
     "word_seq_mismatch_utts", "phone_seq_mismatch_utts", "issues"]
write_csv(os.path.join(OUT, "by_speaker.csv"), "speaker", by_speaker, H)
H2 = ["accent"] + H[1:]
write_csv(os.path.join(OUT, "by_accent.csv"), "accent", by_accent, H2)
H3 = ["split"] + H[1:]
write_csv(os.path.join(OUT, "by_split.csv"), "split", by_split, H3)

R = ["# M4-P1 Alignment Quality (1,000 utterances)", "",
     "Acceptance-fix version: timeline coverage is measured as the **union of intervals**, with gaps, overlaps and edge-uncovered time reported separately; word and phone labels are checked exactly.",
     "",
     f"- aligned: **{summary['aligned']}/{summary['selected']}**; issues: {summary['issues'] or 'none'}",
     f"- phone tokens: {sum(r['phones'] for r in recs)}; zero-duration: {summary['zero_total']}",
     f"- mean speech coverage: **{summary['mean_speech_coverage']}**",
     f"- mean timeline union coverage: **{summary['mean_timeline_union_coverage']}**",
     f"- mean gap: {summary['mean_gap_sec']}s (total {summary['total_gap_sec']}s; utterances >10ms: {summary['utterances_with_gap_gt_10ms']})",
     f"- mean overlap: {summary['mean_overlap_sec']}s (total {summary['total_overlap_sec']}s; utterances >10ms: {summary['utterances_with_overlap_gt_10ms']})",
     f"- strict word sequence mismatches: **{summary['word_sequence_mismatches']}**",
     f"- strict phone sequence mismatched utterances: **{summary['phone_sequence_mismatched_utterances']}** (tokens: {summary['phone_sequence_mismatched_tokens']})",
     f"- tone token counts: {summary['tone_tokens']}", "",
     "## By accent", "",
     "| accent | utts | hours | phones | zero | speech cov | union cov | gap(s) | overlap(s) | word bad | phone bad | issues |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for k, v in sorted(by_accent.items()):
    R.append(f"| {k} | {v['utterances']} | {v['hours']} | {v['phones']} | {v['zero']} | {v['mean_speech_coverage']} | "
             f"{v['mean_timeline_union_coverage']} | {v['mean_gap_sec']} | {v['mean_overlap_sec']} | {v['word_seq_mismatch_utts']} | "
             f"{v['phone_seq_mismatch_utts']} | {v['issues']} |")
R += ["", "## Notes", "",
      "- `timeline_union_cov` is the union length of all phone intervals (including silence) divided by audio duration; it is not the sum of durations.",
      "- `gap_total` = leading + internal + trailing uncovered time; `overlap_total` is the summed overlap of intervals.",
      "- Word labels are compared exactly and in order to the `.lab` pinyin tokens.",
      "- For each word, the aligned phone tuple is compared exactly to the lexicon entry for that pinyin token.",
      "- This analysis does not rerun MFA and does not generate official duration."]
io.open(os.path.join(OUT, "alignment_report.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")
print(json.dumps({k: summary[k] for k in [
    "aligned", "issues", "mean_speech_coverage", "mean_timeline_union_coverage",
    "mean_gap_sec", "total_gap_sec", "mean_overlap_sec", "total_overlap_sec",
    "word_sequence_mismatches", "phone_sequence_mismatched_utterances",
    "phone_sequence_mismatched_tokens"]}, ensure_ascii=False, indent=2))
