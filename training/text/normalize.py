import re

_KEEP = re.compile(r"[^\u4e00-\u9fffA-Za-z0-9]+")


def normalize_text(text):
    text = (text or "").strip()
    text = _KEEP.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()
