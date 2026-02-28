"""
SilentSignal - Emergency Alert System
Flask Backend with WebSocket (Flask-SocketIO) + SQLite Database

How it works:
1. User registers their name and phone number
2. When they shake their phone 3 times in 5 seconds, frontend sends SOS
3. Flask receives the SOS, saves it to SQLite, and broadcasts via WebSocket
4. Admin dashboard immediately receives the alert in real-time
"""

from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
from flask_cors import CORS
import sqlite3
import os
from datetime import datetime

# ─── App Configuration ────────────────────────────────────────────────────────
app = Flask(__name__)
app.config['SECRET_KEY'] = 'silentsignal-secret-key-2024'  # Change this in production!
CORS(app)  # Allow cross-origin requests from frontend

# WebSocket setup (allows_async mode for real-time communication)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading', logger=False, engineio_logger=False)

# Database file path
DB_PATH = os.path.join(os.path.dirname(__file__), 'silentsignal.db')

# ─── Database Setup ───────────────────────────────────────────────────────────
def init_database():
    """
    Create the SQLite database and tables if they don't exist.
    We have two tables:
      - users: store registered user profiles
      - sos_alerts: store emergency alert records
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Users table – stores user profile information
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            phone       TEXT NOT NULL,
            email       TEXT,
            created_at  TEXT DEFAULT (datetime('now'))
        )
    ''')

    # SOS Alerts table – every emergency event is stored here
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sos_alerts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name   TEXT NOT NULL,
            phone       TEXT NOT NULL,
            latitude    REAL NOT NULL,
            longitude   REAL NOT NULL,
            accuracy    REAL,
            timestamp   TEXT NOT NULL,
            status      TEXT DEFAULT 'active',   -- 'active' or 'resolved'
            resolved_at TEXT,
            notes       TEXT
        )
    ''')

    conn.commit()
    conn.close()
    print("[OK] Database initialized successfully")


def get_db_connection():
    """Helper function to create a database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Returns rows as dict-like objects
    return conn


# ─── Page Routes ─────────────────────────────────────────────────────────────
@app.route('/')
def index():
    """Main user page – where users register and trigger SOS."""
    return render_template('index.html')


@app.route('/admin')
def admin():
    """Admin dashboard – shows all incoming SOS alerts in real-time."""
    return render_template('admin.html')


# ─── REST API Endpoints ───────────────────────────────────────────────────────
@app.route('/api/register', methods=['POST'])
def register_user():
    """
    Register a new user (or update existing).
    Body: { name, phone, email }
    """
    data = request.get_json()
    name  = data.get('name', '').strip()
    phone = data.get('phone', '').strip()
    email = data.get('email', '').strip()

    if not name or not phone:
        return jsonify({'success': False, 'message': 'Name and phone are required'}), 400

    conn = get_db_connection()
    conn.execute(
        'INSERT INTO users (name, phone, email) VALUES (?, ?, ?)',
        (name, phone, email)
    )
    conn.commit()
    conn.close()

    return jsonify({'success': True, 'message': f'User {name} registered successfully!'})


@app.route('/api/sos', methods=['POST'])
def receive_sos():
    """
    Receive an SOS alert from the user's device.
    Body: { user_name, phone, latitude, longitude, accuracy, timestamp }

    This endpoint:
    1. Validates the incoming data
    2. Saves the alert to the database
    3. Broadcasts the alert to ALL connected admin dashboards via WebSocket
    """
    data = request.get_json()

    # Validate required fields
    required = ['user_name', 'phone', 'latitude', 'longitude']
    for field in required:
        if field not in data:
            return jsonify({'success': False, 'message': f'Missing field: {field}'}), 400

    user_name = data['user_name']
    phone     = data['phone']
    latitude  = float(data['latitude'])
    longitude = float(data['longitude'])
    accuracy  = float(data.get('accuracy', 0))
    timestamp = data.get('timestamp', datetime.now().isoformat())

    # Save to database
    conn = get_db_connection()
    cursor = conn.execute(
        '''INSERT INTO sos_alerts (user_name, phone, latitude, longitude, accuracy, timestamp)
           VALUES (?, ?, ?, ?, ?, ?)''',
        (user_name, phone, latitude, longitude, accuracy, timestamp)
    )
    alert_id = cursor.lastrowid
    conn.commit()
    conn.close()

    # Build alert payload for broadcasting
    alert_payload = {
        'id':        alert_id,
        'user_name': user_name,
        'phone':     phone,
        'latitude':  latitude,
        'longitude': longitude,
        'accuracy':  accuracy,
        'timestamp': timestamp,
        'status':    'active',
        'maps_url':  f'https://www.google.com/maps?q={latitude},{longitude}'
    }

    # BROADCAST to all connected admin dashboards instantly via WebSocket
    socketio.emit('new_sos_alert', alert_payload)
    print(f"[SOS] ALERT from {user_name} ({phone}) @ {latitude}, {longitude}")

    return jsonify({
        'success': True,
        'message': 'SOS alert sent successfully!',
        'alert_id': alert_id
    })


@app.route('/api/alerts', methods=['GET'])
def get_all_alerts():
    """
    Get all SOS alerts for the admin dashboard.
    Query params:
      - status: 'active' | 'resolved' | 'all' (default: 'all')
      - limit:  number of records (default: 50)
    """
    status = request.args.get('status', 'all')
    limit  = int(request.args.get('limit', 50))

    conn = get_db_connection()
    if status == 'all':
        rows = conn.execute(
            'SELECT * FROM sos_alerts ORDER BY id DESC LIMIT ?', (limit,)
        ).fetchall()
    else:
        rows = conn.execute(
            'SELECT * FROM sos_alerts WHERE status = ? ORDER BY id DESC LIMIT ?',
            (status, limit)
        ).fetchall()
    conn.close()

    alerts = []
    for row in rows:
        alert = dict(row)
        alert['maps_url'] = f"https://www.google.com/maps?q={row['latitude']},{row['longitude']}"
        alerts.append(alert)

    return jsonify({'success': True, 'alerts': alerts, 'count': len(alerts)})


@app.route('/api/alerts/<int:alert_id>/resolve', methods=['POST'])
def resolve_alert(alert_id):
    """
    Mark an SOS alert as resolved.
    Body: { notes } (optional)
    Broadcasts resolution to all connected clients via WebSocket.
    """
    data  = request.get_json() or {}
    notes = data.get('notes', '')

    conn = get_db_connection()
    alert = conn.execute('SELECT * FROM sos_alerts WHERE id = ?', (alert_id,)).fetchone()

    if not alert:
        conn.close()
        return jsonify({'success': False, 'message': 'Alert not found'}), 404

    conn.execute(
        'UPDATE sos_alerts SET status = ?, resolved_at = ?, notes = ? WHERE id = ?',
        ('resolved', datetime.now().isoformat(), notes, alert_id)
    )
    conn.commit()
    conn.close()

    # Notify all dashboards that this alert is resolved
    socketio.emit('alert_resolved', {'id': alert_id, 'notes': notes})
    print(f"[OK] Alert #{alert_id} marked as resolved")

    return jsonify({'success': True, 'message': f'Alert #{alert_id} resolved.'})


@app.route('/api/stats/detailed', methods=['GET'])
def get_detailed_stats():
    """
    Detailed statistics for the Statistics dashboard view.
    Returns:
      - daily_counts: alert counts for last 7 days
      - top_users: top 5 users by alert count
      - status_breakdown: active vs resolved counts
      - avg_resolution_minutes: average time to resolve
      - peak_hour: hour of day with most alerts
      - total_users: unique users who sent SOS
    """
    conn = get_db_connection()

    # Daily alert counts for last 7 days
    daily_rows = conn.execute("""
        SELECT DATE(timestamp) as day, COUNT(*) as count
        FROM sos_alerts
        WHERE timestamp >= DATE('now', '-6 days')
        GROUP BY DATE(timestamp)
        ORDER BY day ASC
    """).fetchall()

    # Top 5 users by alert count
    top_users_rows = conn.execute("""
        SELECT user_name, phone, COUNT(*) as alert_count,
               SUM(CASE WHEN status='active' THEN 1 ELSE 0 END) as active_count,
               SUM(CASE WHEN status='resolved' THEN 1 ELSE 0 END) as resolved_count
        FROM sos_alerts
        GROUP BY phone
        ORDER BY alert_count DESC
        LIMIT 5
    """).fetchall()

    # Status breakdown
    total    = conn.execute('SELECT COUNT(*) FROM sos_alerts').fetchone()[0]
    active   = conn.execute('SELECT COUNT(*) FROM sos_alerts WHERE status="active"').fetchone()[0]
    resolved = conn.execute('SELECT COUNT(*) FROM sos_alerts WHERE status="resolved"').fetchone()[0]

    # Average resolution time in minutes
    avg_res = conn.execute("""
        SELECT AVG(
            (JULIANDAY(resolved_at) - JULIANDAY(timestamp)) * 24 * 60
        ) as avg_minutes
        FROM sos_alerts
        WHERE status='resolved' AND resolved_at IS NOT NULL
    """).fetchone()[0]

    # Peak alert hour
    peak_hour_row = conn.execute("""
        SELECT CAST(strftime('%H', timestamp) AS INTEGER) as hour, COUNT(*) as cnt
        FROM sos_alerts
        GROUP BY hour
        ORDER BY cnt DESC
        LIMIT 1
    """).fetchone()

    # Unique users
    unique_users = conn.execute(
        'SELECT COUNT(DISTINCT phone) FROM sos_alerts'
    ).fetchone()[0]

    # Today count
    today = conn.execute(
        'SELECT COUNT(*) FROM sos_alerts WHERE DATE(timestamp) = DATE("now")'
    ).fetchone()[0]

    conn.close()

    # Build last 7 days with zeros filled in
    from datetime import date, timedelta
    daily_map = {row['day']: row['count'] for row in daily_rows}
    daily_counts = []
    for i in range(6, -1, -1):
        day = (date.today() - timedelta(days=i)).isoformat()
        daily_counts.append({'day': day, 'count': daily_map.get(day, 0)})

    peak_hour = peak_hour_row['hour'] if peak_hour_row else None
    if peak_hour is not None:
        # Format as "3 PM" / "11 AM" style – cross-platform (no %-I which is Linux-only)
        suffix = 'AM' if peak_hour < 12 else 'PM'
        h12 = peak_hour % 12 or 12  # convert 0→12, 13→1, etc.
        peak_hour_label = f"{h12} {suffix}"
    else:
        peak_hour_label = 'N/A'

    return jsonify({
        'total': total,
        'active': active,
        'resolved': resolved,
        'today': today,
        'unique_users': unique_users,
        'avg_resolution_minutes': round(avg_res, 1) if avg_res else None,
        'peak_hour': peak_hour_label,
        'daily_counts': daily_counts,
        'top_users': [dict(r) for r in top_users_rows],
        'resolution_rate': round((resolved / total * 100), 1) if total > 0 else 0
    })


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get summary statistics for the admin dashboard."""
    conn = get_db_connection()
    total    = conn.execute('SELECT COUNT(*) FROM sos_alerts').fetchone()[0]
    active   = conn.execute('SELECT COUNT(*) FROM sos_alerts WHERE status = "active"').fetchone()[0]
    resolved = conn.execute('SELECT COUNT(*) FROM sos_alerts WHERE status = "resolved"').fetchone()[0]
    today    = conn.execute(
        'SELECT COUNT(*) FROM sos_alerts WHERE DATE(timestamp) = DATE("now")'
    ).fetchone()[0]
    conn.close()

    return jsonify({
        'total': total,
        'active': active,
        'resolved': resolved,
        'today': today
    })


# ─── WebSocket Events ─────────────────────────────────────────────────────────
@socketio.on('connect')
def handle_connect():
    """Called when a client (user or admin) connects via WebSocket."""
    print(f"[WS] Client connected: {request.sid}")
    emit('connected', {'message': 'Connected to SilentSignal server', 'sid': request.sid})


@socketio.on('disconnect')
def handle_disconnect():
    """Called when a client disconnects."""
    print(f"[WS] Client disconnected: {request.sid}")


@socketio.on('ping_server')
def handle_ping(data):
    """Simple ping/pong to test WebSocket connection health."""
    emit('pong_server', {'message': 'Server is alive!', 'time': datetime.now().isoformat()})


@socketio.on('location_update')
def handle_location_update(data):
    """
    LIVE LOCATION TRACKING
    Called by the user's phone every few seconds after an SOS is sent.
    Receives:  { alert_id, latitude, longitude, accuracy, timestamp }

    This handler:
    1. Validates the data
    2. Updates the latest coordinates in the database (so DB always has the most recent position)
    3. Broadcasts 'location_update' to ALL admin dashboards so their maps move in real-time
    """
    alert_id  = data.get('alert_id')
    latitude  = data.get('latitude')
    longitude = data.get('longitude')
    accuracy  = data.get('accuracy', 0)
    timestamp = data.get('timestamp', datetime.now().isoformat())

    if not alert_id or latitude is None or longitude is None:
        return  # Ignore malformed updates silently

    try:
        lat = float(latitude)
        lng = float(longitude)
    except (ValueError, TypeError):
        return

    # Update the database with the most recent location
    conn = get_db_connection()
    conn.execute(
        'UPDATE sos_alerts SET latitude = ?, longitude = ? WHERE id = ? AND status = "active"',
        (lat, lng, alert_id)
    )
    conn.commit()
    conn.close()

    # Build the payload to broadcast to admin dashboards
    update_payload = {
        'alert_id':  alert_id,
        'latitude':  lat,
        'longitude': lng,
        'accuracy':  accuracy,
        'timestamp': timestamp,
        'maps_url':  f'https://www.google.com/maps?q={lat},{lng}'
    }

    # Broadcast to ALL connected admin dashboards (skip_sid=sender to avoid echo)
    socketio.emit('location_update', update_payload, skip_sid=request.sid)
    print(f"[LOC] Alert #{alert_id} updated: {lat:.5f}, {lng:.5f} (acc: {accuracy}m)")


# ─── Entry Point ──────────────────────────────────────────────────────────────
if __name__ == '__main__':
    init_database()  # Create tables if they don't exist
    print("SilentSignal Server Starting...")
    print("User App:          http://127.0.0.1:5000/")
    print("Admin Dashboard:   http://127.0.0.1:5000/admin")
    print("-" * 50)
    # debug=True enables auto-reload during development
    # use_reloader=False avoids double-initialization of SocketIO
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, use_reloader=False, allow_unsafe_werkzeug=True)
