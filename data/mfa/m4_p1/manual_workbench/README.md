# M4-P1 Manual Boundary Workbench

This folder is the review package for the 100-sentence human boundary check.

Included:
- `records.json` — 100 target words with MFA pinyin-mode boundaries, automatic
  valley-proxy boundaries, sentence/speaker/pinyin metadata.
- `manual_reference_template.csv` — columns to fill/export.

**Not included (kept out of the repo to avoid large binaries):**
- `index.html`, `audio/`, `waveform_data.js` (the interactive waveform editor
  and its embedded PCM).

Regenerate the interactive workbench locally with:

```bash
python data/mfa/m4_p1/baseline/scripts/build_manual_100.py
```

Then open `data/mfa/m4_p1/manual_workbench/index.html` in Chrome/Edge/Firefox,
adjust the 100 orange selections against the audio, confirm/save, and export
`manual_boundaries.json`.

The human reference is **PENDING**. The automatic valley proxy is only an
interim estimate and is not a human annotation.
