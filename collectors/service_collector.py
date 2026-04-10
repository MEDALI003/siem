import subprocess
from datetime import datetime, timezone


def get_service_status(service_name: str) -> dict:
    timestamp = datetime.now(timezone.utc).isoformat()

    try:
        active = subprocess.run(
            ["systemctl", "is-active", service_name],
            capture_output=True,
            text=True,
            timeout=5
        )
        sub = subprocess.run(
            ["systemctl", "show", service_name, "--property=SubState", "--value"],
            capture_output=True,
            text=True,
            timeout=5
        )

        return {
            "service_name": service_name,
            "active_state": active.stdout.strip() if active.stdout else "unknown",
            "sub_state": sub.stdout.strip() if sub.stdout else "unknown",
            "timestamp": timestamp,
        }
    except Exception as exc:
        return {
            "service_name": service_name,
            "active_state": "error",
            "sub_state": str(exc),
            "timestamp": timestamp,
        }


def collect_services(services: list[str]) -> list[dict]:
    return [get_service_status(svc) for svc in services]
