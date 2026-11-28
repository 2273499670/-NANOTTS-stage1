#!/usr/bin/env bash
# Download open-source Mandarin corpora for NANOTTS. Run inside WSL2.
#
#   bash scripts/download_datasets.sh            # AISHELL-3 (default)
#   DATA_DIR=/data/nanotts bash scripts/download_datasets.sh
#
# AISHELL-3: 218 speakers, ~85h, 24kHz, Apache-2.0 (see openslr.org/93).
set -euo pipefail

DATA_DIR="${DATA_DIR:-data/raw}"
mkdir -p "$DATA_DIR"

download() {
  local url="$1" out="$2"
  if [ -f "$out" ]; then
    echo "already exists: $out"
    return
  fi
  echo "downloading: $url"
  curl -L --fail --retry 3 -o "$out" "$url"
}

case "${1:-aishell3}" in
  aishell3)
    download "https://www.openslr.org/resources/93/data_aishell3.tgz" \
      "$DATA_DIR/data_aishell3.tgz"
    echo "extracting..."
    tar -xzf "$DATA_DIR/data_aishell3.tgz" -C "$DATA_DIR"
    echo "extracted to $DATA_DIR/data_aishell3"
    ;;
  *)
    echo "usage: $0 {aishell3}" >&2
    exit 1
    ;;
esac

echo "done."
