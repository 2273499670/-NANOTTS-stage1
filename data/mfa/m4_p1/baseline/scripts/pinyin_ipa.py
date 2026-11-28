import io, os, re
from collections import Counter, defaultdict

CHAO = set("˥˦˧˨˩")
TONE2CHAO = {"1": "˥", "2": "˧˥", "3": "˨˩˦", "4": "˥˩", "5": ""}
INITIALS = ["zh", "ch", "sh", "b", "p", "m", "f", "d", "t", "n", "l", "g", "k", "h",
            "j", "q", "x", "r", "z", "c", "s"]
INITIAL_IPA = {"b": "p", "p": "pʰ", "m": "m", "f": "f", "d": "t", "t": "tʰ", "n": "n",
               "l": "l", "g": "k", "k": "kʰ", "h": "x", "j": "tɕ", "q": "tɕʰ", "x": "ɕ",
               "zh": "ʈʂ", "ch": "ʈʂʰ", "sh": "ʂ", "r": "ʐ", "z": "ts", "c": "tsʰ", "s": "s"}

def norm(s): return s.replace("ü", "v").replace("u:", "v").lower()
def base(s): return re.sub(r"\d$", "", s)
def syl_tone(s):
    m = re.search(r"(\d)$", s); return m.group(1) if m else "5"

def ipa_tone(phones):
    t = "".join(c for c in "".join(phones) if c in CHAO)
    return {"˥": "1", "˧˥": "2", "˨˩˦": "3", "˥˩": "4"}.get(t, "5")

def replace_tone(phones, target):
    phones = list(phones)
    out = []
    nuc_idx = None
    for i, p in enumerate(phones):
        if any(c in CHAO for c in p):
            nuc_idx = len(out)
            out.append("".join(c for c in p if c not in CHAO))
        else:
            out.append(p)
    if target != "5":
        if nuc_idx is None:
            return None
        out[nuc_idx] += TONE2CHAO[target]
    return out

def split_initial(syl):
    s = base(syl)
    for ini in INITIALS:
        if s.startswith(ini):
            return ini, s[len(ini):]
    if s.startswith("y"): return "y", s[1:]
    if s.startswith("w"): return "w", s[1:]
    return "", s

def build(dict_path):
    exact = defaultdict(Counter)
    variants = defaultdict(Counter)
    with io.open(dict_path, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2: continue
            w = parts[0]
            if len(w) != 1 or not ("\u4e00" <= w <= "\u9fff"): continue
            ph = tuple(parts[-1].split())
            if not ph: continue
            weight = float(parts[1]) if len(parts) >= 3 and re.match(r"^\d+(\.\d+)?$", parts[1]) else 1.0
            from pypinyin import Style, lazy_pinyin
            py = lazy_pinyin(w, style=Style.TONE3, neutral_tone_with_five=True, errors="ignore")
            if not py: continue
            syl = norm(py[0])
            if ipa_tone(ph) == syl_tone(syl):
                exact[syl][ph] += weight
            variants[base(syl)][ph] += weight
    syl_map = {s: c.most_common(1)[0][0] for s, c in exact.items()}
    return syl_map, variants

EXTRAS = {
    "zhei4": ["ʈʂ", "ej˥˩"], "shei2": ["ʂ", "ej˧˥"], "shei1": ["ʂ", "ej˥"],
    "dei3": ["t", "ej˨˩˦"], "dei2": ["t", "ej˧˥"], "dei5": ["t", "ej"],
    "den1": ["t", "ə˥", "n"], "den2": ["t", "ə˧˥", "n"], "den3": ["t", "ə˨˩˦", "n"],
    "fo2": ["f", "o˧˥"], "lo5": ["l", "o"], "jv4": ["tɕ", "y˥˩"],
    "din4": ["t", "i˥˩", "n"], "eng2": ["ʔ", "ə˧˥", "ŋ"], "eng4": ["ʔ", "ə˥˩", "ŋ"],
}

def ipa_for(syl, syl_map, variants):
    syl = norm(syl)
    if syl in syl_map:
        return list(syl_map[syl])
    if syl in EXTRAS:
        return list(EXTRAS[syl])
    b = base(syl); t = syl_tone(syl)
    # erhua: Xr -> X + ɻ (e.g. kuair4 -> kuai4 + ɻ)
    if b.endswith("r"):
        stem = b[:-1] + t
        stem_ipa = ipa_for(stem, syl_map, variants)
        if stem_ipa:
            return stem_ipa + ["ɻ"]
    cands = list(variants.get(b, {}).items())
    if not cands:
        return None
    ini, _ = split_initial(syl)
    if ini in INITIAL_IPA:
        exp = INITIAL_IPA[ini]
        filt = [(ph, n) for ph, n in cands if ph and ph[0] == exp]
        if filt: cands = filt
    elif ini in ("y", "w", ""):
        pref = [(ph, n) for ph, n in cands if ph and ph[0] in ("j", "w", "ɥ", "ʔ", "i", "u", "y", "o", "a", "ə", "e")]
        if pref: cands = pref
    cands.sort(key=lambda x: -x[1])
    for ph, _ in cands:
        rep = replace_tone(list(ph), t)
        if rep: return rep
    return None

if __name__ == "__main__":
    DICT = r"C:\Users\61522\RiderProjects\NANO_TTS\data\mfa\mandarin_china_mfa.dict"
    sm, var = build(DICT)
    for s in "chu1 chu2 si4 e4 ca2 sen3 shen3 you2 wo2 shi4 zhe4 xia4 ke3 ma2 fan2 le5 de5 yi4 lun4 qi2 zhou1 nv3 lve4".split():
        print(s, "->", ipa_for(s, sm, var))
    print("exact syllables", len(sm))
