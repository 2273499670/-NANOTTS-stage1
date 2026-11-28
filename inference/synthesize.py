import argparse
import os

import soundfile as sf
import torch

from models import (
    NanoAcousticDecoder,
    NanoProsodyPredictor,
    NanoTextEncoder,
    NanoVocoder,
)
from training.text.g2p import chinese_to_phonemes
from training.text.vocab import PhonemeVocab


def _count_blocks(state_dict, prefix):
    indices = set()
    for key in state_dict:
        parts = key.split(".")
        if len(parts) >= 3 and parts[0] == prefix and parts[1].isdigit():
            indices.add(int(parts[1]))
    return max(indices) + 1 if indices else 0


def load_pipeline(acoustic_ckpt, vocoder_ckpt, device="cuda"):
    ac = torch.load(acoustic_ckpt, map_location=device)
    voc = torch.load(vocoder_ckpt, map_location=device)
    if isinstance(voc, dict) and "state_dict" in voc:
        voc = voc["state_dict"]

    vocab = PhonemeVocab(ac["vocab"][2:])
    text_hidden = ac["text"]["embedding.weight"].shape[1]
    spk_dim = ac["speaker_table.weight"].shape[1]
    prosody_hidden = ac["prosody"]["input_proj.weight"].shape[0]
    n_mels = ac["acoustic"]["out.weight"].shape[0]
    vocoder_channels = voc["conv_pre.weight"].shape[0]

    text_enc = NanoTextEncoder(
        len(vocab), text_hidden, _count_blocks(ac["text"], "blocks")
    ).to(device)
    text_enc.load_state_dict(ac["text"])

    prosody = NanoProsodyPredictor(prosody_hidden, spk_dim).to(device)
    prosody.load_state_dict(ac["prosody"])

    acoustic = NanoAcousticDecoder(
        text_hidden, spk_dim, n_mels, _count_blocks(ac["acoustic"], "blocks")
    ).to(device)
    acoustic.load_state_dict(ac["acoustic"])

    speaker_table = torch.nn.Embedding(len(ac["speakers"]), spk_dim).to(device)
    speaker_table.load_state_dict(ac["speaker_table"])

    vocoder = NanoVocoder(n_mels=n_mels, upsample_initial_channel=vocoder_channels).to(device)
    vocoder.load_state_dict(voc)

    for m in (text_enc, prosody, acoustic, vocoder, speaker_table):
        m.eval()

    return {
        "vocab": vocab,
        "speakers": ac["speakers"],
        "text": text_enc,
        "prosody": prosody,
        "acoustic": acoustic,
        "speaker_table": speaker_table,
        "vocoder": vocoder,
    }


@torch.no_grad()
def synthesize(text, speaker_id, pipeline, device="cuda"):
    vocab = pipeline["vocab"]
    ids = vocab.encode(chinese_to_phonemes(text))
    if not ids:
        raise ValueError("empty phoneme sequence")
    phoneme_ids = torch.tensor([ids], device=device)
    mask = torch.ones_like(phoneme_ids, dtype=torch.float)
    speaker = pipeline["speaker_table"](
        torch.tensor([speaker_id], device=device)
    )

    hidden = pipeline["text"](phoneme_ids, mask)
    pro = pipeline["prosody"](hidden, speaker)
    durations = pro["duration"].round().long().clamp(min=1)
    mel = pipeline["acoustic"](
        hidden, durations, pro["pitch"], pro["energy"], speaker
    )
    wav = pipeline["vocoder"](mel.transpose(1, 2))
    return wav.squeeze(0).squeeze(0).cpu()


def main():
    parser = argparse.ArgumentParser(description="Synthesize a sentence with NANOTTS")
    parser.add_argument("--text", required=True)
    parser.add_argument("--speaker", default=None)
    parser.add_argument("--acoustic", default="checkpoints/acoustic_v1.pt")
    parser.add_argument("--vocoder", default="checkpoints/vocoder_v1.pt")
    parser.add_argument("--out", default="output.wav")
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = parser.parse_args()

    pipeline = load_pipeline(args.acoustic, args.vocoder, args.device)
    speakers = pipeline["speakers"]
    if args.speaker is None:
        speaker_id = 0
    elif args.speaker in speakers:
        speaker_id = speakers.index(args.speaker)
    else:
        speaker_id = int(args.speaker)

    wav = synthesize(args.text, speaker_id, pipeline, args.device)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    sf.write(args.out, wav.numpy(), 24000)
    print(f"wrote {args.out} ({wav.size(0) / 24000:.2f}s)")


if __name__ == "__main__":
    main()
