#!/usr/bin/env bash
# Sets up a fully offline local LLM backend for CATERYA Tech Enterprise via Ollama.
# For llama.cpp direct usage instead, download a GGUF model and set
# LLAMACPP_MODEL_PATH in your .env — no script needed beyond `pip install llama-cpp-python`.
set -euo pipefail

echo "=== CTE Hybrid LLM Setup ==="

if ! command -v ollama >/dev/null 2>&1; then
  echo "Ollama not found. Install it from https://ollama.com/download for your OS,"
  echo "then re-run this script."
  exit 1
fi

MODEL="${OLLAMA_MODEL:-llama3.1:8b-instruct-q4_K_M}"
echo "Pulling local model: $MODEL"
ollama pull "$MODEL"

echo "Starting Ollama server (if not already running)..."
ollama serve >/dev/null 2>&1 &
sleep 2

echo "Done. Set OLLAMA_MODEL=$MODEL and CTE_MODE=offline (or hybrid) in your .env."
