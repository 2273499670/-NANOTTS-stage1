import os
import random
import re

import numpy as np
import torch
import yaml


def resolve_path(path):
    """Make a Windows or POSIX path resolvable on either Windows or WSL."""
    if not path:
        return path
    if os.path.exists(path):
        return path
    if os.name != "nt":
        m = re.match(r"^([A-Za-z]):[\\/](.*)$", path)
        if m:
            alt = "/mnt/{}/{}".format(m.group(1).lower(), m.group(2).replace("\\", "/"))
            if os.path.exists(alt):
                return alt
    else:
        m = re.match(r"^/mnt/([a-z])/(.*)$", path)
        if m:
            alt = "{}:\\{}".format(m.group(1).upper(), m.group(2).replace("/", "\\"))
            if os.path.exists(alt):
                return alt
    return path


def _deep_merge(base, override):
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
    return base


def _normalize(cfg):
    experiment = cfg.setdefault("experiment", {})
    audio = cfg.setdefault("audio", {})
    model = cfg.setdefault("model", {})
    training = cfg.setdefault("training", {})
    data = cfg.setdefault("data", {})

    for key in ("sample_rate", "n_fft", "win_length", "hop_length", "n_mels"):
        if key not in cfg and key in audio:
            cfg[key] = audio[key]
    cfg.setdefault("fmin", audio.get("fmin", 0))
    cfg.setdefault("fmax", audio.get("fmax", int(audio.get("sample_rate", 24000) // 2)))

    cfg.setdefault("seed", experiment.get("seed", 1234))
    cfg.setdefault("device", training.get("device", "cuda"))

    if "train" not in cfg:
        cfg["train"] = {
            "batch_size": training.get("batch_size", 8),
            "num_workers": training.get("num_workers", 4),
            "lr": training.get("lr", 2e-4),
            "epochs": training.get("epochs", 100),
            "log_every": training.get("log_every", 50),
            "max_steps": training.get("max_steps", 30000),
            "gradient_accumulation": training.get("gradient_accumulation", 1),
            "gradient_clip": training.get("gradient_clip", 1.0),
            "precision": training.get("precision", "fp16"),
            "validation_interval": training.get("validation_interval", 1000),
            "checkpoint_interval": training.get("checkpoint_interval", 2000),
        }

    hidden = model.get("hidden_dim", 256)
    model.setdefault("text_hidden", hidden)
    model.setdefault("text_layers", model.get("encoder_layers", 4))
    model.setdefault("spk_dim", model.get("spk_dim", hidden))
    model.setdefault("prosody_hidden", model.get("prosody_hidden", hidden))
    model.setdefault("acoustic_layers", model.get("decoder_layers", 4))
    model.setdefault("vocoder_channels", model.get("vocoder_channels", hidden))

    data.setdefault("manifest", "data/manifest.jsonl")
    cfg.setdefault("experiment", experiment)
    return cfg


def _load_raw(path):
    with open(path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    defaults = cfg.pop("defaults", None)
    if defaults:
        base = _load_raw(os.path.join(os.path.dirname(path), defaults))
        cfg = _deep_merge(base, cfg)
    return cfg


def load_config(path):
    return _normalize(_load_raw(path))


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def get_device(preferred="cuda"):
    if preferred == "cuda" and torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")
