#!/usr/bin/env bash
source "$HOME/miniconda3/etc/profile.d/conda.sh"
conda activate mfa
echo "=== available acoustic (mandarin) ==="
mfa model download acoustic 2>&1 | grep -i mandarin || echo "(none)"
echo "=== available dictionary (mandarin) ==="
mfa model download dictionary 2>&1 | grep -i mandarin || echo "(none)"
