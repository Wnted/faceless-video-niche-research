#!/usr/bin/env bash
# The two files behind every voice (Kokoro, Apache 2.0) -> models/kokoro.onnx and models/voices.bin. Used by every workflow that speaks.
# First our own copy (branch "voice-files" of this repo: never delete it), then the maker's page. A file counts only when its checksum is right, also one from the cache.
# Exit 1 with a plain reason when neither address has the right file. Test: tests/test_get_voice.py
set -uo pipefail
cd "${VOICE_ROOT:-$(dirname "$0")/..}" || exit 1
OURS=${VOICE_OURS:-https://raw.githubusercontent.com/Wnted/faceless-video-niche-research/voice-files}
MAKER=${VOICE_MAKER:-https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0}
WAIT=${VOICE_WAIT:-5}
mkdir -p models
right() { echo "$2  $1" | sha256sum -c --status 2>/dev/null; }
get() { # name in models/, name on the page, checksum
  if [ -f "models/$1" ]; then right "models/$1" "$3" && return 0; echo "models/$1 is damaged, getting it again"; fi
  for base in "$OURS" "$MAKER"; do
    if curl -sSLf --retry 3 --retry-delay "$WAIT" --connect-timeout 20 -o "models/$1.part" "$base/$2" && right "models/$1.part" "$3"; then
      mv -f "models/$1.part" "models/$1"; echo "models/$1 from $base"; return 0; fi
    echo "::warning::voice file $2 not usable from $base"
  done
  rm -f "models/$1.part"
  echo "::error::No voice: $2 is at neither address with the right checksum. Put it back in the branch voice-files of this repo."; return 1
}
get kokoro.onnx kokoro-v1.0.int8.onnx 6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb &&
get voices.bin voices-v1.0.bin bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d
