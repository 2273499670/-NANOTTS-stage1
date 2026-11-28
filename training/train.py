import argparse

from training.utils import get_device, load_config, set_seed

STAGES = ("acoustic", "vocoder", "speaker", "prosody")


def main():
    parser = argparse.ArgumentParser(description="NANOTTS training entry point")
    parser.add_argument("--stage", required=True, choices=STAGES)
    parser.add_argument("--config", required=True)
    args = parser.parse_args()

    cfg = load_config(args.config)
    set_seed(cfg.get("seed", 1234))
    device = get_device(cfg.get("device", "cuda"))
    print(f"[NANOTTS] stage={args.stage} device={device}")

    if args.stage == "acoustic":
        from training.acoustic.trainer import train
    elif args.stage == "vocoder":
        from training.vocoder.trainer import train
    elif args.stage == "speaker":
        from training.speaker.trainer import train
    else:
        from training.prosody.trainer import train

    train(cfg, device)


if __name__ == "__main__":
    main()
