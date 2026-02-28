import sqlite3
from flask import Flask, request, jsonify, render_template

app = Flask(__name__)
BUS_CAPACITY = 60

# ---------------------
# DATABASE
# ---------------------

def init_db():
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        stop TEXT,
        department TEXT,
        year TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()

# ---------------------
# PAGE ROUTES
# ---------------------

@app.route("/")
def login_page():
    return render_template("auth.html")

@app.route("/map")
def map_page():
    return render_template("user.html")

# ---------------------
# AUTH API
# ---------------------

@app.route("/register", methods=["POST"])
def register():
    data = request.get_json()

    username = data["username"]
    password = data["password"]
    stop = data["stop"]
    department = data["department"]
    year = data["year"]

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO users (username, password, stop, department, year) VALUES (?, ?, ?, ?, ?)",
            (username, password, stop, department, year)
        )
        conn.commit()
        return {"message": "Registered"}

    except sqlite3.IntegrityError:
        return {"error": "User already exists"}

    finally:
        conn.close()


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()

    username = data["username"]
    password = data["password"]

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT stop FROM users WHERE username=? AND password=?",
        (username, password)
    )

    user = cursor.fetchone()
    conn.close()

    if user:
        return {"message": "Success", "stop": user[0]}
    else:
        return {"error": "Invalid credentials"}


@app.route("/update-stop", methods=["POST"])
def update_stop():
    data = request.get_json()

    username = data["username"]
    stop = data["stop"]

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE users SET stop=? WHERE username=?",
        (stop, username)
    )

    conn.commit()
    conn.close()

    return {"message": "Stop Updated"}


# ---------------------
# GPS
# ---------------------

bus_location = {
    "latitude": None,
    "longitude": None,
    "speed": 0
}

@app.route("/admin-login", methods=["POST"])
def admin_login():
    data = request.get_json()

    username = data["username"]
    password = data["password"]

    if username == "admin" and password == "admin123":
        return {"message": "Admin Success"}
    else:
        return {"error": "Invalid Admin"}


@app.route("/gps", methods=["POST"])
def gps():
    data = request.get_json()

    if data and "location" in data:
        coords = data["location"]["coords"]

        bus_location["latitude"] = coords["latitude"]
        bus_location["longitude"] = coords["longitude"]
        bus_location["speed"] = coords.get("speed", 0)

    return "OK", 200


@app.route("/location")
def location():
    return jsonify(bus_location)


# ---------------------
# ADMIN PAGES
# ---------------------

@app.route("/admin-login-page")
def admin_login_page():
    return render_template("admin_login.html")


@app.route("/admin")
def admin_page():
    return render_template("admin.html")


@app.route("/check-users")
def check_users():
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]

    conn.close()

    return jsonify({
        "users": users,
        "total_registered": count,
        "capacity": BUS_CAPACITY,
        "remaining": BUS_CAPACITY - count,
    })


@app.route("/delete-user", methods=["POST"])
def delete_user():
    data = request.get_json()
    username = data["username"]

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute("DELETE FROM users WHERE username=?", (username,))
    conn.commit()
    conn.close()

    return {"message": "User Deleted"}


if __name__ == "__main__":
    app.run(debug=True, threaded=True)