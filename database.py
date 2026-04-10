import sqlite3
from pathlib import Path

DB_NAME = "siem.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS agents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        hostname TEXT NOT NULL,
        ip TEXT NOT NULL,
        last_seen TEXT NOT NULL,
        UNIQUE(hostname, ip)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS metrics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        hostname TEXT NOT NULL,
        ip TEXT NOT NULL,
        cpu REAL,
        memory REAL,
        disk REAL,
        timestamp TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        hostname TEXT NOT NULL,
        ip TEXT NOT NULL,
        source TEXT NOT NULL,
        service TEXT,
        level TEXT,
        message TEXT NOT NULL,
        timestamp TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS services (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        hostname TEXT NOT NULL,
        ip TEXT NOT NULL,
        service_name TEXT NOT NULL,
        active_state TEXT,
        sub_state TEXT,
        timestamp TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS file_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        hostname TEXT NOT NULL,
        ip TEXT NOT NULL,
        path TEXT NOT NULL,
        action TEXT NOT NULL,
        timestamp TEXT NOT NULL
    )
    """)

    conn.commit()
    conn.close()


def upsert_agent(hostname: str, ip: str, last_seen: str):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO agents (hostname, ip, last_seen)
    VALUES (?, ?, ?)
    ON CONFLICT(hostname, ip) DO UPDATE SET last_seen=excluded.last_seen
    """, (hostname, ip, last_seen))

    conn.commit()
    conn.close()


def insert_metrics(hostname: str, ip: str, metrics: dict):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO metrics (hostname, ip, cpu, memory, disk, timestamp)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (
        hostname,
        ip,
        metrics.get("cpu"),
        metrics.get("memory"),
        metrics.get("disk"),
        metrics.get("timestamp"),
    ))

    conn.commit()
    conn.close()


def insert_logs(hostname: str, ip: str, logs: list[dict]):
    if not logs:
        return

    conn = get_connection()
    cur = conn.cursor()

    cur.executemany("""
    INSERT INTO logs (hostname, ip, source, service, level, message, timestamp)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, [
        (
            hostname,
            ip,
            log.get("source", "journalctl"),
            log.get("service"),
            log.get("level"),
            log.get("message", ""),
            log.get("timestamp"),
        )
        for log in logs
    ])

    conn.commit()
    conn.close()


def insert_services(hostname: str, ip: str, services: list[dict]):
    if not services:
        return

    conn = get_connection()
    cur = conn.cursor()

    cur.executemany("""
    INSERT INTO services (hostname, ip, service_name, active_state, sub_state, timestamp)
    VALUES (?, ?, ?, ?, ?, ?)
    """, [
        (
            hostname,
            ip,
            svc.get("service_name"),
            svc.get("active_state"),
            svc.get("sub_state"),
            svc.get("timestamp"),
        )
        for svc in services
    ])

    conn.commit()
    conn.close()


def insert_file_events(hostname: str, ip: str, file_events: list[dict]):
    if not file_events:
        return

    conn = get_connection()
    cur = conn.cursor()

    cur.executemany("""
    INSERT INTO file_events (hostname, ip, path, action, timestamp)
    VALUES (?, ?, ?, ?, ?)
    """, [
        (
            hostname,
            ip,
            event.get("path"),
            event.get("action"),
            event.get("timestamp"),
        )
        for event in file_events
    ])

    conn.commit()
    conn.close()


def fetch_recent_metrics(limit: int = 50):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM metrics ORDER BY id DESC LIMIT ?", (limit,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def fetch_recent_logs(limit: int = 100):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM logs ORDER BY id DESC LIMIT ?", (limit,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def fetch_recent_services(limit: int = 100):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM services ORDER BY id DESC LIMIT ?", (limit,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def fetch_recent_file_events(limit: int = 100):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM file_events ORDER BY id DESC LIMIT ?", (limit,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def fetch_agents():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM agents ORDER BY last_seen DESC")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows
