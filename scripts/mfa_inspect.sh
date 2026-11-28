#!/usr/bin/env bash
source "$HOME/miniconda3/etc/profile.d/conda.sh"
conda activate mfa
echo "=== inspect acoustic ==="
mfa model inspect acoustic mandarin_mfa 2>&1 | head -40
echo "=== inspect dictionary ==="
mfa model inspect dictionary mandarin_china_mfa 2>&1 | head -40
echo "=== locate model files ==="
find "$HOME" -maxdepth 7 -iname '*mandarin*' 2>/dev/null | grep -v miniconda3 | head -40
