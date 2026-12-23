#!/bin/bash
set -eu
cd "$(dirname "$0")"
export STARVIEW_LOCAL_ONLY=1
if [ -d Review2026 ]; then
export STARVIEW_DATA_DIR="$PWD/private-data"
mkdir -p "$STARVIEW_DATA_DIR"
python3 - <<'PY'
import json,pathlib
p=pathlib.Path("private-data/projects.json")
if not p.exists():
 p.write_text(json.dumps([dict(name="Review2026",root=str(pathlib.Path("Review2026").resolve()))]))
PY
fi
if [ ! -x backend/.venv/bin/uvicorn ]; then
 python3 -m venv backend/.venv
 backend/.venv/bin/python -m pip install -r backend/requirements.txt
fi
if [ ! -x frontend/node_modules/.bin/vite ]; then (cd frontend && npm ci); fi
if [ ! -f local-model/model.gguf ] || [ ! -d local-model/node_modules/node-llama-cpp ]; then
 (cd local-model && npm ci && curl --connect-timeout 15 --max-time 300 -fLsS https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf -o model.download && echo "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db  model.download" | shasum -a 256 -c - && mv model.download model.gguf) || echo "Using local keyword excerpts only."
fi
(cd backend && exec .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000) &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
sleep 2
kill -0 "$pid"
cd frontend
npm run dev -- --strictPort --open
