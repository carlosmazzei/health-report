#!/bin/bash
# Start both backend and frontend dev servers.
# Usage: ./run_dev.sh

set -e

echo "Starting Fitness Dashboard..."
echo ""

# Start FastAPI backend
echo "[backend] Starting FastAPI on http://localhost:8000"
cd "$(dirname "$0")"
uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Start Vite frontend
echo "[frontend] Starting Vite dev server on http://localhost:5173"
cd frontend
npm run dev &
FRONTEND_PID=$!

echo ""
echo "Dashboard: http://localhost:5173"
echo "API docs:  http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop both servers."

# Trap Ctrl+C to kill both
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait
