import torch
import torch.nn as nn


class ConvBlock(nn.Module):
    def __init__(self, channels, kernel_size=5, dilation=1):
        super().__init__()
        padding = (kernel_size - 1) // 2 * dilation
        self.conv = nn.Conv1d(
            channels, channels, kernel_size, padding=padding, dilation=dilation
        )
        self.norm = nn.LayerNorm(channels)
        self.act = nn.GELU()

    def forward(self, x, mask=None):
        residual = x
        y = self.conv(x)
        y = self.norm(y.transpose(1, 2)).transpose(1, 2)
        y = self.act(y + residual)
        if mask is not None:
            y = y * mask.unsqueeze(1)
        return y


class NanoTextEncoder(nn.Module):
    def __init__(self, vocab_size, hidden_dim=256, num_layers=4, kernel_size=5, dropout=0.1):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, hidden_dim, padding_idx=0)
        self.dropout = nn.Dropout(dropout)
        self.blocks = nn.ModuleList(
            [ConvBlock(hidden_dim, kernel_size) for _ in range(num_layers)]
        )

    def forward(self, phoneme_ids, mask=None):
        x = self.embedding(phoneme_ids).transpose(1, 2)
        x = self.dropout(x)
        for block in self.blocks:
            x = block(x, mask)
        return x.transpose(1, 2)
