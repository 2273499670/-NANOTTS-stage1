import io, os, json, shutil, sys
from collections import Counter
sys.path.insert(0, r"C:\Users\61522\RiderProjects\NANO_TTS")
sys.path.insert(0, r"C:\Users\61522\AppData\Local\Temp\opencode")
from pinyin_ipa import build, ipa_for, norm

ROOT = r"C:\Users\61522\RiderProjects\NANO_TTS"
RAW = os.path.join(ROOT, "data", "raw")
SEL = os.path.join(ROOT, "data", "mfa", "m3_analysis", "m3_selection.json")
LEX = os.path.join(ROOT, "data", "mfa", "pinyin_lexicon", "corpus_pinyin_ipa.dict")
OUT = os.path.join(ROOT, "data", "mfa", "pinyin_pilot_200")
CORPUS = os.path.join(OUT, "corpus")
os.makedirs(CORPUS, exist_ok=True)

# content pinyin
entries = {}
for sub in ("train", "test"):
    p = os.path.join(RAW, sub, "content.txt")
    if not os.path.exists(p): continue
    with io.open(p, encoding="utf-8", errors="ignore") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2: continue
            uid = os.path.splitext(parts[0])[0]
            toks = parts[1].split()
            pairs = []
            for i in range(0, len(toks) - 1, 2):
                word, py = toks[i], toks[i + 1]
                if word and all("\u4e00" <= c <= "\u9fff" for c in word):
                    pairs.append((word, py))
            if pairs: entries[uid] = pairs

lex = set()
with io.open(LEX, encoding="utf-8") as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        if p: lex.add(p[0])

sel = json.load(io.open(SEL, encoding="utf-8"))
missing = Counter(); written = 0
for r in sel:
    uid = r["id"]; spk = r["speaker"]; pairs = entries.get(uid)
    if not pairs:
        missing["no_content"] += 1; continue
    py = [p for _, p in pairs]
    miss = [x for x in py if norm(x) not in lex]
    if miss:
        for x in miss: missing[norm(x)] += 1
        continue
    d = os.path.join(CORPUS, spk); os.makedirs(d, exist_ok=True)
    with io.open(os.path.join(d, uid + ".lab"), "w", encoding="utf-8") as f:
        f.write(" ".join(norm(x) for x in py))
    src = r["wav"]; dst = os.path.join(d, uid + ".wav")
    if not os.path.exists(dst):
        try: os.link(src, dst)
        except OSError: shutil.copyfile(src, dst)
    written += 1
print("selected", len(sel), "written", written, "missing syllables", dict(missing.most_common(20)))
