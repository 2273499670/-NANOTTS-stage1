def train(cfg, device):
    """Stage 04: train NanoProsodyPredictor for pitch/energy/duration + emotion.

    Plan:
      1. Extract ground-truth f0, energy and forced-alignment durations.
      2. Predict per-phoneme duration/pitch/energy conditioned on text + speaker.
      3. Add an emotion embedding input and tagged data once available.
      4. Save checkpoints/prosody_v1.pt.

    Requires forced alignment (e.g. MFA) and optional emotion labels.
    """
    raise NotImplementedError(
        "NanoProsody training (stage 04) is not wired up yet. "
        "Needs forced-alignment durations, f0/energy targets and emotion labels."
    )
