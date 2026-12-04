#!/usr/bin/env bash
# One-time (per container) setup for the sketch pipeline on Linux/macOS.
set -euo pipefail
cd "$(dirname "$0")/../.."
PYBIN=$(command -v python3.12 || command -v python3)
[ -x .venv/bin/python ] || "$PYBIN" -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q kokoro-onnx soundfile faster-whisper huggingface_hub numpy
[ -f models/kokoro/voices.npz ] || .venv/bin/python scripts/download_models.py \
  --voices bm_fable,bm_george,bm_lewis,bm_daniel,am_michael,am_fenrir,am_puck,af_heart,bf_emma
npm install --ignore-scripts --no-audit --no-fund >/dev/null
# Chatterbox narrator (the channel voice) in its own Python 3.11 venv: PyTorch, ~5 GB, a few minutes the first time.
# setuptools<81 keeps pkg_resources, which Chatterbox's watermarker still imports.
if [ ! -x .venv-tts/bin/python ] || ! .venv-tts/bin/python -c "import chatterbox, faster_whisper" 2>/dev/null; then
  if command -v uv >/dev/null; then
    uv venv -q -p 3.11 .venv-tts && VIRTUAL_ENV="$PWD/.venv-tts" uv pip install -q chatterbox-tts faster-whisper "setuptools<81"
  else
    "$(command -v python3.11 || command -v python3.12)" -m venv .venv-tts
    .venv-tts/bin/pip install -q chatterbox-tts faster-whisper "setuptools<81"
  fi
fi
bash src/doc3d/fetch_assets.sh   # 3D reconstruction assets (characters, HDR skies)
echo "setup ok"
