import json
import socket
import time
from pathlib import Path

import requests

from collectors.metrics_collector import collect_metrics
from collectors.journal_collector import collect_journal_logs
from collectors.service_collector import collect_services
from collectors.file_collector import collect_file_events


CONFIG_FILE = Path("config.json")


def load_config() -> dict:
    return json.loads(CONFIG_FILE.read_text())


def get_hostname() -> str:
    return socket.gethostname()


def build_payload(config: dict) -> dict:
    interval_seconds = int(config.get("interval_seconds", 20))
    journal_services = config.get("journal_services", [])
    watch_services = config.get("watch_services", [])
    watch_directory = config.get("watch_directory", "/tmp/siem_watch")

    payload = {
        "agent": {
            "hostname": get_hostname()
        },
        "metrics": collect_metrics(),
        "logs": collect_journal_logs(journal_services, interval_seconds),
        "services": collect_services(watch_services),
        "file_events": collect_file_events(watch_directory),
    }

    return payload


def send_payload(config: dict, payload: dict):
    headers = {"X-API-KEY": config["api_key"]}
    response = requests.post(
        config["manager_url"],
        json=payload,
        headers=headers,
        timeout=10
    )
    response.raise_for_status()
    return response


def main():
    config = load_config()
    interval_seconds = int(config.get("interval_seconds", 20))

    print("[*] Agent started")
    print(f"[*] Sending to: {config['manager_url']}")
    print(f"[*] Interval: {interval_seconds} seconds")

    while True:
        try:
            payload = build_payload(config)
            response = send_payload(config, payload)
            print(f"[+] Sent successfully: {response.status_code}")
        except Exception as exc:
            print(f"[!] Send failed: {exc}")

        time.sleep(interval_seconds)


if __name__ == "__main__":
    main()
