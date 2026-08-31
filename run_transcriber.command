#!/bin/sh
cd "$(dirname "$0")" || exit 1

if [ -x ".venv/bin/python" ]; then
    .venv/bin/python transcriber.py
else
    python3 transcriber.py
fi
