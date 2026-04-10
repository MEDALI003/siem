import json
from pathlib import Path
from datetime import datetime, timezone

STATE_FILE = Path("state/file_state.json")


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


def snapshot_directory(directory: str) -> dict:
    root = Path(directory)
    snapshot = {}

    if not root.exists():
        return snapshot

    for path in root.rglob("*"):
        if path.is_file():
            try:
                stat = path.stat()
                snapshot[str(path)] = {
                    "mtime": stat.st_mtime,
                    "size": stat.st_size
                }
            except Exception:
                continue

    return snapshot


def collect_file_events(directory: str) -> list[dict]:
    previous = load_state()
    current = snapshot_directory(directory)
    now = datetime.now(timezone.utc).isoformat()
    events = []

    old_paths = set(previous.keys())
    new_paths = set(current.keys())

    created = new_paths - old_paths
    deleted = old_paths - new_paths
    common = new_paths & old_paths

    for path in created:
        events.append({"path": path, "action": "created", "timestamp": now})

    for path in deleted:
        events.append({"path": path, "action": "deleted", "timestamp": now})

    for path in common:
        old_meta = previous.get(path, {})
        new_meta = current.get(path, {})
        if old_meta.get("mtime") != new_meta.get("mtime") or old_meta.get("size") != new_meta.get("size"):
            events.append({"path": path, "action": "modified", "timestamp": now})

    save_state(current)
    return events
