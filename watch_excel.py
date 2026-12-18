import json
import subprocess
import time
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
EXCEL_FILE = PROJECT_DIR / "data" / "200m_training_records.xlsx"
STATE_FILE = PROJECT_DIR / "data" / ".excel_watcher_state.json"
AIRFLOW_DIR = PROJECT_DIR / "airflow"

DAG_ID = "sprint_analytics_pipeline"

CHECK_INTERVAL = 2
STABLE_SECONDS = 5
RETRY_SECONDS = 10


def fingerprint():
    if not EXCEL_FILE.exists():
        return None

    stat = EXCEL_FILE.stat()
    return {
        "modified_ns": stat.st_mtime_ns,
        "size": stat.st_size,
    }


def load_state():
    if not STATE_FILE.exists():
        return None

    try:
        return json.loads(STATE_FILE.read_text())
    except (json.JSONDecodeError, OSError) as error:
        print(f"Could not read state file: {error}", flush=True)
        return None


def save_state(current):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary_file = STATE_FILE.with_suffix(".tmp")

    temporary_file.write_text(json.dumps(current))
    temporary_file.replace(STATE_FILE)


def trigger_dag():
    command = [
        "/usr/bin/docker",
        "compose",
        "exec",
        "-T",
        "airflow-scheduler",
        "airflow",
        "dags",
        "trigger",
        DAG_ID,
    ]

    subprocess.run(
        command,
        cwd=AIRFLOW_DIR,
        check=True,
        timeout=60,
    )


def main():
    current = fingerprint()

    if current is None:
        print(f"Excel file not found: {EXCEL_FILE}", flush=True)
        return

    previous = load_state()

    if previous is None:
        save_state(current)
        previous = current
        print("Initial Excel state recorded. Waiting for new changes.", flush=True)

    print("Persistent Excel watcher started.", flush=True)
    print(f"Watching: {EXCEL_FILE}", flush=True)

    candidate = None
    changed_at = None

    while True:
        current = fingerprint()

        if current is None or current == previous:
            candidate = None
            changed_at = None
            time.sleep(CHECK_INTERVAL)
            continue

        if current != candidate:
            candidate = current
            changed_at = time.monotonic()
            print("Excel change detected. Waiting for stable save...", flush=True)

        elif time.monotonic() - changed_at >= STABLE_SECONDS:
            print("File stable. Triggering Airflow...", flush=True)

            try:
                trigger_dag()
                save_state(current)

                previous = current
                candidate = None
                changed_at = None

                print("Airflow trigger successful. State saved.", flush=True)

            except (
                subprocess.CalledProcessError,
                subprocess.TimeoutExpired,
                OSError,
            ) as error:
                print(
                    f"Trigger or state save failed: {error}. "
                    f"Retrying in {RETRY_SECONDS} seconds.",
                    flush=True,
                )
                time.sleep(RETRY_SECONDS)

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Watcher stopped.", flush=True)
