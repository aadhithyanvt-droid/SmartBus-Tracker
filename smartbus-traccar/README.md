# 🚌 SmartBus – Real-Time Bus Tracking System
### Flask + Traccar + Leaflet.js + OpenStreetMap

Cyberpunk-styled full-stack bus tracking system with live GPS via Traccar server.

---

## ⚡ Quick Start

```bash
pip install flask requests
python app.py
# Open: http://127.0.0.1:5000
```

---

## 🔑 Default Credentials

| Role    | Username | Password  |
|---------|----------|-----------|
| Admin   | admin    | admin123  |
| Student | Register at /auth |

---

## 📡 Traccar Setup (GPS Source)

Traccar is a **free, open-source GPS tracking server**.

### Option A – Run Traccar Locally
1. Download from https://www.traccar.org/download/
2. Run: `java -jar tracker-server.jar`
3. Open: http://localhost:8082
4. Create an account and add a device
5. In SmartBus Admin Dashboard → "Traccar Server Config" → enter:
   - Host: `http://localhost:8082`
   - Username: your Traccar login
   - Password: your Traccar password

### Option B – Cloud Traccar (traccar.org)
1. Register free at https://www.traccar.org/server/
2. Add your GPS device
3. Use your cloud URL in the config

### Option C – Test Without Traccar
Use the **Manual GPS Override** on the Admin Dashboard to simulate bus movement.
No GPS device or Traccar needed for testing!

---

## 🗺️ Map (FREE – No API Key Needed)

- Uses **Leaflet.js** + **OpenStreetMap**
- Dark-styled map (CSS filter applied to tiles)
- Animated bus marker with pulsing ring
- Route line between bus and student stop
- Smooth marker interpolation

---

## 📂 Project Structure

```
smartbus-traccar/
├── app.py                  # Flask backend + Traccar poller
├── requirements.txt
├── smartbus.db             # SQLite (auto-created)
└── templates/
    ├── index.html          # Landing page
    ├── auth.html           # Student login + register
    ├── user.html           # Live tracking map
    ├── admin_login.html    # Admin login
    └── admin.html          # Admin dashboard
```

---

## 🔌 API Reference

| Method | Endpoint          | Auth     | Description                      |
|--------|-------------------|----------|----------------------------------|
| POST   | /register         | —        | Student registration             |
| POST   | /login            | —        | Student login → sets session     |
| POST   | /admin-login      | —        | Admin login (admin/admin123)     |
| POST   | /logout           | —        | Clear session                    |
| GET    | /bus-location     | —        | Latest bus GPS data              |
| POST   | /set-location     | Admin    | Manual GPS override (for testing)|
| POST   | /traccar-config   | Admin    | Update Traccar connection config |
| GET    | /traccar-status   | Admin    | Check Traccar connection         |
| GET    | /students         | Admin    | List all registered students     |
| POST   | /delete-user      | Admin    | Delete a student by ID           |

---

## ⚠️ Known Limitations

1. **Traccar connection**: If Traccar is offline, the bus shows as "offline" on the student map.
   Use Manual GPS Override to test without Traccar.

2. **SQLite**: Fine for local/small deployments. Migrate to PostgreSQL for production.

3. **Student stop coordinates**: Currently hardcoded in `user.html` at:
   ```js
   const STOP_LAT = 13.0900;
   const STOP_LNG = 80.2750;
   ```
   Change these to your real stop coordinates.

4. **Map dark mode**: Achieved via CSS `filter:brightness(.6)` on OSM tiles —
   this is a visual approximation, not a true dark tile set.

---

## 🔧 Editing Traccar Config in app.py

At the top of `app.py`:

```python
TRACCAR_CONFIG = {
    'host': 'http://localhost:8082',  # Your Traccar URL
    'username': 'admin',              # Traccar login
    'password': 'admin',              # Traccar password
    'device_id': None,                # None = first device, or set e.g. 1
}
```

These can also be changed at runtime via the Admin Dashboard.

---

Built with Flask 🐍 | Traccar 📡 | Leaflet.js 🗺️ | OpenStreetMap | Orbitron fonts
