import argparse
import json
import os
import shutil

from training.text.normalize import normalize_text
from training.utils import resolve_path


def _lab_char(text):
    return " ".join(ch for ch in normalize_text(text) if "\u4e00" <= ch <= "\u9fff")


def _lab_corpus_pinyin(item):
    tokens = item.get("pinyin_tokens") or []
    if not isinstance(tokens, list) or not tokens:
        return ""
    clean = []
    for token in tokens:
        value = str(token).strip().lower()
        if not value or any("\u4e00" <= ch <= "\u9fff" for ch in value):
            return ""
        clean.append(value)
    return " ".join(clean)


def _link_or_copy(src, dst, copy):
    if os.path.exists(dst):
        return "exists"
    if copy:
        shutil.copyfile(src, dst)
        return "copy"
    try:
        os.link(os.path.abspath(src), dst)
        return "hardlink"
    except OSError:
        pass
    try:
        os.symlink(os.path.abspath(src), dst)
        return "symlink"
    except (OSError, NotImplementedError):
        shutil.copyfile(src, dst)
        return "copy"


def main():
    parser = argparse.ArgumentParser(
        description="Build MFA corpus; corpus_pinyin uses AISHELL-3 spoken pronunciation"
    )
    parser.add_argument("--manifest", default="data/processed/manifest_norm.jsonl")
    parser.add_argument("--out-dir", default="data/mfa/corpus_pinyin")
    parser.add_argument(
        "--text-mode", choices=("corpus_pinyin", "char"), default="corpus_pinyin",
        help="corpus_pinyin uses manifest pinyin_tokens; char is an explicit legacy alternative",
    )
    parser.add_argument("--split", default=None)
    parser.add_argument("--set", default=None)
    parser.add_argument("--copy", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--allow-skips", action="store_true",
                        help="diagnostic-only: permit missing WAV/text/pronunciation records")
    args = parser.parse_args()

    with open(args.manifest, "r", encoding="utf-8") as stream:
        items = [json.loads(line) for line in stream if line.strip()]
    if args.split and args.set:
        with open(args.split, "r", encoding="utf-8-sig") as stream:
            split = json.load(stream)
        keep = {uid for uid, name in split["utterance"].items() if name == args.set}
        items = [item for item in items if item["id"] in keep]
    if args.limit:
        items = items[:args.limit]

    invalid = []
    prepared = []
    for item in items:
        wav = resolve_path(item.get("wav", ""))
        if not wav or not os.path.exists(wav):
            invalid.append((item["id"], "missing_wav"))
            continue
        if not normalize_text(item.get("text", "")):
            invalid.append((item["id"], "empty_text"))
            continue
        lab = _lab_corpus_pinyin(item) if args.text_mode == "corpus_pinyin" else _lab_char(item.get("text", ""))
        if not lab:
            invalid.append((item["id"], "missing_corpus_pronunciation" if args.text_mode == "corpus_pinyin" else "empty_char_lab"))
            continue
        prepared.append((item, wav, lab))

    if invalid and not args.allow_skips:
        counts = {}
        for _, reason in invalid:
            counts[reason] = counts.get(reason, 0) + 1
        raise SystemExit(
            f"refusing partial MFA corpus: {len(invalid)} invalid manifest rows {counts}; "
            f"inspect manifest or use --allow-skips only for diagnostic subsets"
        )
    if not prepared:
        raise ValueError("no valid utterances to prepare")

    os.makedirs(args.out_dir, exist_ok=True)
    link_kinds = {}
    for item, wav, lab in prepared:
        speaker_dir = os.path.join(args.out_dir, item.get("speaker", "unknown"))
        os.makedirs(speaker_dir, exist_ok=True)
        kind = _link_or_copy(wav, os.path.join(speaker_dir, item["id"] + ".wav"), args.copy)
        link_kinds[kind] = link_kinds.get(kind, 0) + 1
        with open(os.path.join(speaker_dir, item["id"] + ".lab"), "w", encoding="utf-8") as stream:
            stream.write(lab)

    print(f"prepared {len(prepared)} utterances; invalid={len(invalid)}; links={link_kinds}")
    print(f"text_mode={args.text_mode}")
    print("next: mfa align <corpus> data/mfa/m4_p1/lexicon/corpus_pinyin_ipa.dict "
          "mandarin_mfa <aligned_out> --ignore_oovs --no_tokenization --num_jobs 2")


if __name__ == "__main__":
    main()
