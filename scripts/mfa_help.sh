#!/usr/bin/env bash
source "$HOME/miniconda3/etc/profile.d/conda.sh"
conda activate mfa
echo "=== download help ==="
mfa model download --help
echo "=== list help ==="
mfa model list --help
