#!/usr/bin/env bash
set -u
BASE=/mnt/c/Users/61522/RiderProjects/NANO_TTS/data/mfa/m4_p1
DICT=$BASE/lexicon/corpus_pinyin_ipa.dict
source ~/miniconda3/etc/profile.d/conda.sh
conda activate mfa
cd /home/neo || exit 1
rm -rf "$BASE/aligned"
mfa align "$BASE/corpus" "$DICT" mandarin_mfa "$BASE/aligned" \
  --ignore_oovs --no_tokenization --num_jobs 2 --clean --verbose \
  --temporary_directory /home/neo/mfa_temp_m4_p1 2>&1 | tee "$BASE/align.log"
echo "MFA_EXIT=${PIPESTATUS[0]}"
