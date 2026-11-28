import argparse
import json

from training.evaluation import common


def main():
    parser = argparse.ArgumentParser(description="Unseen-text evaluation")
    parser.add_argument("--manifest", default="data/processed/manifest_norm.jsonl")
    parser.add_argument("--split", default="data/splits/stage1_split.json")
    parser.add_argument("--checkpoint", default=None)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--max-items", type=int, default=None)
    args = parser.parse_args()

    split = common.load_split(args.split)
    manifest = common.load_manifest(args.manifest)
    ids = split.get("unseen_text_ids", [])
    summary = common.summarize(manifest, ids)
    result = {"set": "unseen_text", "summary": summary}

    if args.checkpoint:
        result["metrics"] = common.evaluate_mel(
            args.checkpoint, manifest, ids, device=args.device, max_items=args.max_items
        )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
