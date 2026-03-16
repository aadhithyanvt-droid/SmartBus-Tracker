"""
SmartBus Tracking System – Flask Backend
Traccar GPS Integration + SQLite + Session Auth
"""

from flask import Flask, request, jsonify, session, render_template, redirect, url_for
import sqlite3
import hashlib
import threading
import time
import requests
import os

app = Flask(__name__)
app.secret_key = 'smartbus_cyberpunk_secret_2024'

DB_PATH = 'smartbus.db'

# ─── Traccar Config ───────────────────────────────────────────────────────────
# Edit these values to match your Traccar server
TRACCAR_CONFIG = {
    'host': 'http://localhost:8082',   # Your Traccar server URL
    'username': 'admin',               # Traccar username
    'password': 'admin',               # Traccar password
    'device_id': None,                 # Set to your device ID (None = use first device)
}

# ─── In-Memory Bus State ──────────────────────────────────────────────────────
bus_state = {
    'latitude': 13.0827,
    'longitude': 80.2707,
    'speed': 0.0,
    'active': False,
    'last_update': None,
    'traccar_connected': False,
    'error': None,
}

# ─── Database ─────────────────────────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            username    TEXT UNIQUE NOT NULL,
            password    TEXT NOT NULL,
            stop        TEXT,
            department  TEXT,
            year        TEXT
        )
    ''')
    conn.commit()
    conn.close()
    print("[DB] SQLite database initialized.")

def hash_pw(password):
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

# ─── Traccar Background Poller ────────────────────────────────────────────────
def fetch_from_traccar():
    """
    Polls Traccar /api/positions every 3 seconds.
    Falls back gracefully if Traccar is unavailable.
    """
    global bus_state
    while True:
        try:
            url = f"{TRACCAR_CONFIG['host']}/api/positions"
            params = {}
            if TRACCAR_CONFIG['device_id']:
                params['deviceId'] = TRACCAR_CONFIG['device_id']

            resp = requests.get(
                url,
                params=params,
                auth=(TRACCAR_CONFIG['username'], TRACCAR_CONFIG['password']),
                timeout=5
            )

            if resp.status_code == 200:
                positions = resp.json()
                if positions:
                    # Use first position (or match device_id)
                    pos = positions[0]
                    bus_state['latitude']          = pos.get('latitude', bus_state['latitude'])
                    bus_state['longitude']         = pos.get('longitude', bus_state['longitude'])
                    bus_state['speed']             = pos.get('speed', 0) or 0
                    bus_state['active']            = True
                    bus_state['last_update']       = time.strftime('%H:%M:%S')
                    bus_state['traccar_connected'] = True
                    bus_state['error']             = None
                else:
                    bus_state['traccar_connected'] = True
                    bus_state['error']             = 'No device positions found in Traccar'
            else:
                bus_state['traccar_connected'] = False
                bus_state['error']             = f'Traccar HTTP {resp.status_code}'

        except requests.exceptions.ConnectionError:
            bus_state['traccar_connected'] = False
            bus_state['error']             = 'Cannot connect to Traccar server'
        except requests.exceptions.Timeout:
            bus_state['traccar_connected'] = False
            bus_state['error']             = 'Traccar request timed out'
        except Exception as e:
            bus_state['traccar_connected'] = False
            bus_state['error']             = str(e)

        time.sleep(3)

def start_traccar_poller():
    t = threading.Thread(target=fetch_from_traccar, daemon=True)
    t.start()
    print("[Traccar] Background GPS poller started.")

# ─── Page Routes ──────────────────────────────────────────────────────────────
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/auth')
def auth_page():
    return render_template('auth.html')

@app.route('/admin-login-page')
def admin_login_page():
    return render_template('admin_login.html')

@app.route('/map')
def map_page():
    if 'user' not in session:
        return redirect(url_for('auth_page'))
    return render_template('user.html', username=session['user'])

@app.route('/admin')
def admin_page():
    if not session.get('is_admin'):
        return redirect(url_for('admin_login_page'))
    return render_template('admin.html')

# ─── Auth APIs ────────────────────────────────────────────────────────────────
@app.route('/register', methods=['POST'])
def register():
    d = request.get_json() or {}
    username   = d.get('username', '').strip()
    password   = d.get('password', '').strip()
    stop       = d.get('stop', '').strip()
    department = d.get('department', '').strip()
    year       = d.get('year', '').strip()

    if not username or not password:
        return jsonify({'success': False, 'message': 'Username and password are required'}), 400

    conn = get_db()
    try:
        conn.execute(
            'INSERT INTO users (username, password, stop, department, year) VALUES (?,?,?,?,?)',
            (username, hash_pw(password), stop, department, year)
        )
        conn.commit()
        return jsonify({'success': True, 'message': 'Registration successful'})
    except sqlite3.IntegrityError:
        return jsonify({'success': False, 'message': 'Username already exists'}), 409
    finally:
        conn.close()

@app.route('/login', methods=['POST'])
def login():
    d        = request.get_json() or {}
    username = d.get('username', '').strip()
    password = d.get('password', '').strip()

    conn = get_db()
    user = conn.execute(
        'SELECT * FROM users WHERE username=? AND password=?',
        (username, hash_pw(password))
    ).fetchone()
    conn.close()

    if user:
        session['user']     = username
        session['is_admin'] = False
        return jsonify({'success': True})
    return jsonify({'success': False, 'message': 'Invalid credentials'}), 401

@app.route('/admin-login', methods=['POST'])
def admin_login():
    d        = request.get_json() or {}
    username = d.get('username', '').strip()
    password = d.get('password', '').strip()

    if username == 'admin' and password == 'admin123':
        session['user']     = 'admin'
        session['is_admin'] = True
        return jsonify({'success': True})
    return jsonify({'success': False, 'message': 'Invalid admin credentials'}), 401

@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True})

# ─── GPS API ──────────────────────────────────────────────────────────────────
@app.route('/bus-location', methods=['GET'])
def bus_location():
    return jsonify({
        'latitude':          bus_state['latitude'],
        'longitude':         bus_state['longitude'],
        'speed':             round(bus_state['speed'], 1),
        'active':            bus_state['active'],
        'last_update':       bus_state['last_update'],
        'traccar_connected': bus_state['traccar_connected'],
        'error':             bus_state['error'],
    })

# ─── Admin-only: manual GPS override (useful for testing) ─────────────────────
@app.route('/set-location', methods=['POST'])
def set_location():
    if not session.get('is_admin'):
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    d = request.get_json() or {}
    try:
        bus_state['latitude']    = float(d['latitude'])
        bus_state['longitude']   = float(d['longitude'])
        bus_state['speed']       = float(d.get('speed', 0))
        bus_state['active']      = True
        bus_state['last_update'] = time.strftime('%H:%M:%S')
        bus_state['error']       = None
        return jsonify({'success': True})
    except (KeyError, ValueError) as e:
        return jsonify({'success': False, 'message': str(e)}), 400

# ─── Admin-only: update Traccar config at runtime ────────────────────────────
@app.route('/traccar-config', methods=['POST'])
def update_traccar_config():
    if not session.get('is_admin'):
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    d = request.get_json() or {}
    if 'host'      in d: TRACCAR_CONFIG['host']      = d['host'].rstrip('/')
    if 'username'  in d: TRACCAR_CONFIG['username']  = d['username']
    if 'password'  in d: TRACCAR_CONFIG['password']  = d['password']
    if 'device_id' in d: TRACCAR_CONFIG['device_id'] = d['device_id'] or None
    return jsonify({'success': True, 'config': {k: v for k, v in TRACCAR_CONFIG.items() if k != 'password'}})

@app.route('/traccar-status', methods=['GET'])
def traccar_status():
    if not session.get('is_admin'):
        return jsonify({'success': False}), 401
    return jsonify({
        'connected': bus_state['traccar_connected'],
        'error':     bus_state['error'],
        'host':      TRACCAR_CONFIG['host'],
        'device_id': TRACCAR_CONFIG['device_id'],
    })

# ─── Student Management ───────────────────────────────────────────────────────
@app.route('/students', methods=['GET'])
def get_students():
    if not session.get('is_admin'):
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    conn = get_db()
    rows = conn.execute(
        'SELECT id, username, stop, department, year FROM users'
    ).fetchall()
    conn.close()
    return jsonify({'success': True, 'students': [dict(r) for r in rows]})

@app.route('/delete-user', methods=['POST'])
def delete_user():
    if not session.get('is_admin'):
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    d      = request.get_json() or {}
    uid    = d.get('id')
    if not uid:
        return jsonify({'success': False, 'message': 'id required'}), 400
    conn = get_db()
    conn.execute('DELETE FROM users WHERE id=?', (uid,))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

# ─── Entry Point ──────────────────────────────────────────────────────────────
if __name__ == '__main__':
    init_db()
    start_traccar_poller()
    print("\n" + "="*55)
    print("  🚌  SmartBus Tracking System")
    print("="*55)
    print("  🌐  http://127.0.0.1:5000")
    print("  🔑  Admin: admin / admin123")
    print("  📡  Traccar host:", TRACCAR_CONFIG['host'])
    print("="*55 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
