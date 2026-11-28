import io, os, json, shutil
ROOT = r"C:\Users\61522\RiderProjects\NANO_TTS"
SEL = os.path.join(ROOT, "data", "mfa", "m4_p1", "selection", "selection_1000.json")
MAN = os.path.join(ROOT, "data", "processed", "manifest_norm.jsonl")
LEX = os.path.join(ROOT, "data", "mfa", "m4_p1", "lexicon", "corpus_pinyin_ipa.dict")
OUT = os.path.join(ROOT, "data", "mfa", "m4_p1", "corpus")
os.makedirs(OUT, exist_ok=True)

sel = json.load(io.open(SEL, encoding="utf-8"))
lex = set()
with io.open(LEX, encoding="utf-8") as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        if p: lex.add(p[0])
man = {}
with io.open(MAN, encoding="utf-8") as f:
    for line in f:
        if line.strip():
            r = json.loads(line); man[r["id"]] = r

missing = set(); written = 0
for r in sel:
    uid = r["id"]; spk = r["speaker"]; toks = r["pinyin"]
    miss = [t for t in toks if t not in lex]
    missing.update(miss)
    if miss:
        print("WARN missing tokens", uid, miss)
    d = os.path.join(OUT, spk); os.makedirs(d, exist_ok=True)
    with io.open(os.path.join(d, uid + ".lab"), "w", encoding="utf-8") as f:
        f.write(" ".join(toks))
    src = man[uid]["wav"]; dst = os.path.join(d, uid + ".wav")
    if not os.path.exists(dst):
        try: os.link(src, dst)
        except OSError: shutil.copyfile(src, dst)
    written += 1
print("written", written, "missing tokens", sorted(missing))
