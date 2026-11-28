import os

import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader

from models import NanoVocoder
from training.datasets.multispeaker import build_dataset, collate_fn


def train(cfg, device):
    training = cfg["training"]
    ds = build_dataset(cfg)
    batch_size = training.get("batch_size", 8)
    loader = DataLoader(
        ds,
        batch_size=batch_size,
        shuffle=True,
        num_workers=training.get("num_workers", 4),
        collate_fn=collate_fn,
        drop_last=True,
    )

    vocoder = NanoVocoder(
        n_mels=cfg["n_mels"],
        upsample_initial_channel=cfg["model"]["vocoder_channels"],
    ).to(device)
    optimizer = torch.optim.AdamW(vocoder.parameters(), lr=training.get("lr", 2e-4))
    use_amp = training.get("precision", "fp16") == "fp16" and device.type == "cuda"
    scaler = torch.cuda.amp.GradScaler(enabled=use_amp)

    max_steps = training.get("max_steps", 200000)
    accum = max(1, training.get("gradient_accumulation", 1))
    clip = training.get("gradient_clip", 1.0)
    ckpt_interval = training.get("checkpoint_interval", 2000)
    log_every = training.get("log_every", 50)

    print(f"[vocoder] utterances={len(ds)} batch={batch_size} accum={accum} "
          f"amp={use_amp} max_steps={max_steps}")

    vocoder.train()
    step = 0
    micro = 0
    running = 0.0
    running_n = 0
    optimizer.zero_grad(set_to_none=True)

    for epoch in range(10**9):
        for batch in loader:
            mel = batch["mel"].to(device).transpose(1, 2)
            wav = batch["wav"].to(device).unsqueeze(1)
            with torch.autocast(device_type=device.type, enabled=use_amp):
                wav_pred = vocoder(mel)
                t = min(wav_pred.size(-1), wav.size(-1))
                loss = F.l1_loss(wav_pred[..., :t].float(), wav[..., :t].float())

            if not torch.isfinite(loss):
                optimizer.zero_grad(set_to_none=True)
                micro = 0
                continue

            scaler.scale(loss / accum).backward()
            micro += 1
            running += loss.item()
            running_n += 1

            if micro % accum == 0:
                scaler.unscale_(optimizer)
                torch.nn.utils.clip_grad_norm_(vocoder.parameters(), clip)
                scaler.step(optimizer)
                scaler.update()
                optimizer.zero_grad(set_to_none=True)
                step += 1

                if step % log_every == 0:
                    print(f"[vocoder] epoch={epoch} step={step} "
                          f"wav_l1={running / max(running_n,1):.4f}")
                    running = 0.0
                    running_n = 0
                if ckpt_interval and step % ckpt_interval == 0:
                    os.makedirs("checkpoints", exist_ok=True)
                    torch.save(vocoder.state_dict(),
                               os.path.join("checkpoints", "vocoder_v1.pt"))
                    print(f"[vocoder] checkpoint step={step}")
                if step >= max_steps:
                    break
        if step >= max_steps:
            break

    os.makedirs("checkpoints", exist_ok=True)
    torch.save(vocoder.state_dict(), os.path.join("checkpoints", "vocoder_v1.pt"))
    print(f"[vocoder] done at step={step}; saved checkpoints/vocoder_v1.pt")
