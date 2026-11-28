import argparse
import json
import os
import re

CJK = re.compile(r"[\u4e00-\u9fff]")
SPEAKER_PATTERN = re.compile(r"^SSB\d+$")


def _split(line):
    for delimiter in ("|", "\t"):
        if delimiter in line:
            return [part.strip() for part in line.split(delimiter)]
    return [part.strip() for part in re.split(r"\s{2,}", line.strip())]


def _pick_text(parts):
    return "".join(CJK.findall(" ".join(parts)))


def _parse_word_pronunciations(parts):
    # The optional speaker column is metadata, not a word/pinyin pair.
    parts = [part for part in parts if not SPEAKER_PATTERN.match(part)]
    tokens = " ".join(parts).split()
    pairs, pinyin_tokens = [], []
    for index in range(0, len(tokens) - 1, 2):
        word, pronunciation = tokens[index], tokens[index + 1]
        if not word or not CJK.fullmatch(word):
            continue
        if not pronunciation or CJK.search(pronunciation):
            continue
        syllables = [
            token.strip().lower()
            for token in re.split(r"[,，;；]+", pronunciation)
            if token.strip()
        ]
        if not syllables:
            continue
        pairs.append({
            "text": word,
            "pinyin": pronunciation.lower(),
            "pinyin_tokens": syllables,
        })
        pinyin_tokens.extend(syllables)
    return pairs, pinyin_tokens


def _pick_speaker(parts, wav_path):
    for part in parts[1:]:
        if SPEAKER_PATTERN.match(part):
            return part
    return os.path.basename(os.path.dirname(wav_path))


def _index_wavs(root):
    index = {}
    for base, _, files in os.walk(root):
        for name in files:
            if name.lower().endswith(".wav"):
                index.setdefault(name, os.path.join(base, name))
    return index


def _find_content_files(root):
    return [
        os.path.join(base, "content.txt")
        for base, _, files in os.walk(root)
        if "content.txt" in files
    ]


def build_manifest(root, out_path, max_utterances=None, speakers=None, limit_per_speaker=None):
    wav_index = _index_wavs(root)
    content_files = _find_content_files(root)
    if not content_files:
        raise FileNotFoundError(f"no content.txt found under {root}")
    print(f"indexed {len(wav_index)} wav files, {len(content_files)} content.txt")

    wanted = set(speakers) if speakers else None
    rows, seen, per_speaker = [], set(), {}
    missing_pronunciation = 0

    for content_path in content_files:
        path_parts = content_path.replace("\\", "/").split("/")
        subset = "test" if "test" in path_parts else "train"
        with open(content_path, "r", encoding="utf-8-sig", errors="ignore") as stream:
            for line in stream:
                line = line.strip()
                if not line:
                    continue
                parts = _split(line)
                wav_name = os.path.basename(parts[0].replace("\\", "/"))
                if not wav_name.lower().endswith(".wav"):
                    wav_name += ".wav"
                if wav_name in seen:
                    continue
                wav_path = wav_index.get(wav_name)
                if wav_path is None:
                    continue

                content_parts = parts[1:]
                text = _pick_text(content_parts)
                if not text:
                    continue
                word_pronunciations, pinyin_tokens = _parse_word_pronunciations(content_parts)
                if not pinyin_tokens:
                    missing_pronunciation += 1

                speaker = _pick_speaker(parts, wav_path)
                if wanted is not None and speaker not in wanted:
                    continue
                if limit_per_speaker is not None and per_speaker.get(speaker, 0) >= limit_per_speaker:
                    continue

                seen.add(wav_name)
                per_speaker[speaker] = per_speaker.get(speaker, 0) + 1
                rows.append({
                    "id": os.path.splitext(wav_name)[0],
                    "speaker": speaker,
                    "text": text,
                    "wav": wav_path,
                    "subset": subset,
                    "word_pronunciations": word_pronunciations,
                    "pinyin_tokens": pinyin_tokens,
                    "pinyin_source": "aishell3_content.txt",
                    "pronunciation_status": "available" if pinyin_tokens else "missing",
                })
                if max_utterances is not None and len(rows) >= max_utterances:
                    break
        if max_utterances is not None and len(rows) >= max_utterances:
            break

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} utterances, {len(per_speaker)} speakers -> {out_path}")
    print(f"actual corpus pronunciation available: {len(rows)-missing_pronunciation}; missing: {missing_pronunciation}")


def main():
    parser = argparse.ArgumentParser(description="Convert AISHELL-3 to NANOTTS manifest")
    parser.add_argument("--root", required=True, help="extracted AISHELL-3 root")
    parser.add_argument("--out", default="data/manifest_corpus_pinyin.jsonl")
    parser.add_argument("--max-utterances", type=int, default=None)
    parser.add_argument("--limit-per-speaker", type=int, default=None)
    parser.add_argument("--speakers", nargs="*", default=None)
    args = parser.parse_args()
    build_manifest(
        args.root, args.out, max_utterances=args.max_utterances,
        speakers=args.speakers, limit_per_speaker=args.limit_per_speaker,
    )


if __name__ == "__main__":
    main()
