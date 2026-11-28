import soundfile as sf
import torch
import torchaudio


def load_audio(path, sample_rate=24000):
    wav, sr = sf.read(path, dtype="float32", always_2d=False)
    if wav.ndim > 1:
        wav = wav.mean(axis=-1)
    wav = torch.from_numpy(wav).float()
    if sr != sample_rate:
        wav = torchaudio.functional.resample(wav, sr, sample_rate)
    return wav


def mel_spectrogram(
    wav,
    sample_rate=24000,
    n_fft=1024,
    hop_length=256,
    win_length=1024,
    n_mels=80,
    fmin=0,
    fmax=12000,
):
    transform = torchaudio.transforms.MelSpectrogram(
        sample_rate=sample_rate,
        n_fft=n_fft,
        hop_length=hop_length,
        win_length=win_length,
        n_mels=n_mels,
        fmin=fmin,
        fmax=fmax,
    )
    mel = transform(wav.unsqueeze(0)).squeeze(0)
    return torch.log(mel.clamp(min=1e-5)).transpose(0, 1)
