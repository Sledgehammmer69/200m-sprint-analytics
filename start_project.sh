#!/bin/bash

set -e

PROJECT_DIR="$HOME/data_project/200m-sprint-analytics"
cd "$PROJECT_DIR"

echo "Starting 200m Sprint Analytics..."

# Start Airflow
echo "Starting Airflow..."
cd airflow
docker compose up -d
cd "$PROJECT_DIR"

# Start Excel watcher
echo "Starting Excel watcher..."
sudo systemctl start excel-watcher.service

# Start Streamlit
echo "Starting Streamlit..."

if [ -f .streamlit.pid ] && kill -0 "$(cat .streamlit.pid)" 2>/dev/null; then
    echo "Streamlit is already running."
else
    PYTHONPATH="$PROJECT_DIR" python -m streamlit run dashboard/app.py \
        > streamlit.log 2>&1 &
    echo $! > .streamlit.pid
fi

echo ""
echo "All local services started!"
echo "Streamlit: http://localhost:8501"
echo "Airflow:   http://localhost:8080"
