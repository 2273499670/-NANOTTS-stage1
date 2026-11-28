from pypinyin import Style, lazy_pinyin

from .normalize import normalize_text


def chinese_to_phonemes(text):
    text = normalize_text(text)
    if not text:
        return []
    initials = lazy_pinyin(text, style=Style.INITIALS, strict=False)
    finals = lazy_pinyin(text, style=Style.FINALS_TONE3, strict=False)
    tokens = []
    for initial, final in zip(initials, finals):
        if initial:
            tokens.append(initial)
        if final:
            tokens.append(final)
    return tokens
