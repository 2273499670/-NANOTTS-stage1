#!/usr/bin/env bash
# Install MFA in an isolated conda env (WSL2 Ubuntu). Does NOT touch system python.
set -uo pipefail

PROJ="/mnt/c/Users/61522/RiderProjects/NANO_TTS"
OUT="$PROJ/data/mfa"
mkdir -p "$OUT"

echo "[setup] start $(date -Is)"
echo "[setup] host: $(lsb_release -ds 2>/dev/null || echo unknown) / $(uname -m)"

CONDA_HOME="$HOME/miniconda3"
if [ ! -x "$CONDA_HOME/bin/conda" ]; then
  echo "[setup] installing Miniconda to $CONDA_HOME"
  if command -v curl >/dev/null 2>&1; then
    curl -L --fail -o /tmp/miniconda.sh https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
  else
    wget -O /tmp/miniconda.sh https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
  fi
  bash /tmp/miniconda.sh -b -p "$CONDA_HOME"
else
  echo "[setup] Miniconda already present"
fi

source "$CONDA_HOME/etc/profile.d/conda.sh"

if ! conda env list | grep -q "/envs/mfa"; then
  echo "[setup] creating conda env 'mfa' (conda-forge only)"
  conda create -y -n mfa --override-channels -c conda-forge montreal-forced-aligner \
    || { echo "[setup] conda create FAILED"; exit 1; }
else
  echo "[setup] conda env 'mfa' already exists"
fi

conda activate mfa
echo "[setup] python: $(python --version 2>&1)"
echo "[setup] mfa: $(mfa version 2>&1)"

echo "[setup] === acoustic models matching mandarin ==="
mfa model list acoustic 2>&1 | grep -i mandarin || true
echo "[setup] === dictionaries matching mandarin ==="
mfa model list dictionary 2>&1 | grep -i mandarin || true

echo "[setup] downloading mandarin acoustic model + dictionary"
mfa model download acoustic mandarin_mfa || echo "[setup] acoustic download failed"
mfa model download dictionary mandarin_mfa || echo "[setup] dictionary download failed"

echo "[setup] === installed models ==="
mfa model list acoustic 2>&1 | grep -i mandarin || true
mfa model list dictionary 2>&1 | grep -i mandarin || true

echo "[setup] DONE $(date -Is)"
