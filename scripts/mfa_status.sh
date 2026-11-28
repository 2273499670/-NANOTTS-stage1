#!/usr/bin/env bash
echo "== miniconda =="
if [ -x "$HOME/miniconda3/bin/conda" ]; then
  "$HOME/miniconda3/bin/conda" --version
else
  echo "not installed"
fi
echo "== installer =="
ls -lh /tmp/miniconda.sh 2>/dev/null || echo "no installer"
echo "== envs =="
ls -1 "$HOME/miniconda3/envs" 2>/dev/null || echo "none"
echo "== procs =="
pgrep -af 'conda|mamba|curl|mfa' || echo "no procs"
echo "== pkgs cache =="
du -sh "$HOME/miniconda3/pkgs" 2>/dev/null || echo "no cache"
echo "== net test =="
curl -s -o /dev/null -w 'tuna miniconda http=%{http_code} time=%{time_total}s speed=%{speed_download}B/s\n' --max-time 20 -r 0-2000000 https://mirrors.tuna.tsinghua.edu.cn/anaconda/miniconda/Miniconda3-latest-Linux-x86_64.sh
curl -s -o /dev/null -w 'repo.anaconda http=%{http_code} time=%{time_total}s speed=%{speed_download}B/s\n' --max-time 20 -r 0-2000000 https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
