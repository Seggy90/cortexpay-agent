#!/usr/bin/env bash
set -euo pipefail
mkdir -p .models
cd .models
fetch() {
    if [ ! -s "$1" ]; then
        curl -fSL --retry 3 "$2" -o "$1.partial"
        mv "$1.partial" "$1"
    fi
    echo "$3  $1" | sha256sum -c -
}
fetch llama.tar.gz https://github.com/ggml-org/llama.cpp/releases/download/b13494/llama-b13494-bin-ubuntu-x64.tar.gz 915b07b75f909bde5609a7632738b19c3beff3f802b0af9cf014d39669248cb1
fetch qwen.gguf https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf 74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db
tar xzf llama.tar.gz
exec llama-b13494/llama-server -m qwen.gguf -a cortex -c 8192 -np 1 --host 127.0.0.1 --port 8181 --jinja -t 3
