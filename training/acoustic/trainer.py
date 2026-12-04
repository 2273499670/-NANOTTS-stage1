import os
import time

import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader

from models import NanoAcousticDecoder, NanoProsodyPredictor, NanoTextEncoder
from training.datasets.multispeaker import LengthBucketBatchSampler, build_dataset, collate_fn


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


def _make_loader(ds, batch_size, workers, seed, bucket=True, shuffle=True):
    if bucket:
        lengths = [float(item.get("duration", 0.0)) or 1.0 for item in ds.items]
        sampler = LengthBucketBatchSampler(lengths, batch_size, shuffle=shuffle, seed=seed)
        return DataLoader(ds, batch_sampler=sampler, num_workers=workers, collate_fn=collate_fn), sampler
    return DataLoader(
        ds, batch_size=batch_size, shuffle=shuffle, num_workers=workers,
        collate_fn=collate_fn, drop_last=shuffle,
    ), None


def _forward_loss(batch, models, device, use_amp, duration_weight):
    ids = batch["phoneme_ids"].to(device)
    phone_mask = batch["phoneme_mask"].to(device)
    target_durations = batch["durations"].to(device)
    mel = batch["mel"].to(device)
    mel_mask = batch["mel_mask"].to(device)
    speaker = models["speaker_table"](batch["speaker_id"].to(device))

    with torch.autocast(device_type=device.type, enabled=use_amp):
        hidden = models["text"](ids, phone_mask)
        prosody = models["prosody"](hidden, speaker)
        mel_pred = models["acoustic"](
            hidden, target_durations, prosody["pitch"], prosody["energy"], speaker
        )
        frame_count = mel_mask.sum(dim=1)
        pred_lengths = torch.tensor(
            [int(row) for row in target_durations.sum(dim=1).tolist()],
            device=device,
        )
        if not torch.equal(pred_lengths, frame_count.long()):
            raise RuntimeError("MFA duration sum differs from batch mel frame count")
        time_steps = mel.size(1)
        if mel_pred.size(1) != time_steps:
            raise RuntimeError(
                f"length regulator produced {mel_pred.size(1)} frames; target batch has {time_steps}"
            )
        mel_loss = ((mel_pred.float() - mel.float()).abs() * mel_mask.unsqueeze(-1)).sum()
        mel_loss = mel_loss / (mel_mask.sum().clamp(min=1.0) * mel.size(-1))
        duration_mask = phone_mask.float()
        duration_loss = (
            (torch.log1p(prosody["duration"].float()) -
             torch.log1p(target_durations.float())).abs() * duration_mask
        ).sum() / duration_mask.sum().clamp(min=1.0)
        loss = mel_loss + duration_weight * duration_loss
    return loss, mel_loss.detach(), duration_loss.detach()


@torch.no_grad()
def _validate(loader, models, device, use_amp, duration_weight):
    for model in models.values():
        model.eval()
    totals = torch.zeros(3, device=device)
    batches = 0
    for batch in loader:
        loss, mel_loss, duration_loss = _forward_loss(
            batch, models, device, use_amp, duration_weight
        )
        totals += torch.stack([loss.detach(), mel_loss, duration_loss])
        batches += 1
    for model in models.values():
        model.train()
    if not batches:
        raise RuntimeError("seen-speaker validation loader is empty")
    return (totals / batches).cpu().tolist()


def train(cfg, device):
    training, model_cfg, data_cfg = cfg["training"], cfg["model"], cfg["data"]
    batch_size = int(training.get("batch_size", 8))
    workers = int(training.get("num_workers", 4))
    seed = int(cfg.get("seed", 2026))
    ds = build_dataset(cfg, allowed_sets=data_cfg.get("train_sets", ["train"]))
    val_sets = data_cfg.get("validation_sets", ["seenval"])
    val_ds = build_dataset(
        cfg, allowed_sets=val_sets, vocab=ds.vocab, speaker_ids=ds.speakers
    )
    loader, sampler = _make_loader(
        ds, batch_size, workers, seed, data_cfg.get("length_bucketing", True), True
    )
    val_loader, _ = _make_loader(
        val_ds, batch_size, workers, seed, data_cfg.get("length_bucketing", True), False
    )

    text = NanoTextEncoder(ds.vocab_size, model_cfg["text_hidden"], model_cfg["text_layers"]).to(device)
    prosody = NanoProsodyPredictor(model_cfg["prosody_hidden"], model_cfg["spk_dim"]).to(device)
    acoustic = NanoAcousticDecoder(
        model_cfg["text_hidden"], model_cfg["spk_dim"], cfg["n_mels"],
        model_cfg["acoustic_layers"],
    ).to(device)
    speaker_table = torch.nn.Embedding(ds.num_speakers, model_cfg["spk_dim"]).to(device)
    models = {"text": text, "prosody": prosody, "acoustic": acoustic, "speaker_table": speaker_table}
    params = [parameter for model in models.values() for parameter in model.parameters()]
    optimizer = torch.optim.AdamW(params, lr=training.get("lr", 2e-4))
    use_amp = training.get("precision", "fp16") == "fp16" and device.type == "cuda"
    scaler = torch.cuda.amp.GradScaler(enabled=use_amp)

    max_steps = int(training.get("max_steps", 30000))
    accum = max(1, int(training.get("gradient_accumulation", 1)))
    clip = float(training.get("gradient_clip", 1.0))
    val_interval = int(training.get("validation_interval", 1000))
    ckpt_interval = int(training.get("checkpoint_interval", 2000))
    log_every = int(training.get("log_every", 50))
    duration_weight = float(training.get("duration_loss_weight", 0.2))
    benchmark_only = bool(training.get("benchmark_only", False))
    benchmark_steps = int(training.get("benchmark_steps", max_steps))

    print(
        f"[acoustic] train={len(ds)} seenval={len(val_ds)} speakers={ds.num_speakers} "
        f"phones={ds.vocab_size} batch={batch_size} accum={accum} amp={use_amp} "
        f"steps={max_steps} benchmark_only={benchmark_only}"
    )
    for model in models.values():
        model.train()
    step = micro = 0
    running = 0.0
    optimizer.zero_grad(set_to_none=True)
    started = time.perf_counter()
    measured_started = None

    for epoch in range(10**9):
        if sampler is not None:
            sampler.set_epoch(epoch)
        for batch in loader:
            loss, mel_loss, duration_loss = _forward_loss(
                batch, models, device, use_amp, duration_weight
            )
            if not torch.isfinite(loss):
                optimizer.zero_grad(set_to_none=True)
                micro = 0
                raise FloatingPointError(f"non-finite loss at step {step}")
            scaler.scale(loss / accum).backward()
            micro += 1
            running += float(loss.detach())
            if micro % accum:
                continue

            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(params, clip)
            scaler.step(optimizer)
            scaler.update()
            optimizer.zero_grad(set_to_none=True)
            step += 1
            if step == 20:
                measured_started = time.perf_counter()
            if step % log_every == 0:
                print(
                    f"[acoustic] epoch={epoch} step={step} loss={running/log_every:.4f} "
                    f"mel_l1={float(mel_loss):.4f} duration_log_l1={float(duration_loss):.4f}"
                )
                running = 0.0
            if val_interval and step % val_interval == 0:
                val_loss, val_mel, val_duration = _validate(
                    val_loader, models, device, use_amp, duration_weight
                )
                print(
                    f"[seenval] step={step} loss={val_loss:.4f} "
                    f"mel_l1={val_mel:.4f} duration_log_l1={val_duration:.4f}"
                )
            if ckpt_interval and step % ckpt_interval == 0 and not benchmark_only:
                _save(models, ds, step)
                print(f"[acoustic] checkpoint step={step}")
            if step >= min(max_steps, benchmark_steps if benchmark_only else max_steps):
                break
        if step >= min(max_steps, benchmark_steps if benchmark_only else max_steps):
            break

    elapsed = time.perf_counter() - started
    measured = time.perf_counter() - measured_started if measured_started else elapsed
    measured_steps = max(step - 19, 1) if measured_started else max(step, 1)
    print(
        f"[acoustic] completed_steps={step} elapsed_sec={elapsed:.2f} "
        f"steady_steps_per_sec={measured_steps/measured:.3f}"
    )
    if not benchmark_only:
        _save(models, ds, step)
        print(f"[acoustic] saved checkpoints/acoustic_v1.pt")
