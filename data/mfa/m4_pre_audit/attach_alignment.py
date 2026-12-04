import argparse, json, io

def main():
    ap = argparse.ArgumentParser(description="Attach MFA phone boundaries to the 200-review bundle")
    ap.add_argument("--bundle", default="review_bundle.json")
    ap.add_argument("--alignment", required=True, help="alignment.jsonl from convert_duration")
    ap.add_argument("--out", default="review_bundle.json")
    args = ap.parse_args()

    with io.open(args.bundle, encoding="utf-8") as f:
        bundle = json.load(f)
    aln = {}
    with io.open(args.alignment, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                aln[r["id"]] = r

    attached = 0
    for item in bundle:
        rec = aln.get(item["id"])
        if not rec:
            continue
        item["mfa_phones"] = [
            {"label": p["label"], "start": p["start"], "end": p["end"],
             "frames": p.get("frames")}
            for p in rec.get("phones", [])
        ]
        item["phones_available"] = bool(item["mfa_phones"])
        item["mel_frames"] = rec.get("mel_frames")
        item.setdefault("human_phones", [])
        item.setdefault("human_boundaries", [])
        attached += 1

    with io.open(args.out, "w", encoding="utf-8") as f:
        json.dump(bundle, f, ensure_ascii=False, indent=2)
    print(f"attached phones to {attached}/{len(bundle)} items -> {args.out}")

if __name__ == "__main__":
    main()
