import argparse
import json

from training.evaluation import common


def main():
    parser = argparse.ArgumentParser(description="Unseen-speaker evaluation (reserved)")
    parser.add_argument("--manifest", default="data/processed/manifest_norm.jsonl")
    parser.add_argument("--split", default="data/splits/stage1_split.json")
    parser.add_argument("--set", default="val")
    args = parser.parse_args()

    split = common.load_split(args.split)
    manifest = common.load_manifest(args.manifest)
    ids = common.select_ids(split, {args.set})
    summary = common.summarize(manifest, ids)

    result = {
        "set": args.set,
        "summary": summary,
        "note": (
            "Reserved for the NanoSpeakerEncoder stage. The Stage-1 learnable "
            "speaker embedding table has no vector for unseen speakers, so these "
            "results must not be used to judge Stage-1 timbre quality."
        ),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
