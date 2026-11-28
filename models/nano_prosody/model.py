import torch
import torch.nn as nn
import torch.nn.functional as F


class NanoProsodyPredictor(nn.Module):
    """Predicts per-phoneme duration (frames), log-pitch and energy."""

    def __init__(self, hidden_dim=256, spk_dim=256, dropout=0.1):
        super().__init__()
        self.spk_proj = nn.Linear(spk_dim, hidden_dim)
        self.input_proj = nn.Linear(hidden_dim * 2, hidden_dim)
        self.trunk = nn.Sequential(
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim),
            nn.GELU(),
        )
        self.dur_head = nn.Linear(hidden_dim, 1)
        self.pitch_head = nn.Linear(hidden_dim, 1)
        self.energy_head = nn.Linear(hidden_dim, 1)

    def forward(self, text_hidden, speaker_emb):
        spk = self.spk_proj(speaker_emb)
        spk = spk.unsqueeze(1).expand(-1, text_hidden.size(1), -1)
        x = self.trunk(self.input_proj(torch.cat([text_hidden, spk], dim=-1)))
        duration = F.softplus(self.dur_head(x)).squeeze(-1)
        pitch = self.pitch_head(x).squeeze(-1)
        energy = self.energy_head(x).squeeze(-1)
        return {"duration": duration, "pitch": pitch, "energy": energy}
