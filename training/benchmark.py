import argparse

from training.utils import get_device, load_config, set_seed


def main():
    parser = argparse.ArgumentParser(description="Run a bounded NANOTTS acoustic throughput benchmark")
    parser.add_argument("--config", default="training/configs/acoustic_v1.yaml")
    parser.add_argument("--steps", type=int, default=500)
    args = parser.parse_args()
    if args.steps < 20:
        raise ValueError("use at least 20 steps so warm-up can be excluded")
    cfg = load_config(args.config)
    cfg["training"]["max_steps"] = args.steps
    cfg["training"]["benchmark_steps"] = args.steps
    cfg["training"]["benchmark_only"] = True
    cfg["training"]["validation_interval"] = 0
    cfg["training"]["checkpoint_interval"] = 0
    set_seed(cfg.get("seed", 2026))
    device = get_device(cfg.get("device", "cuda"))
    from training.acoustic.trainer import train
    train(cfg, device)


if __name__ == "__main__":
    main()
