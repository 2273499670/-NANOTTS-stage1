import json
import os


def load_split(path):
    with open(path, "r", encoding="utf-8-sig") as stream:
        return json.load(stream)


def load_manifest(path):
    with open(path, "r", encoding="utf-8") as stream:
        return {row["id"]: row for row in (json.loads(line) for line in stream if line.strip())}


def load_alignment(path):
    with open(path, "r", encoding="utf-8") as stream:
        return {row["id"]: row for row in (json.loads(line) for line in stream if line.strip())}


def select_ids(split, names):
    wanted = set(names)
    return [uid for uid, name in split["utterance"].items() if name in wanted]


def summarize(manifest, ids):
    hours = 0.0
    speakers = set()
    for uid in ids:
        item = manifest.get(uid)
        if item:
            hours += float(item.get("duration", 0.0))
            speakers.add(item.get("speaker", "unknown"))
    return {"utterances": len(ids), "hours": round(hours / 3600.0, 4), "speakers": len(speakers)}


def _count_blocks(state_dict, prefix):
    indices = set()
    for key in state_dict:
        parts = key.split(".")
        if len(parts) >= 3 and parts[0] == prefix and parts[1].isdigit():
            indices.add(int(parts[1]))
    return max(indices) + 1 if indices else 0


def _load_acoustic(checkpoint, device):
    import torch
    from models import NanoAcousticDecoder, NanoProsodyPredictor, NanoTextEncoder
    from training.text.vocab import PhonemeVocab

    ck = torch.load(checkpoint, map_location=device)
    vocab = PhonemeVocab(ck["vocab"][2:])
    text_hidden = ck["text"]["embedding.weight"].shape[1]
    spk_dim = ck["speaker_table.weight"].shape[1]
    prosody_hidden = ck["prosody"]["input_proj.weight"].shape[0]
    n_mels = ck["acoustic"]["out.weight"].shape[0]
    text = NanoTextEncoder(len(vocab), text_hidden, _count_blocks(ck["text"], "blocks")).to(device)
    text.load_state_dict(ck["text"])
    prosody = NanoProsodyPredictor(prosody_hidden, spk_dim).to(device)
    prosody.load_state_dict(ck["prosody"])
    acoustic = NanoAcousticDecoder(
        text_hidden, spk_dim, n_mels, _count_blocks(ck["acoustic"], "blocks")
    ).to(device)
    acoustic.load_state_dict(ck["acoustic"])
    table = torch.nn.Embedding(len(ck["speakers"]), spk_dim).to(device)
    table.load_state_dict(ck["speaker_table"])
    for model in (text, prosody, acoustic, table):
        model.eval()
    return {
        "vocab": vocab, "speakers": ck["speakers"], "n_mels": n_mels,
        "text": text, "prosody": prosody, "acoustic": acoustic, "table": table,
    }


def evaluate_mel(
    checkpoint, manifest, ids, device="cpu", sample_rate=24000,
    max_items=None, alignment_path="data/alignment.jsonl",
):
    """Teacher-forced reconstruction metrics using the same MFA phones/durations.

    This is not free-running TTS quality or speaker similarity evaluation.
    """
    import torch
    from evaluation.metrics import mel_cepstral_distortion
    from training.preprocessing.audio import load_audio, mel_spectrogram
    from training.utils import resolve_path

    pipeline = _load_acoustic(checkpoint, device)
    alignment = load_alignment(alignment_path)
    vocab, speakers = pipeline["vocab"], pipeline["speakers"]
    if max_items:
        ids = ids[:max_items]

    l1_values, mcd_values, evaluated, skipped = [], [], 0, 0
    with torch.no_grad():
        for uid in ids:
            item, aligned = manifest.get(uid), alignment.get(uid)
            if not item or not aligned or item.get("speaker") not in speakers:
                skipped += 1
                continue
            wav = resolve_path(item.get("wav", ""))
            if not wav or not os.path.exists(wav):
                skipped += 1
                continue
            phones = [row.get("mapped", row.get("label")) for row in aligned["phones"]]
            durations = [int(row["frames"]) for row in aligned["phones"]]
            if not phones or sum(durations) != int(aligned["mel_frames"]):
                skipped += 1
                continue
            token_ids = vocab.encode(phones)
            if any(vocab.itos[index] == vocab.UNK for index in token_ids):
                skipped += 1
                continue

            audio = load_audio(wav, sample_rate)
            gt_mel = mel_spectrogram(audio, sample_rate=sample_rate).transpose(0, 1)
            if gt_mel.size(1) != int(aligned["mel_frames"]):
                skipped += 1
                continue
            ph = torch.tensor([token_ids], device=device)
            duration_tensor = torch.tensor([durations], device=device)
            mask = torch.ones_like(ph, dtype=torch.float)
            speaker_id = speakers.index(item["speaker"])
            spk = pipeline["table"](torch.tensor([speaker_id], device=device))
            hidden = pipeline["text"](ph, mask)
            pro = pipeline["prosody"](hidden, spk)
            pred = pipeline["acoustic"](
                hidden, duration_tensor, pro["pitch"], pro["energy"], spk
            ).squeeze(0).transpose(0, 1)
            if pred.shape != gt_mel.shape:
                skipped += 1
                continue
            l1_values.append(float((pred - gt_mel).abs().mean()))
            mcd_values.append(mel_cepstral_distortion(gt_mel, pred))
            evaluated += 1

    return {
        "evaluation_mode": "teacher_forced_mfa_phone_duration_reconstruction",
        "evaluated": evaluated,
        "skipped": skipped,
        "mel_l1": round(sum(l1_values) / len(l1_values), 4) if l1_values else None,
        "mcd": round(sum(mcd_values) / len(mcd_values), 4) if mcd_values else None,
        "note": "These metrics do not measure free-running duration prediction, voice cloning, or subjective naturalness.",
    }
