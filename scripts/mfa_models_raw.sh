#!/usr/bin/env bash
set -uo pipefail
source "$HOME/miniconda3/etc/profile.d/conda.sh"
conda activate mfa
echo "== list acoustic (raw, first 40) =="
mfa model list acoustic 2>&1 | head -40
echo "exit=${PIPESTATUS[0]}"
echo "== list dictionary (raw, first 40) =="
mfa model list dictionary 2>&1 | head -40
echo "exit=${PIPESTATUS[0]}"
echo "== search help =="
mfa model --help 2>&1 | head -30
