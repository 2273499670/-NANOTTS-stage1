# M4-P1 Manual Boundary Reference (100 sentences)

The waveform workbench is provided; **human reference boundaries are PENDING** (I cannot listen/drag).
As an interim, an automatic energy-valley proxy is compared with MFA pinyin-mode boundaries.

- records: **100**
- MFA start vs auto proxy abs error: mean **13.53 ms**, p50 0.0, p90 47.5
- MFA end   vs auto proxy abs error: mean **34.44 ms**, p50 16.0, p90 92.8

## How to produce the human reference

1. Open `data/mfa/m4_p1/manual_workbench/index.html` (Chrome/Edge/Firefox).
2. For each record, adjust the orange selection to the true word boundaries; use loop playback.
3. Confirm/save, then export `manual_boundaries.json`.
4. Re-run the error comparison script with the exported file (human vs MFA).

Automatic proxy is **not** a human reference; it is only an interim estimate of MFA boundary error.
Files: `manual_reference_template.csv`, `records.json`, `manual_boundary_proxy_error.json`.
