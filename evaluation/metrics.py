import numpy as np
import torch
import torch.nn.functional as F


def mel_cepstral_distortion(mel_ref, mel_gen):
    """MCD between two log-mel features [n_mels, T] (cropped to min length)."""
    t = min(mel_ref.size(-1), mel_gen.size(-1))
    diff = mel_ref[..., :t] - mel_gen[..., :t]
    return float((10.0 / np.log(10.0)) * torch.sqrt((diff ** 2).sum(dim=0)).mean())


def real_time_factor(audio_seconds, wall_seconds):
    if audio_seconds <= 0:
        return float("inf")
    return wall_seconds / audio_seconds


def speaker_similarity(emb_a, emb_b):
    return float(F.cosine_similarity(emb_a.flatten(), emb_b.flatten(), dim=0))


def duration_error(pred, target):
    return float((pred - target).abs().mean())
