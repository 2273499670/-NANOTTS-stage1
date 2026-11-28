import argparse
import os

import torch

from inference.synthesize import load_pipeline

OPSET = 17


def export_all(acoustic_ckpt, vocoder_ckpt, out_dir, seq_len=64, mel_len=256):
    device = "cpu"
    pipeline = load_pipeline(acoustic_ckpt, vocoder_ckpt, device)
    text = pipeline["text"]
    prosody = pipeline["prosody"]
    acoustic = pipeline["acoustic"]
    vocoder = pipeline["vocoder"]
    spk_dim = pipeline["speaker_table"].embedding_dim
    n_mels = vocoder.conv_pre.in_channels
    os.makedirs(out_dir, exist_ok=True)

    phoneme_ids = torch.randint(2, 10, (1, seq_len), dtype=torch.long)
    hidden = torch.randn(1, seq_len, text.embedding.embedding_dim)
    speaker = torch.randn(1, spk_dim)
    durations = torch.ones(1, seq_len, dtype=torch.long)
    pitch = torch.randn(1, seq_len)
    energy = torch.randn(1, seq_len)
    mel = torch.randn(1, n_mels, mel_len)

    torch.onnx.export(
        text, (phoneme_ids,),
        os.path.join(out_dir, "nano_text.onnx"),
        input_names=["phoneme_ids"], output_names=["hidden"],
        dynamic_axes={"phoneme_ids": {0: "b", 1: "t"}, "hidden": {0: "b", 1: "t"}},
        opset_version=OPSET,
    )
    torch.onnx.export(
        prosody, (hidden, speaker),
        os.path.join(out_dir, "nano_prosody.onnx"),
        input_names=["hidden", "speaker"], output_names=["duration", "pitch", "energy"],
        dynamic_axes={"hidden": {0: "b", 1: "t"}, "speaker": {0: "b"},
                      "duration": {0: "b", 1: "t"}, "pitch": {0: "b", 1: "t"},
                      "energy": {0: "b", 1: "t"}},
        opset_version=OPSET,
    )
    torch.onnx.export(
        acoustic, (hidden, durations, pitch, energy, speaker),
        os.path.join(out_dir, "nano_acoustic.onnx"),
        input_names=["hidden", "durations", "pitch", "energy", "speaker"],
        output_names=["mel"],
        dynamic_axes={"hidden": {0: "b", 1: "t"}, "durations": {0: "b", 1: "t"},
                      "pitch": {0: "b", 1: "t"}, "energy": {0: "b", 1: "t"},
                      "speaker": {0: "b"}, "mel": {0: "b", 1: "frames"}},
        opset_version=OPSET,
    )
    torch.onnx.export(
        vocoder, (mel,),
        os.path.join(out_dir, "nano_vocoder.onnx"),
        input_names=["mel"], output_names=["wav"],
        dynamic_axes={"mel": {0: "b", 2: "frames"}, "wav": {0: "b", 2: "samples"}},
        opset_version=OPSET,
    )
    print(f"exported ONNX graphs to {out_dir}")


def main():
    parser = argparse.ArgumentParser(description="Export NANOTTS components to ONNX")
    parser.add_argument("--acoustic", default="checkpoints/acoustic_v1.pt")
    parser.add_argument("--vocoder", default="checkpoints/vocoder_v1.pt")
    parser.add_argument("--out", default="export/onnx")
    parser.add_argument("--seq-len", type=int, default=64)
    parser.add_argument("--mel-len", type=int, default=256)
    args = parser.parse_args()
    export_all(args.acoustic, args.vocoder, args.out, args.seq_len, args.mel_len)


if __name__ == "__main__":
    main()
