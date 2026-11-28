import json
import random

import torch
from torch.utils.data import Dataset

from training.preprocessing.audio import load_audio, mel_spectrogram
from training.text.g2p import chinese_to_phonemes
from training.text.vocab import PhonemeVocab
from training.utils import resolve_path


class MultiSpeakerDataset(Dataset):
    def __init__(
        self,
        manifest_path,
        vocab=None,
        sample_rate=24000,
        n_fft=1024,
        hop_length=256,
        win_length=1024,
        n_mels=80,
        fmin=0,
        fmax=12000,
        split_path=None,
        allowed_sets=None,
    ):
        with open(manifest_path, "r", encoding="utf-8") as f:
            self.items = [json.loads(line) for line in f if line.strip()]
        if split_path and allowed_sets:
            with open(split_path, "r", encoding="utf-8-sig") as f:
                split = json.load(f)
            wanted = set(allowed_sets)
            keep = {
                uid for uid, name in split.get("utterance", {}).items() if name in wanted
            }
            self.items = [it for it in self.items if it["id"] in keep]
        if not self.items:
            raise ValueError(f"empty manifest: {manifest_path}")
        self.vocab = vocab or PhonemeVocab.build([it["text"] for it in self.items])
        self.speakers = sorted({it["speaker"] for it in self.items})
        self.spk2id = {s: i for i, s in enumerate(self.speakers)}
        self.sample_rate = sample_rate
        self.mel_kwargs = dict(
            sample_rate=sample_rate,
            n_fft=n_fft,
            hop_length=hop_length,
            win_length=win_length,
            n_mels=n_mels,
            fmin=fmin,
            fmax=fmax,
        )

    @property
    def vocab_size(self):
        return len(self.vocab)

    @property
    def num_speakers(self):
        return len(self.speakers)

    def __len__(self):
        return len(self.items)

    def __getitem__(self, index):
        item = self.items[index]
        wav = load_audio(resolve_path(item["wav"]), self.sample_rate)
        mel = mel_spectrogram(wav, **self.mel_kwargs)
        phoneme_ids = self.vocab.encode(chinese_to_phonemes(item["text"]))
        return {
            "id": item["id"],
            "phoneme_ids": torch.tensor(phoneme_ids, dtype=torch.long),
            "mel": mel,
            "wav": wav,
            "speaker_id": self.spk2id[item["speaker"]],
        }


def collate_fn(batch):
    batch_size = len(batch)
    max_ph = max(len(b["phoneme_ids"]) for b in batch)
    max_mel = max(b["mel"].size(0) for b in batch)
    n_mels = batch[0]["mel"].size(1)

    max_wav = max(b["wav"].size(0) for b in batch)

    phoneme_ids = torch.zeros(batch_size, max_ph, dtype=torch.long)
    phoneme_mask = torch.zeros(batch_size, max_ph)
    mels = torch.zeros(batch_size, max_mel, n_mels)
    mel_mask = torch.zeros(batch_size, max_mel)
    wavs = torch.zeros(batch_size, max_wav)
    speaker_id = torch.tensor([b["speaker_id"] for b in batch], dtype=torch.long)

    for i, b in enumerate(batch):
        n = len(b["phoneme_ids"])
        phoneme_ids[i, :n] = b["phoneme_ids"]
        phoneme_mask[i, :n] = 1.0
        m = b["mel"].size(0)
        mels[i, :m] = b["mel"]
        mel_mask[i, :m] = 1.0
        w = b["wav"].size(0)
        wavs[i, :w] = b["wav"]

    return {
        "phoneme_ids": phoneme_ids,
        "phoneme_mask": phoneme_mask,
        "mel": mels,
        "mel_mask": mel_mask,
        "wav": wavs,
        "speaker_id": speaker_id,
    }


class LengthBucketBatchSampler(torch.utils.data.Sampler):
    """Length-bucketed batch sampler to reduce padding within a batch."""

    def __init__(self, lengths, batch_size, shuffle=True, seed=0, bucket_mult=10):
        self.lengths = list(lengths)
        self.batch_size = batch_size
        self.shuffle = shuffle
        self.seed = seed
        self.bucket_mult = max(1, bucket_mult)

    def __iter__(self):
        rng = random.Random(self.seed)
        order = sorted(range(len(self.lengths)), key=lambda i: self.lengths[i])
        chunk = self.batch_size * self.bucket_mult
        buckets = [order[i:i + chunk] for i in range(0, len(order), chunk)]
        if self.shuffle:
            rng.shuffle(buckets)
        for bucket in buckets:
            if self.shuffle:
                rng.shuffle(bucket)
            for i in range(0, len(bucket), self.batch_size):
                yield bucket[i:i + self.batch_size]

    def __len__(self):
        n = len(self.lengths)
        return (n + self.batch_size - 1) // self.batch_size


def build_dataset(cfg, **overrides):
    kwargs = dict(
        sample_rate=cfg["sample_rate"],
        n_fft=cfg["n_fft"],
        hop_length=cfg["hop_length"],
        win_length=cfg["win_length"],
        n_mels=cfg["n_mels"],
        fmin=cfg["fmin"],
        fmax=cfg["fmax"],
        split_path=cfg["data"].get("split"),
        allowed_sets=cfg["data"].get("train_sets"),
    )
    kwargs.update(overrides)
    return MultiSpeakerDataset(cfg["data"]["manifest"], **kwargs)
