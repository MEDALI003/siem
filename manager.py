from datetime import datetime, timezone
from fastapi import FastAPI, Request, Header, HTTPException
from database import (
    init_db,
    upsert_agent,
    insert_metrics,
    insert_logs,
    insert_services,
    insert_file_events,
    fetch_recent_metrics,
    fetch_recent_logs,
    fetch_recent_services,
    fetch_recent_file_events,
    fetch_agents,
)

API_KEY = "supersecretkey"

app = FastAPI(title="Mini SIEM Manager")

init_db()


@app.get("/")
def home():
    return {"status": "manager running"}


@app.post("/ingest")
async def ingest(request: Request, x_api_key: str = Header(default=None)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Forbidden")

    payload = await request.json()
    print("FULL PAYLOAD:", payload)

    agent_info = payload.get("agent", {})
    hostname = agent_info.get("hostname", "unknown")
    client_ip = request.client.host
    seen_at = datetime.now(timezone.utc).isoformat()

    # force real sender IP
    agent_info["ip"] = client_ip
    payload["agent"] = agent_info

    upsert_agent(hostname, client_ip, seen_at)

    metrics = payload.get("metrics", {})
    logs = payload.get("logs", [])
    services = payload.get("services", [])
    file_events = payload.get("file_events", [])

    if metrics:
        metrics["timestamp"] = metrics.get("timestamp", seen_at)
        insert_metrics(hostname, client_ip, metrics)

        # basic SIEM alert: high CPU
        if metrics.get("cpu", 0) > 80:
            print(f"[ALERT] HIGH CPU on {hostname} ({client_ip}): {metrics['cpu']}%")

    if logs:
        insert_logs(hostname, client_ip, logs)

        # basic SIEM alert: failed ssh password
        for log in logs:
            msg = log.get("message", "")
            if "Failed password" in msg or "authentication failure" in msg:
                print(f"[ALERT] SSH AUTH FAILURE on {hostname} ({client_ip})")
                print(f"        LOG: {msg}")

    if services:
        insert_services(hostname, client_ip, services)

        # basic SIEM alert: watched service inactive or failed
        for svc in services:
            if svc.get("active_state") in ("inactive", "failed"):
                print(
                    f"[ALERT] SERVICE DOWN on {hostname} ({client_ip}) - "
                    f"{svc.get('service_name')}"
                )

    if file_events:
        insert_file_events(hostname, client_ip, file_events)

        # basic SIEM alert: file modified/created/deleted
        for event in file_events:
            print(
                f"[FILE EVENT] {hostname} ({client_ip}) - "
                f"{event.get('action')} - {event.get('path')}"
            )

    print(f"[+] Data received from {hostname} ({client_ip})")
    return {"status": "stored"}


@app.get("/agents")
def get_agents():
    return {"agents": fetch_agents()}


@app.get("/metrics")
def get_metrics(limit: int = 50):
    return {"metrics": fetch_recent_metrics(limit)}


@app.get("/logs")
def get_logs(limit: int = 100):
    return {"logs": fetch_recent_logs(limit)}


@app.get("/services")
def get_services(limit: int = 100):
    return {"services": fetch_recent_services(limit)}


@app.get("/file-events")
def get_file_events(limit: int = 100):
    return {"file_events": fetch_recent_file_events(limit)}
