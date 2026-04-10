from datetime import datetime, timezone
import psutil


def collect_metrics() -> dict:
    return {
        "cpu": psutil.cpu_percent(interval=None),
        "memory": psutil.virtual_memory().percent,
        "disk": psutil.disk_usage("/").percent,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
