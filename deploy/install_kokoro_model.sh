#!/usr/bin/env bash
set -euo pipefail

MODEL_DIR="${1:-/opt/vesna/models/kokoro}"
RELEASE_BASE="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1"
MODEL_CARD_BASE="https://huggingface.co/hexgrad/Kokoro-82M/resolve/f3ff3571791e39611d31c381e3a41a3af07b4987"
LICENSE_URL="https://raw.githubusercontent.com/hexgrad/kokoro/dfb907a02bba8152ca444717ca5d78747ccb4bec/LICENSE"

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

download() {
  local url="$1"
  local file="$2"
  curl --fail --silent --show-error --location --retry 3 \
    --proto '=https' --proto-redir '=https' \
    "$url" --output "$TMP_DIR/$file"
}

download "$RELEASE_BASE/kokoro-v1.0.onnx" "kokoro-v1.0.onnx"
download "$RELEASE_BASE/voices-v1.0.bin" "voices-v1.0.bin"
download "$MODEL_CARD_BASE/README.md" "README.md"
download "$MODEL_CARD_BASE/VOICES.md" "VOICES.md"
download "$LICENSE_URL" "LICENSE"

printf '%s  %s\n' \
  'beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a' "$TMP_DIR/kokoro-v1.0.onnx" \
  'bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d' "$TMP_DIR/voices-v1.0.bin" \
  '91dcabced89db6f109b8786642f50402d3ee87450e8189589b6f85520e7f4d78' "$TMP_DIR/README.md" \
  'ec7e4941ad7e194af61e3455928528a9ff5360c7c505e412efab27d6a69ea106' "$TMP_DIR/VOICES.md" \
  'c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4' "$TMP_DIR/LICENSE" \
  | sha256sum --check -

mkdir -p "$MODEL_DIR"
chmod 0644 "$TMP_DIR/kokoro-v1.0.onnx" "$TMP_DIR/voices-v1.0.bin" \
  "$TMP_DIR/README.md" "$TMP_DIR/VOICES.md" "$TMP_DIR/LICENSE"
for file in kokoro-v1.0.onnx voices-v1.0.bin README.md VOICES.md LICENSE; do
  mv "$TMP_DIR/$file" "$MODEL_DIR/$file"
done
