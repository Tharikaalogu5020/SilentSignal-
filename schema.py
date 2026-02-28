"""
SilentSignal - Database Schema Viewer
Run this file to see the current database schema and sample data.

Usage:  python schema.py
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'silentsignal.db')

SCHEMA_SQL = """
-- ═══════════════════════════════════════════════════════════════════
--   SILENTSIGNAL DATABASE SCHEMA
-- ═══════════════════════════════════════════════════════════════════
--
-- TABLE 1: users
--   Stores registered user profiles.
--   Each user registers their name, phone, and email once.
--   This avoids needing to re-enter info during an emergency.
--
CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,  -- Auto-generated unique ID
    name        TEXT    NOT NULL,                   -- User's full name
    phone       TEXT    NOT NULL,                   -- User's phone number
    email       TEXT,                               -- Optional email address
    created_at  TEXT    DEFAULT (datetime('now'))   -- Registration timestamp
);

-- TABLE 2: sos_alerts
--   Every SOS event is stored as one row in this table.
--   The 'status' column tells us if the alert is still active or resolved.
--
CREATE TABLE IF NOT EXISTS sos_alerts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT, -- Auto-generated alert ID
    user_name    TEXT    NOT NULL,                  -- Name from users table
    phone        TEXT    NOT NULL,                  -- Phone from users table
    latitude     REAL    NOT NULL,                  -- GPS latitude (e.g. 28.6139)
    longitude    REAL    NOT NULL,                  -- GPS longitude (e.g. 77.2090)
    accuracy     REAL,                              -- Location accuracy in meters
    timestamp    TEXT    NOT NULL,                  -- When the SOS was triggered
    status       TEXT    DEFAULT 'active',          -- 'active' or 'resolved'
    resolved_at  TEXT,                              -- When admin marked it resolved
    notes        TEXT                               -- Admin notes on resolution
);
"""

def view_schema():
    if not os.path.exists(DB_PATH):
        print("❌ Database not found. Run app.py first to create it.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    print("=" * 60)
    print("  SILENTSIGNAL DATABASE CONTENTS")
    print("=" * 60)

    # Show tables
    tables = cursor.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    print(f"\n📋 Tables: {[t[0] for t in tables]}\n")

    # Show users
    print("─── users ─────────────────────────────────────────────────")
    users = cursor.execute("SELECT * FROM users ORDER BY id DESC LIMIT 10").fetchall()
    if users:
        print(f"{'ID':<5} {'Name':<20} {'Phone':<20} {'Created':<20}")
        print("-" * 65)
        for u in users:
            print(f"{u[0]:<5} {u[1]:<20} {u[2]:<20} {u[4][:19]:<20}")
    else:
        print("  (no users registered yet)")

    # Show alerts
    print("\n─── sos_alerts ─────────────────────────────────────────────")
    alerts = cursor.execute("SELECT * FROM sos_alerts ORDER BY id DESC LIMIT 10").fetchall()
    if alerts:
        print(f"{'ID':<5} {'Name':<15} {'Lat':<12} {'Lng':<12} {'Status':<10} {'Time':<20}")
        print("-" * 74)
        for a in alerts:
            print(f"{a[0]:<5} {a[1]:<15} {a[3]:<12.4f} {a[4]:<12.4f} {a[7]:<10} {a[6][:19]:<20}")
    else:
        print("  (no SOS alerts yet)")

    conn.close()
    print("\n" + "=" * 60)
    print("  SCHEMA SQL")
    print("=" * 60)
    print(SCHEMA_SQL)

if __name__ == '__main__':
    view_schema()
