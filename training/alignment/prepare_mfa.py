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
        description="Build an MFA corpus; corpus_pinyin uses AISHELL-3 spoken pronunciation"
    )
    parser.add_argument("--manifest", default="data/processed/manifest_norm.jsonl")
    parser.add_argument("--out-dir", default="data/mfa/corpus_pinyin")
    parser.add_argument(
        "--text-mode", choices=("corpus_pinyin", "char"), default="corpus_pinyin",
        help="corpus_pinyin uses manifest pinyin_tokens; char is an explicit legacy alternative",
    )
    parser.add_argument("--split", default=None, help="split json to filter utterances")
    parser.add_argument(
        "--set", default=None,
        help="utterance set to keep (train/seenval/val/test/unseen_text)",
    )
    parser.add_argument("--copy", action="store_true", help="copy wavs instead of linking")
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    with open(args.manifest, "r", encoding="utf-8") as f:
        items = [json.loads(line) for line in f if line.strip()]

    if args.split and args.set:
        with open(args.split, "r", encoding="utf-8-sig") as f:
            split = json.load(f)
        keep = {uid for uid, name in split["utterance"].items() if name == args.set}
        items = [it for it in items if it["id"] in keep]
    if args.limit:
        items = items[: args.limit]

    os.makedirs(args.out_dir, exist_ok=True)
    written = 0
    skipped_missing_wav = 0
    skipped_missing_text = 0
    skipped_missing_pronunciation = 0
    link_kinds = {}

    for item in items:
        wav = resolve_path(item.get("wav", ""))
        text = item.get("text", "")
        if not wav or not os.path.exists(wav):
            skipped_missing_wav += 1
            continue
        if not normalize_text(text):
            skipped_missing_text += 1
            continue

        if args.text_mode == "corpus_pinyin":
            lab = _lab_corpus_pinyin(item)
            if not lab:
                skipped_missing_pronunciation += 1
                continue
        else:
            lab = _lab_char(text)
            if not lab:
                skipped_missing_text += 1
                continue

        speaker_dir = os.path.join(args.out_dir, item.get("speaker", "unknown"))
        os.makedirs(speaker_dir, exist_ok=True)
        kind = _link_or_copy(wav, os.path.join(speaker_dir, item["id"] + ".wav"), args.copy)
        link_kinds[kind] = link_kinds.get(kind, 0) + 1
        with open(os.path.join(speaker_dir, item["id"] + ".lab"), "w", encoding="utf-8") as f:
            f.write(lab)
        written += 1

    print(f"prepared {written} utterances, skipped missing wav={skipped_missing_wav}, "
          f"text={skipped_missing_text}, corpus pronunciation={skipped_missing_pronunciation}")
    print(f"text_mode={args.text_mode} link={link_kinds}")
    print("next: mfa align <corpus> data/mfa/m4_p1/lexicon/corpus_pinyin_ipa.dict "
          "mandarin_mfa <aligned_out> --ignore_oovs --no_tokenization --num_jobs 2")


if __name__ == "__main__":
    main()
