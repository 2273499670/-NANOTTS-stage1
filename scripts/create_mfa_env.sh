#!/usr/bin/env bash
set -uo pipefail
source "$HOME/miniconda3/etc/profile.d/conda.sh"

CHANNEL="https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud/conda-forge"

if conda env list | grep -q "/envs/mfa"; then
  echo "env mfa already exists"
else
  echo "creating env mfa from $CHANNEL"
  conda create -y -n mfa --override-channels -c "$CHANNEL" \
    montreal-forced-aligner
fi

conda activate mfa
echo "== python =="
python --version
echo "== mfa =="
mfa version
