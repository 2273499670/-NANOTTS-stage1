import os

import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader

from models import NanoAcousticDecoder, NanoProsodyPredictor, NanoTextEncoder
from training.datasets.multispeaker import (
    LengthBucketBatchSampler,
    build_dataset,
    collate_fn,
)
from training.losses.basic import masked_mel_l1


def _save(models, ds, step):
    os.makedirs("checkpoints", exist_ok=True)
    payload = {
        "step": step,
        "vocab": ds.vocab.itos,
        "speakers": ds.speakers,
        "text": models["text"].state_dict(),
        "prosody": models["prosody"].state_dict(),
        "acoustic": models["acoustic"].state_dict(),
        "speaker_table": models["speaker_table"].state_dict(),
    }
    torch.save(payload, os.path.join("checkpoints", "acoustic_v1.pt"))
    torch.save(payload, os.path.join("checkpoints", f"acoustic_v1_step{step}.pt"))


def train(cfg, device):
    training = cfg["training"]
    model_cfg = cfg["model"]
    data_cfg = cfg["data"]
    ds = build_dataset(cfg)

    batch_size = training.get("batch_size", 8)
    bucketing = data_cfg.get("length_bucketing", False)
    if bucketing:
        lengths = [float(it.get("duration", 0.0)) or 1.0 for it in ds.items]
        sampler = LengthBucketBatchSampler(lengths, batch_size, shuffle=True, seed=cfg["seed"])
        loader = DataLoader(
            ds,
            batch_sampler=sampler,
            num_workers=training.get("num_workers", 4),
            collate_fn=collate_fn,
        )
    else:
        loader = DataLoader(
            ds,
            batch_size=batch_size,
            shuffle=True,
            num_workers=training.get("num_workers", 4),
            collate_fn=collate_fn,
            drop_last=True,
        )

    text_enc = NanoTextEncoder(
        ds.vocab_size, model_cfg["text_hidden"], model_cfg["text_layers"]
    ).to(device)
    prosody = NanoProsodyPredictor(
        model_cfg["prosody_hidden"], model_cfg["spk_dim"]
    ).to(device)
    acoustic = NanoAcousticDecoder(
        model_cfg["text_hidden"], model_cfg["spk_dim"], cfg["n_mels"],
        model_cfg["acoustic_layers"],
    ).to(device)
    speaker_table = torch.nn.Embedding(ds.num_speakers, model_cfg["spk_dim"]).to(device)
    models = {"text": text_enc, "prosody": prosody, "acoustic": acoustic,
              "speaker_table": speaker_table}

    params = [p for m in models.values() for p in m.parameters()]
    optimizer = torch.optim.AdamW(params, lr=training.get("lr", 2e-4))
    use_amp = training.get("precision", "fp16") == "fp16" and device.type == "cuda"
    scaler = torch.cuda.amp.GradScaler(enabled=use_amp)

    max_steps = training.get("max_steps", 30000)
    accum = max(1, training.get("gradient_accumulation", 1))
    clip = training.get("gradient_clip", 1.0)
    val_interval = training.get("validation_interval", 1000)
    ckpt_interval = training.get("checkpoint_interval", 2000)
    log_every = training.get("log_every", 50)

    print(
        f"[acoustic] utterances={len(ds)} speakers={ds.num_speakers} "
        f"vocab={ds.vocab_size} batch={batch_size} accum={accum} amp={use_amp} "
        f"max_steps={max_steps}"
    )

    for m in models.values():
        m.train()
    step = 0
    micro = 0
    running = 0.0
    running_n = 0
    optimizer.zero_grad(set_to_none=True)

    for epoch in range(10**9):
        for batch in loader:
            ids = batch["phoneme_ids"].to(device)
            ph_mask = batch["phoneme_mask"].to(device)
            mel = batch["mel"].to(device)
            mel_mask = batch["mel_mask"].to(device)
            speaker = speaker_table(batch["speaker_id"].to(device))

            with torch.autocast(device_type=device.type, enabled=use_amp):
                hidden = text_enc(ids, ph_mask)
                pro = prosody(hidden, speaker)
                frames = mel_mask.sum(dim=1)
                n_ph = ph_mask.sum(dim=1).clamp(min=1)
                durations = (
                    (frames.unsqueeze(1) / n_ph.unsqueeze(1)).round().long().expand_as(ids)
                ) * ph_mask.long()
                mel_pred = acoustic(
                    hidden, durations, pro["pitch"], pro["energy"], speaker
                )
                t = min(mel_pred.size(1), mel.size(1))
                loss = masked_mel_l1(mel_pred[:, :t].float(), mel[:, :t].float(),
                                     mel_mask[:, :t])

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
                torch.nn.utils.clip_grad_norm_(params, clip)
                scaler.step(optimizer)
                scaler.update()
                optimizer.zero_grad(set_to_none=True)
                step += 1
                avg_loss = running / max(running_n, 1)

                if step % log_every == 0:
                    print(f"[acoustic] epoch={epoch} step={step} mel_l1={avg_loss:.4f}")
                    running = 0.0
                    running_n = 0
                if val_interval and step % val_interval == 0:
                    print(f"[acoustic] step={step} validation mel_l1={avg_loss:.4f}")
                if ckpt_interval and step % ckpt_interval == 0:
                    _save(models, ds, step)
                    print(f"[acoustic] checkpoint step={step}")
                if step >= max_steps:
                    break
        if step >= max_steps:
            break

    _save(models, ds, step)
    print(f"[acoustic] done at step={step}; saved checkpoints/acoustic_v1.pt")
