#!/usr/bin/env bash
# Installs one speech engine for src/absurd_voice.py on a GitHub runner: bash scripts/absurd_voice_setup.sh qwen-design|qwen-custom|chatterbox|turbo|kokoro
set -euo pipefail
python -m pip install -q -U pip "setuptools<81" wheel
T="--extra-index-url https://download.pytorch.org/whl/cpu"
case "$1" in
  qwen*) pip install -q $T torch==2.8.0+cpu torchaudio==2.8.0+cpu qwen-tts==0.1.1 ;;
  chatterbox|turbo) pip install -q $T torch==2.6.0+cpu torchaudio==2.6.0+cpu chatterbox-tts==0.1.7 ;;
  kokoro) pip install -q $T torch==2.8.0+cpu ;;
esac
pip install -q faster-whisper librosa soundfile pyworld resemblyzer kokoro-onnx==0.6.1 -r requirements.txt
bash "$(dirname "$0")/get_voice.sh"
