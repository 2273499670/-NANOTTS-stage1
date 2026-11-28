import torch
import torch.nn.functional as F


def masked_mel_l1(pred, target, mask):
    m = mask.unsqueeze(-1)
    diff = (pred - target).abs() * m
    return diff.sum() / (m.sum() * pred.size(-1)).clamp(min=1.0)


def masked_mse(pred, target, mask):
    m = mask.unsqueeze(-1)
    diff = (pred - target) ** 2 * m
    return diff.sum() / (m.sum() * pred.size(-1)).clamp(min=1.0)


def duration_l1(pred, target, mask):
    diff = (pred - target).abs() * mask
    return diff.sum() / mask.sum().clamp(min=1.0)


def feature_l1(pred, target, mask):
    diff = (pred - target).abs() * mask
    return diff.sum() / mask.sum().clamp(min=1.0)
