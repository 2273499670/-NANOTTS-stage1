# M4-P1 Manual Boundary Workbench

Files included:
- `records.json` — 100 target words with MFA pinyin-mode boundaries, automatic
  valley-proxy boundaries, sentence/speaker/pinyin metadata.
- `manual_reference_template.csv` — export template.
- `template.html` — the offline workbench HTML template (no external dependencies;
  the builder embeds the records and PCM data).

**Not included (large binaries):** generated `index.html`, `audio/`,
`waveform_data.js`.

Regenerate the interactive workbench locally:

```bash
python data/mfa/m4_p1/baseline/scripts/build_manual_100.py
```

Then open `data/mfa/m4_p1/manual_workbench/index.html` in Chrome/Edge/Firefox,
adjust the 100 orange selections to the true word boundaries, confirm/save, and
export `manual_boundaries.json`.

The human reference is **PENDING**. The automatic valley proxy is only an
interim estimate and is not a human annotation. The template is now committed,
so rebuilding does not depend on any temp files.
