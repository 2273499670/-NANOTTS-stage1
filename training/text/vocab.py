class PhonemeVocab:
    PAD = "<pad>"
    UNK = "<unk>"

    def __init__(self, phonemes=None):
        self.itos = [self.PAD, self.UNK] + list(phonemes or [])
        self.stoi = {p: i for i, p in enumerate(self.itos)}

    def __len__(self):
        return len(self.itos)

    @property
    def pad_id(self):
        return self.stoi[self.PAD]

    def encode(self, phonemes):
        unk = self.stoi[self.UNK]
        return [self.stoi.get(p, unk) for p in phonemes]

    def decode(self, ids):
        return [self.itos[i] for i in ids]

    @classmethod
    def build(cls, texts):
        from .g2p import chinese_to_phonemes

        seen = set()
        for text in texts:
            seen.update(chinese_to_phonemes(text))
        return cls(sorted(seen))
