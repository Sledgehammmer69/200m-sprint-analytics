#!/bin/bash

set -e

PROJECT_DIR="$HOME/data_project/200m-sprint-analytics"

echo "Stopping 200m Sprint Analytics..."

# Stop Streamlit
if [ -f "$PROJECT_DIR/.streamlit.pid" ]; then
    PID=$(cat "$PROJECT_DIR/.streamlit.pid")

    if kill -0 "$PID" 2>/dev/null; then
        kill "$PID"
        echo "Streamlit stopped."
    fi

    rm -f "$PROJECT_DIR/.streamlit.pid"
fi

# Stop Excel watcher
sudo systemctl stop excel-watcher.service
echo "Excel watcher stopped."

# Stop Airflow
cd "$PROJECT_DIR/airflow"
docker compose down

echo ""
echo "All local services stopped!"
