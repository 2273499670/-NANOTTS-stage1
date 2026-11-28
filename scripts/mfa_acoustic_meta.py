import glob
import json
import zipfile

paths = glob.glob("/home/neo/Documents/MFA/pretrained_models/acoustic/*.zip")
for path in paths:
    print("ZIP", path)
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if name.endswith(".json") and ("meta" in name or "alignment" in name):
                try:
                    data = json.loads(z.read(name))
                except Exception as exc:
                    print("  ", name, "parse error", exc)
                    continue
                keys = {k: data[k] for k in (
                    "name", "version", "sample_rate", "features", "phone_set_type",
                    "architecture", "frame_shift",
                ) if k in data}
                print("  ", name, json.dumps(keys, ensure_ascii=False))
