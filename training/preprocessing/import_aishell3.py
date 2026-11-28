import argparse
import json
import os
import re

CJK = re.compile(r"[\u4e00-\u9fff]")
SPEAKER_PATTERN = re.compile(r"^SSB\d+$")


def _split(line):
    for delimiter in ("|", "\t"):
        if delimiter in line:
            return [p.strip() for p in line.split(delimiter)]
    return [p.strip() for p in re.split(r"\s{2,}", line.strip())]


def _pick_text(parts):
    # AISHELL-3 content.txt interleaves hanzi and pinyin: "广 guang3 州 zhou1 ...".
    # Keep only the CJK characters to obtain clean Chinese text.
    return "".join(CJK.findall(" ".join(parts)))


def _pick_speaker(parts, wav_path):
    for part in parts[1:]:
        if SPEAKER_PATTERN.match(part):
            return part
    return os.path.basename(os.path.dirname(wav_path))


def _index_wavs(root):
    index = {}
    for base, _, files in os.walk(root):
        for name in files:
            if name.endswith(".wav"):
                index.setdefault(name, os.path.join(base, name))
    return index


def _find_content_files(root):
    found = []
    for base, _, files in os.walk(root):
        if "content.txt" in files:
            found.append(os.path.join(base, "content.txt"))
    return found


def build_manifest(root, out_path, max_utterances=None, speakers=None,
                   limit_per_speaker=None):
    wav_index = _index_wavs(root)
    content_files = _find_content_files(root)
    if not content_files:
        raise FileNotFoundError(f"no content.txt found under {root}")
    print(f"indexed {len(wav_index)} wav files, {len(content_files)} content.txt")

    wanted = set(speakers) if speakers else None
    rows = []
    seen = set()
    per_speaker = {}

    for content_path in content_files:
        parts_norm = content_path.replace("\\", "/").split("/")
        subset = "test" if "test" in parts_norm else "train"
        with open(content_path, "r", encoding="utf-8-sig", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = _split(line)
                wav_name = os.path.basename(parts[0].replace("\\", "/"))
                if not wav_name.endswith(".wav"):
                    wav_name += ".wav"
                if wav_name in seen:
                    continue
                wav_path = wav_index.get(wav_name)
                if wav_path is None:
                    continue
                text = _pick_text(parts[1:])
                if not text:
                    continue
                speaker = _pick_speaker(parts, wav_path)
                if wanted is not None and speaker not in wanted:
                    continue
                if limit_per_speaker is not None:
                    count = per_speaker.get(speaker, 0)
                    if count >= limit_per_speaker:
                        continue
                seen.add(wav_name)
                per_speaker[speaker] = per_speaker.get(speaker, 0) + 1
                rows.append(
                    {
                        "id": os.path.splitext(wav_name)[0],
                        "speaker": speaker,
                        "text": text,
                        "wav": wav_path,
                        "subset": subset,
                    }
                )
                if max_utterances is not None and len(rows) >= max_utterances:
                    break
        if max_utterances is not None and len(rows) >= max_utterances:
            break

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(
        f"wrote {len(rows)} utterances, {len(per_speaker)} speakers -> {out_path}"
    )


def main():
    parser = argparse.ArgumentParser(description="Convert AISHELL-3 to NANOTTS manifest")
    parser.add_argument("--root", required=True, help="extracted data_aishell3 dir")
    parser.add_argument("--out", default="data/manifest.jsonl")
    parser.add_argument("--max-utterances", type=int, default=None)
    parser.add_argument("--limit-per-speaker", type=int, default=None)
    parser.add_argument(
        "--speakers", nargs="*", default=None, help="only keep these speaker ids"
    )
    args = parser.parse_args()
    build_manifest(
        args.root,
        args.out,
        max_utterances=args.max_utterances,
        speakers=args.speakers,
        limit_per_speaker=args.limit_per_speaker,
    )


if __name__ == "__main__":
    main()
