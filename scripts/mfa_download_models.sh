#!/usr/bin/env bash
source "$HOME/miniconda3/etc/profile.d/conda.sh"
conda activate mfa
echo "=== download acoustic mandarin_mfa v3.0.0 ==="
mfa model download acoustic mandarin_mfa --version v3.0.0
echo "=== download dictionary mandarin_china_mfa v3.0.0 ==="
mfa model download dictionary mandarin_china_mfa --version v3.0.0
echo "=== locally saved acoustic ==="
mfa model list acoustic
echo "=== locally saved dictionary ==="
mfa model list dictionary
echo "=== MFA root ==="
python - <<'PY'
import os
from montreal_forced_aligner.config import MFA_ROOT_DIR
print(MFA_ROOT_DIR)
PY
