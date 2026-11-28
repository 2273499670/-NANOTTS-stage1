import os
import re

_ITEM_SPLIT = re.compile(r"\n\s*item \[\d+\]:")
_NAME = re.compile(r'name = "(.*?)"')
_INTERVAL = re.compile(
    r'intervals \[\d+\]:\s*'
    r"xmin = ([0-9.eE+\-]+)\s*"
    r"xmax = ([0-9.eE+\-]+)\s*"
    r'text = "(.*?)"',
    re.DOTALL,
)


def parse_textgrid(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()
    tiers = {}
    for block in _ITEM_SPLIT.split(content)[1:]:
        name_match = _NAME.search(block)
        if not name_match:
            continue
        name = name_match.group(1)
        intervals = [
            (float(m.group(1)), float(m.group(2)), m.group(3))
            for m in _INTERVAL.finditer(block)
        ]
        tiers[name] = intervals
    return tiers


def phones_from_textgrid(path):
    tiers = parse_textgrid(path)
    for key in ("phones", "phone", "Phone", "Phones"):
        if key in tiers:
            return tiers[key]
    return next(iter(tiers.values()), [])


def find_textgrids(root):
    found = []
    for base, _, files in os.walk(root):
        for name in files:
            if name.lower().endswith(".textgrid"):
                found.append(os.path.join(base, name))
    return found
