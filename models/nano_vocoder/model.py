import torch
import torch.nn as nn
import torch.nn.functional as F


class ResBlock(nn.Module):
    def __init__(self, channels, kernel_size=3, dilation=(1, 3, 5)):
        super().__init__()
        self.convs = nn.ModuleList(
            [
                nn.Conv1d(
                    channels, channels, kernel_size,
                    padding=(kernel_size - 1) // 2 * d, dilation=d,
                )
                for d in dilation
            ]
        )

    def forward(self, x):
        for conv in self.convs:
            x = x + conv(F.leaky_relu(x, 0.1))
        return x


class NanoVocoder(nn.Module):
    """HiFi-GAN style mel-to-waveform generator. 24kHz, hop 256."""

    def __init__(
        self,
        n_mels=80,
        upsample_rates=(8, 8, 4),
        upsample_kernel_sizes=(16, 16, 8),
        upsample_initial_channel=256,
    ):
        super().__init__()
        self.num_kernels = 3
        self.conv_pre = nn.Conv1d(n_mels, upsample_initial_channel, 7, padding=3)
        self.ups = nn.ModuleList()
        self.resblocks = nn.ModuleList()
        ch = upsample_initial_channel
        for rate, k in zip(upsample_rates, upsample_kernel_sizes):
            self.ups.append(
                nn.ConvTranspose1d(
                    ch, ch // 2, k, stride=rate, padding=(k - rate) // 2,
                )
            )
            ch = ch // 2
            for _ in range(self.num_kernels):
                self.resblocks.append(ResBlock(ch))
        self.conv_post = nn.Conv1d(ch, 1, 7, padding=3)

    def forward(self, mel):
        x = self.conv_pre(mel)
        for i, up in enumerate(self.ups):
            x = F.leaky_relu(x, 0.1)
            x = up(x)
            start = i * self.num_kernels
            x = sum(self.resblocks[start + j](x) for j in range(self.num_kernels))
            x = x / self.num_kernels
        x = F.leaky_relu(self.conv_post(x), 0.1)
        return torch.tanh(x)
