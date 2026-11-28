import torch
import torch.nn as nn
import torch.nn.functional as F


class NanoSpeakerEncoder(nn.Module):
    """Maps a reference mel-spectrogram to an L2-normalized speaker embedding."""

    def __init__(self, n_mels=80, hidden_dim=256, spk_dim=256, num_layers=2):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv1d(n_mels, hidden_dim, 5, padding=2),
            nn.GELU(),
            nn.Conv1d(hidden_dim, hidden_dim, 5, padding=2),
            nn.GELU(),
        )
        self.gru = nn.GRU(
            hidden_dim, hidden_dim, num_layers=num_layers,
            batch_first=True, bidirectional=True,
        )
        self.proj = nn.Linear(hidden_dim * 2, spk_dim)

    def forward(self, mel, mask=None):
        x = self.conv(mel.transpose(1, 2)).transpose(1, 2)
        x, _ = self.gru(x)
        if mask is not None:
            m = mask.unsqueeze(-1).to(x.dtype)
            pooled = (x * m).sum(dim=1) / m.sum(dim=1).clamp(min=1.0)
        else:
            pooled = x.mean(dim=1)
        return F.normalize(self.proj(pooled), dim=-1)
