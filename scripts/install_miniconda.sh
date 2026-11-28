#!/usr/bin/env bash
set -euo pipefail
CONDA_HOME="$HOME/miniconda3"
if [ -x "$CONDA_HOME/bin/conda" ]; then
  echo "already installed: $("$CONDA_HOME/bin/conda" --version)"
  exit 0
fi
echo "downloading Miniconda from TUNA mirror"
curl -L --fail --retry 3 -o /tmp/miniconda.sh \
  https://mirrors.tuna.tsinghua.edu.cn/anaconda/miniconda/Miniconda3-latest-Linux-x86_64.sh
ls -lh /tmp/miniconda.sh
bash /tmp/miniconda.sh -b -p "$CONDA_HOME"
echo "installed: $("$CONDA_HOME/bin/conda" --version)"
