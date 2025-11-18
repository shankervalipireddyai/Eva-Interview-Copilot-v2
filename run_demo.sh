#!/usr/bin/env bash
echo "Start backend (invisible_assistant_v2/backend):"
echo "  python -m venv .venv"
echo "  source .venv/bin/activate"
echo "  pip install -r requirements.txt"
echo "  uvicorn app:app --reload --host 127.0.0.1 --port 8000"
echo ""
echo "Then start Electron (invisible_assistant_v2/electron):"
echo "  cd electron && npm install && npm start"
