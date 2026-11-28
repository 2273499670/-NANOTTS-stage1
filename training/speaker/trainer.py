def train(cfg, device):
    """Stage 03: train NanoSpeakerEncoder for identity / zero-shot cloning.

    Plan:
      1. build_dataset(cfg) -> multi-speaker utterances.
      2. NanoSpeakerEncoder maps a reference mel to an embedding.
      3. Train with an AAM-softmax / GE2E objective over the speaker table.
      4. Save checkpoints/speaker_v1.pt.

    Requires speaker-labeled data; see README data notes.
    """
    raise NotImplementedError(
        "NanoSpeakerEncoder training (stage 03) is not wired up yet. "
        "Implement the GE2E/AAM-softmax loop on top of training.datasets."
    )
