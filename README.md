# SilentSignal 🚨

A **real-time, silent emergency SOS system** — shake your phone 3 times and your location is instantly sent to emergency responders.

---

## 🛠️ Tech Stack

| Layer        | Technology           |
|--------------|----------------------|
| Frontend     | HTML5, CSS3, Vanilla JS |
| Backend      | Flask (Python)       |
| Database     | SQLite               |
| Real-time    | WebSockets (Flask-SocketIO) |
| Location     | Browser Geolocation API |

---

## 🚀 Quick Start

### 1. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 2. Start the server
```bash
python app.py
```

Or on Windows, double-click `start.bat`

### 3. Open the apps
| App                  | URL                          |
|----------------------|------------------------------|
| User App (mobile)    | http://127.0.0.1:5000/       |
| Admin Dashboard      | http://127.0.0.1:5000/admin  |

---

## 📱 How It Works

```
User Phone                  Flask Server              Admin Dashboard
    │                            │                          │
    │  Shake phone 3× in 5s      │                          │
    │  ──────────────────────►   │                          │
    │                            │                          │
    │  3-second cancel window    │                          │
    │  (click Cancel to abort)   │                          │
    │                            │                          │
    │  POST /api/sos             │                          │
    │  {name, phone, lat, lng}   │                          │
    │  ─────────────────────────►│                          │
    │                            │  Save to SQLite DB       │
    │                            │  ──────────────────────► │
    │                            │                          │
    │                            │  WebSocket broadcast     │
    │                            │  ──────────────────────►│
    │                            │                          │
    │                            │                 New alert appears
    │                            │                 instantly on dashboard
    │  ◄─────────────────────────│
    │  {success, alert_id}       │
```

---

## 📂 Project Structure

```
project/
├── app.py            ← Flask backend (routes + WebSocket + DB)
├── requirements.txt  ← Python dependencies
├── schema.py         ← Database schema viewer
├── test_sos.py       ← Manual SOS tester (no phone needed)
├── start.bat         ← Windows one-click starter
├── silentsignal.db   ← Auto-created SQLite database
└── templates/
    ├── index.html    ← User mobile app (shake detection + SOS)
    └── admin.html    ← Admin dashboard (real-time alerts)
```

---

## 🗄️ Database Schema

### `users` table
| Column     | Type    | Description              |
|------------|---------|--------------------------|
| id         | INTEGER | Auto-incremented ID      |
| name       | TEXT    | User's full name         |
| phone      | TEXT    | User's phone number      |
| email      | TEXT    | Email (optional)         |
| created_at | TEXT    | Registration timestamp   |

### `sos_alerts` table
| Column      | Type    | Description                    |
|-------------|---------|--------------------------------|
| id          | INTEGER | Auto-incremented alert ID      |
| user_name   | TEXT    | Name of the person in distress |
| phone       | TEXT    | Their phone number             |
| latitude    | REAL    | GPS latitude                   |
| longitude   | REAL    | GPS longitude                  |
| accuracy    | REAL    | Location accuracy (meters)     |
| timestamp   | TEXT    | When the SOS was triggered     |
| status      | TEXT    | 'active' or 'resolved'         |
| resolved_at | TEXT    | When admin resolved it         |
| notes       | TEXT    | Admin notes                    |

---

## 🔌 REST API Reference

| Method | Endpoint                        | Description                    |
|--------|---------------------------------|--------------------------------|
| POST   | `/api/register`                 | Register a new user            |
| POST   | `/api/sos`                      | Send an SOS alert              |
| GET    | `/api/alerts`                   | Get all alerts                 |
| POST   | `/api/alerts/<id>/resolve`      | Mark an alert as resolved      |
| GET    | `/api/stats`                    | Get dashboard statistics       |

---

## 📡 WebSocket Events

| Event            | Direction          | Description                      |
|------------------|--------------------|----------------------------------|
| `connected`      | Server → Client    | Sent on successful connection    |
| `new_sos_alert`  | Server → Dashboard | Broadcast when SOS is received   |
| `alert_resolved` | Server → Dashboard | Broadcast when alert is resolved |

---

## 🧪 Testing Without a Phone

Use the test script to simulate SOS alerts:
```bash
python test_sos.py
```
Choose option 2 or 3 to spam the dashboard with test alerts!

---

## 📱 Shake Detection Logic

The shake detection uses the **DeviceMotion API**:
1. Reads accelerometer data ~60 times per second
2. Calculates total acceleration delta from last frame
3. If delta > 15 m/s², counts it as one shake
4. Requires **3 shakes within 5 seconds** to trigger SOS
5. Shows a **3-second countdown** where user can cancel

---

## 🔒 Security Notes

- Change `SECRET_KEY` in `app.py` before deploying
- In production, add user authentication
- Use HTTPS to protect GPS data in transit
- Consider rate-limiting the `/api/sos` endpoint
