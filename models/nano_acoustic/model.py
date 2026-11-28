import torch
import torch.nn as nn
import torch.nn.functional as F


def length_regulate(x, durations):
    """Expand phoneme-level features [B, T, C] by per-phoneme frame durations [B, T]."""
    outputs = []
    for i in range(x.size(0)):
        reps = durations[i].clamp(min=1).long()
        outputs.append(torch.repeat_interleave(x[i], reps, dim=0))
    padded = nn.utils.rnn.pad_sequence(outputs, batch_first=True)
    return padded


class ResidualConv(nn.Module):
    def __init__(self, channels, kernel_size=5, dilation=1):
        super().__init__()
        padding = (kernel_size - 1) // 2 * dilation
        self.conv = nn.Conv1d(
            channels, channels, kernel_size, padding=padding, dilation=dilation
        )
        self.norm = nn.LayerNorm(channels)

    def forward(self, x):
        residual = x
        y = self.conv(x)
        y = self.norm(y.transpose(1, 2)).transpose(1, 2)
        return F.gelu(y + residual)


class NanoAcousticDecoder(nn.Module):
    """Non-autoregressive mel decoder conditioned on text, prosody and speaker."""

    def __init__(self, hidden_dim=256, spk_dim=256, n_mels=80, num_layers=4, dropout=0.1):
        super().__init__()
        self.spk_proj = nn.Linear(spk_dim, hidden_dim)
        self.in_proj = nn.Linear(hidden_dim + 2 + hidden_dim, hidden_dim)
        self.dropout = nn.Dropout(dropout)
        self.blocks = nn.ModuleList(
            [ResidualConv(hidden_dim, dilation=2 ** (i % 3)) for i in range(num_layers)]
        )
        self.out = nn.Linear(hidden_dim, n_mels)

    def forward(self, text_hidden, durations, pitch, energy, speaker_emb):
        feats = torch.cat(
            [text_hidden, pitch.unsqueeze(-1), energy.unsqueeze(-1)], dim=-1
        )
        feats = length_regulate(feats, durations)
        b, t, _ = feats.shape
        spk = self.spk_proj(speaker_emb).unsqueeze(1).expand(-1, t, -1)
        x = torch.cat([feats, spk], dim=-1)
        x = self.dropout(self.in_proj(x)).transpose(1, 2)
        for block in self.blocks:
            x = block(x)
        return self.out(x.transpose(1, 2)).transpose(1, 2)
