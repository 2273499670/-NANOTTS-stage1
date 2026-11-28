import json
import random

import torch
from torch.utils.data import Dataset

from training.preprocessing.audio import load_audio, mel_spectrogram
from training.text.vocab import PhonemeVocab
from training.utils import resolve_path


class MultiSpeakerDataset(Dataset):
    """MFA-supervised acoustic data, or audio-only data for the vocoder."""

    def __init__(
        self, manifest_path, alignment_path, vocab=None, sample_rate=24000,
        n_fft=1024, hop_length=256, win_length=1024, n_mels=80,
        fmin=0, fmax=12000, split_path=None, allowed_sets=None,
        require_alignment=True, speaker_ids=None,
    ):
        with open(manifest_path, "r", encoding="utf-8") as stream:
            all_items = [json.loads(line) for line in stream if line.strip()]
        if split_path and allowed_sets:
            with open(split_path, "r", encoding="utf-8-sig") as stream:
                split = json.load(stream)
            wanted = set(allowed_sets)
            keep = {uid for uid, name in split.get("utterance", {}).items() if name in wanted}
            all_items = [item for item in all_items if item["id"] in keep]

        alignments = {}
        if alignment_path and alignment_path != "none" and __import__("os").path.exists(alignment_path):
            with open(alignment_path, "r", encoding="utf-8") as stream:
                alignments = {
                    row["id"]: row for row in (json.loads(line) for line in stream if line.strip())
                }
        if require_alignment:
            missing = [item["id"] for item in all_items if item["id"] not in alignments]
            if missing:
                raise ValueError(
                    f"{len(missing)} selected utterances lack MFA duration records; "
                    f"examples={missing[:10]}. No uniform-duration fallback is allowed."
                )

        self.items = []
        phone_inventory = set()
        for item in all_items:
            alignment = alignments.get(item["id"])
            item = dict(item)
            if alignment is None:
                if require_alignment:
                    continue
                item["_phones"] = ["<audio>"]
                item["_durations"] = [1]
                item["_mel_frames"] = None
            else:
                phones = alignment.get("phones", [])
                labels = [phone.get("mapped", phone.get("label")) for phone in phones]
                durations = [int(phone.get("frames", 0)) for phone in phones]
                if not labels or len(labels) != len(durations) or any(not label for label in labels):
                    raise ValueError(f"invalid phone sequence for {item['id']}")
                if any(duration <= 0 for duration in durations):
                    raise ValueError(f"non-positive phone duration for {item['id']}")
                if sum(durations) != int(alignment["mel_frames"]):
                    raise ValueError(f"duration sum mismatch for {item['id']}")
                item["_phones"] = labels
                item["_durations"] = durations
                item["_mel_frames"] = int(alignment["mel_frames"])
            phone_inventory.update(item["_phones"])
            self.items.append(item)

        if not self.items:
            raise ValueError(f"empty dataset after alignment filtering: {manifest_path}")
        self.vocab = vocab or PhonemeVocab(sorted(phone_inventory))
        self.speakers = list(speaker_ids) if speaker_ids is not None else sorted(
            {item["speaker"] for item in self.items}
        )
        self.spk2id = {speaker: index for index, speaker in enumerate(self.speakers)}
        unknown_speakers = sorted({item["speaker"] for item in self.items} - set(self.speakers))
        if unknown_speakers:
            raise ValueError(f"dataset contains speakers absent from training speaker table: {unknown_speakers[:10]}")
        self.sample_rate = sample_rate
        self.mel_kwargs = dict(
            sample_rate=sample_rate, n_fft=n_fft, hop_length=hop_length,
            win_length=win_length, n_mels=n_mels, fmin=fmin, fmax=fmax,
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
        phoneme_ids = self.vocab.encode(item["_phones"])
        if any(index == self.vocab.stoi[self.vocab.UNK] for index in phoneme_ids):
            raise ValueError(f"unknown phone in aligned sample {item['id']}")
        if item["_mel_frames"] is not None and mel.size(0) != item["_mel_frames"]:
            raise ValueError(
                f"mel frame mismatch for {item['id']}: computed={mel.size(0)} "
                f"alignment={item['_mel_frames']}; check trim offsets / hop convention"
            )
        if item["_mel_frames"] is not None and sum(item["_durations"]) != mel.size(0):
            raise ValueError(f"duration sum does not match mel frames for {item['id']}")
        return {
            "id": item["id"],
            "phoneme_ids": torch.tensor(phoneme_ids, dtype=torch.long),
            "durations": torch.tensor(item["_durations"], dtype=torch.long),
            "mel": mel,
            "wav": wav,
            "speaker_id": self.spk2id[item["speaker"]],
        }


def collate_fn(batch):
    batch_size = len(batch)
    max_ph = max(len(row["phoneme_ids"]) for row in batch)
    max_mel = max(row["mel"].size(0) for row in batch)
    n_mels = batch[0]["mel"].size(1)
    max_wav = max(row["wav"].size(0) for row in batch)

    phoneme_ids = torch.zeros(batch_size, max_ph, dtype=torch.long)
    phoneme_mask = torch.zeros(batch_size, max_ph)
    durations = torch.zeros(batch_size, max_ph, dtype=torch.long)
    mels = torch.zeros(batch_size, max_mel, n_mels)
    mel_mask = torch.zeros(batch_size, max_mel)
    wavs = torch.zeros(batch_size, max_wav)
    speaker_id = torch.tensor([row["speaker_id"] for row in batch], dtype=torch.long)

    for index, row in enumerate(batch):
        n = len(row["phoneme_ids"])
        phoneme_ids[index, :n] = row["phoneme_ids"]
        phoneme_mask[index, :n] = 1.0
        durations[index, :n] = row["durations"]
        m = row["mel"].size(0)
        mels[index, :m] = row["mel"]
        mel_mask[index, :m] = 1.0
        w = row["wav"].size(0)
        wavs[index, :w] = row["wav"]

    return {
        "ids": [row["id"] for row in batch],
        "phoneme_ids": phoneme_ids,
        "phoneme_mask": phoneme_mask,
        "durations": durations,
        "mel": mels,
        "mel_mask": mel_mask,
        "wav": wavs,
        "speaker_id": speaker_id,
    }


class LengthBucketBatchSampler(torch.utils.data.Sampler):
    def __init__(self, lengths, batch_size, shuffle=True, seed=0, bucket_mult=10):
        self.lengths = list(lengths)
        self.batch_size = batch_size
        self.shuffle = shuffle
        self.seed = seed
        self.bucket_mult = max(1, bucket_mult)
        self.epoch = 0

    def set_epoch(self, epoch):
        self.epoch = int(epoch)

    def __iter__(self):
        rng = random.Random(self.seed + self.epoch)
        order = sorted(range(len(self.lengths)), key=lambda index: self.lengths[index])
        chunk = self.batch_size * self.bucket_mult
        buckets = [order[index:index + chunk] for index in range(0, len(order), chunk)]
        if self.shuffle:
            rng.shuffle(buckets)
        for bucket in buckets:
            if self.shuffle:
                rng.shuffle(bucket)
            for index in range(0, len(bucket), self.batch_size):
                batch = bucket[index:index + self.batch_size]
                if len(batch) == self.batch_size:
                    yield batch

    def __len__(self):
        return len(self.lengths) // self.batch_size


def build_dataset(cfg, **overrides):
    kwargs = dict(
        alignment_path=cfg["data"].get("alignment_manifest", "data/alignment.jsonl"),
        sample_rate=cfg["sample_rate"], n_fft=cfg["n_fft"],
        hop_length=cfg["hop_length"], win_length=cfg["win_length"],
        n_mels=cfg["n_mels"], fmin=cfg["fmin"], fmax=cfg["fmax"],
        split_path=cfg["data"].get("split"),
        allowed_sets=cfg["data"].get("train_sets"),
        require_alignment=cfg["data"].get("require_alignment", True),
    )
    kwargs.update(overrides)
    return MultiSpeakerDataset(cfg["data"]["manifest"], **kwargs)
