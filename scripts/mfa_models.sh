#!/usr/bin/env bash
set -uo pipefail
source "$HOME/miniconda3/etc/profile.d/conda.sh"
conda activate mfa
echo "== mfa version =="
mfa version
echo "== acoustic models (mandarin) =="
mfa model list acoustic 2>&1 | grep -i mandarin || echo "(no mandarin match / list failed)"
echo "== dictionaries (mandarin) =="
mfa model list dictionary 2>&1 | grep -i mandarin || echo "(no mandarin match / list failed)"
