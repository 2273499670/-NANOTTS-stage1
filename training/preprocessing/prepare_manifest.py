import argparse
import json
import os


def build_manifest(metadata_path, wav_dir, out_path):
    rows = []
    with open(metadata_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = [p.strip() for p in line.split("|")]
            if len(parts) == 2:
                uid, speaker, text = parts[0], "default", parts[1]
            elif len(parts) >= 3:
                uid, speaker, text = parts[0], parts[1], parts[2]
            else:
                continue
            wav_path = os.path.join(wav_dir, uid + ".wav")
            if not os.path.exists(wav_path):
                continue
            rows.append(
                {"id": uid, "speaker": speaker, "text": text, "wav": wav_path}
            )

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} entries to {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Build NANOTTS training manifest")
    parser.add_argument("--metadata", required=True)
    parser.add_argument("--wav-dir", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    build_manifest(args.metadata, args.wav_dir, args.out)


if __name__ == "__main__":
    main()
