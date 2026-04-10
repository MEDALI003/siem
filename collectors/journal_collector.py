import json
import subprocess
from pathlib import Path
from datetime import datetime, timezone

STATE_FILE = Path("state/journal_state.json")


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except Exception:
            return {}
    return {}


def save_state(state: dict):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2))


def collect_journal_logs(services: list[str], interval_seconds: int) -> list[dict]:
    state = load_state()
    logs = []
    now = datetime.now(timezone.utc).isoformat()

    for service in services:
        last_time = state.get(service)
        if last_time:
            cmd = ["journalctl", "-u", service, "--since", last_time, "--no-pager", "-o", "short-iso"]
        else:
            cmd = ["journalctl", "-u", service, "--since", f"{interval_seconds + 5} seconds ago", "--no-pager", "-o", "short-iso"]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
                for line in lines:
                    logs.append({
                        "source": "journalctl",
                        "service": service,
                        "level": "info",
                        "message": line,
                        "timestamp": now
                    })
        except Exception as exc:
            logs.append({
                "source": "journalctl",
                "service": service,
                "level": "error",
                "message": f"journal read error: {exc}",
                "timestamp": now
            })

        state[service] = now

    save_state(state)
    return logs
