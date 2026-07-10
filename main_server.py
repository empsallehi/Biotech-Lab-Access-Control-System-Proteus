import sqlite3
import time
import serial
import threading
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)
DB_NAME = "biotech_lab_access.db"

# Tracks wrong-PIN attempts per card
wrong_pin_counter = {}

try:
    arduino = serial.Serial(port='COM2', baudrate=9600, timeout=1)
    print("Python connected to COM2")
except Exception:
    arduino = None


def check_access(card_uid, pin):
    global wrong_pin_counter
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    current_time = time.strftime('%Y-%m-%d %H:%M:%S')
    gate = "Biotech Lab Main Gate"

    # Emergency button pressed
    if card_uid == "EMERGENCY":
        cursor.execute("INSERT INTO access_logs (card_uid, employee_name, timestamp, gate_name, status) VALUES (?,?,?,?,?)",
                       ("999", "EMERGENCY BUTTON", current_time, gate, "EMERGENCY_EXIT"))
        conn.commit(), conn.close()
        return 'E'

    # Look up the employee by card
    cursor.execute("SELECT full_name, pin_code, is_active FROM employees WHERE card_uid = ?", (card_uid,))
    result = cursor.fetchone()

    if not result:
        cursor.execute("INSERT INTO access_logs (card_uid, employee_name, timestamp, gate_name, status) VALUES (?,?,?,?,?)",
                       (card_uid, "Unknown", current_time, gate, "UNKNOWN_CARD"))
        conn.commit(), conn.close()
        return 'U'

    name, db_pin, is_active = result

    if is_active == 0:
        cursor.execute("INSERT INTO access_logs (card_uid, employee_name, timestamp, gate_name, status) VALUES (?,?,?,?,?)",
                       (card_uid, name, current_time, gate, "BLOCKED_CARD"))
        conn.commit(), conn.close()
        return 'B'

    if is_active == 2:
        cursor.execute("INSERT INTO access_logs (card_uid, employee_name, timestamp, gate_name, status) VALUES (?,?,?,?,?)",
                       (card_uid, name, current_time, gate, "EXPIRED_CARD"))
        conn.commit(), conn.close()
        return 'E'

    # PIN check
    if pin != db_pin:
        wrong_pin_counter[card_uid] = wrong_pin_counter.get(card_uid, 0) + 1
        if wrong_pin_counter[card_uid] >= 3:
            cursor.execute("UPDATE employees SET is_active = 0 WHERE card_uid = ?", (card_uid,))
            cursor.execute("INSERT INTO access_logs (card_uid, employee_name, timestamp, gate_name, status) VALUES (?,?,?,?,?)",
                           (card_uid, name, current_time, gate, "CARD_LOCKED"))
            conn.commit(), conn.close()
            return 'L'
        conn.close()
        return 'W'

    # PIN correct
    wrong_pin_counter.pop(card_uid, None)
    cursor.execute("INSERT INTO access_logs (card_uid, employee_name, timestamp, gate_name, status) VALUES (?,?,?,?,?)",
                   (card_uid, name, current_time, gate, "ALLOWED"))
    conn.commit(), conn.close()
    return 'Y'


def serial_listener():
    if not arduino:
        return
    while True:
        if arduino.in_waiting > 0:
            try:
                raw_data = arduino.readline().decode('utf-8').strip()
                if "CARD:" in raw_data and ",PIN:" in raw_data:
                    parts = raw_data.split(",")
                    card_uid = parts[0].split(":")[1]
                    pin_code = parts[1].split(":")[1]
                    decision = check_access(card_uid, pin_code)
                    arduino.write((decision + "\n").encode('utf-8'))
                    arduino.flush()
            except Exception:
                pass
        time.sleep(0.1)


@app.route('/')
def index():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # All summary stats in a single query
    cursor.execute("""
        SELECT
            COUNT(*) as total,
            SUM(CASE WHEN status='ALLOWED' THEN 1 ELSE 0 END) as allowed,
            SUM(CASE WHEN status='INVALID_AUTH' THEN 1 ELSE 0 END) as wrong_pin,
            SUM(CASE WHEN status IN ('INVALID_AUTH','BLOCKED_CARD','EXPIRED_CARD','UNKNOWN_CARD','CARD_LOCKED','EMERGENCY_EXIT') THEN 1 ELSE 0 END) as denied
        FROM access_logs
    """)
    stats = cursor.fetchone()
    total   = stats['total'] or 0
    allowed = stats['allowed'] or 0
    denied  = stats['denied'] or 0
    failure_rate  = round((stats['wrong_pin'] / total) * 100, 1) if total > 0 else 0
    success_rate  = round((allowed / total) * 100, 1) if total > 0 else 0

    # Only the last 200 logs, not the full table
    cursor.execute("""
        SELECT id, card_uid, employee_name, timestamp, gate_name, status
        FROM access_logs ORDER BY id DESC LIMIT 200
    """)
    logs = cursor.fetchall()

    cursor.execute("""
        SELECT e.card_uid, e.full_name, e.role,
               COALESCE(
                   (SELECT l.status FROM access_logs l
                    WHERE l.card_uid = e.card_uid
                    AND l.status IN ('CARD_LOCKED','BLOCKED_CARD')
                    ORDER BY l.id DESC LIMIT 1),
                   'BLOCKED_CARD'
               ) as reason
        FROM employees e WHERE e.is_active = 0
    """)
    blocked_employees = cursor.fetchall()

    cursor.execute("SELECT employee_name, COUNT(*) FROM access_logs WHERE status='BLOCKED_CARD' GROUP BY employee_name ORDER BY COUNT(*) DESC LIMIT 1")
    blocked_analysis = cursor.fetchone()

    cursor.execute("SELECT strftime('%H', timestamp) as hour, COUNT(*) as cnt FROM access_logs GROUP BY hour ORDER BY cnt DESC LIMIT 1")
    peak_row = cursor.fetchone()
    peak_hour = peak_row['hour'] if peak_row else "10"

    # Full employee list for the "Manage Employees" section
    # (previously missing from the render_template call, so that table was always empty)
    cursor.execute("""
        SELECT id, national_id, personnel_code, full_name, role, card_uid, pin_code, is_active
        FROM employees ORDER BY full_name COLLATE NOCASE
    """)
    all_employees = cursor.fetchall()

    conn.close()
    return render_template('dashboard.html',
        logs=logs,
        blocked_employees=blocked_employees,
        all_employees=all_employees,
        total_count=total,
        allowed_count=allowed,
        denied_count=denied,
        blocked_analysis=blocked_analysis,
        failure_rate=failure_rate,
        peak_hour=peak_hour,
        success_rate=success_rate
    )


@app.route('/emergency_open', methods=['POST'])
def emergency_open():
    if arduino:
        arduino.write(b'E')
        arduino.flush()
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO access_logs (card_uid, employee_name, timestamp, gate_name, status) VALUES (?,?,?,?,?)",
        ("999", "ADMIN - Dashboard", time.strftime('%Y-%m-%d %H:%M:%S'), "Biotech Lab Main Gate", "EMERGENCY_EXIT")
    )
    conn.commit()
    conn.close()
    invalidate_stats_cache()
    return jsonify({"success": True})


@app.route('/unblock/<card_uid>', methods=['POST'])
def unblock_user(card_uid):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE employees SET is_active = 1 WHERE card_uid = ?", (card_uid,))
    found = cursor.rowcount > 0
    conn.commit()
    conn.close()
    wrong_pin_counter.pop(card_uid, None)
    invalidate_stats_cache()
    if not found:
        return jsonify({"success": False, "error": "No employee found with that card UID."}), 404
    return jsonify({"success": True})


@app.route('/block/<card_uid>', methods=['POST'])
def block_user(card_uid):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE employees SET is_active = 0 WHERE card_uid = ?", (card_uid,))
    found = cursor.rowcount > 0
    conn.commit()
    conn.close()
    invalidate_stats_cache()
    if not found:
        return jsonify({"success": False, "error": "No employee found with that card UID."}), 404
    return jsonify({"success": True})


@app.route('/add_employee', methods=['POST'])
def add_employee():
    national_id    = request.form.get('national_id', '').strip()
    personnel_code = request.form.get('personnel_code', '').strip()
    full_name      = request.form.get('full_name', '').strip()
    role           = request.form.get('role', '').strip()
    card_uid       = request.form.get('card_uid', '').strip()
    pin_code       = request.form.get('pin_code', '').strip()

    if not all([national_id, full_name, card_uid, pin_code]):
        return jsonify({"success": False, "error": "Please fill all required fields."}), 400
    if not national_id.isdigit() or len(national_id) != 10:
        return jsonify({"success": False, "error": "National ID must be exactly 10 digits."}), 400
    if not pin_code.isdigit() or len(pin_code) != 4:
        return jsonify({"success": False, "error": "PIN must be exactly 4 digits."}), 400
    if not card_uid.isdigit():
        return jsonify({"success": False, "error": "Card UID must be a number."}), 400

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO employees (national_id, personnel_code, full_name, role, card_uid, pin_code, is_active) VALUES (?,?,?,?,?,?,?)",
            (national_id, personnel_code, full_name, role, card_uid, pin_code, 1)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        # Duplicate card / national ID / personnel code — previously this error
        # was silently ignored, so the UI showed success even when nothing was saved
        conn.close()
        return jsonify({"success": False, "error": "Duplicate National ID, Card UID, or Personnel Code."}), 409
    finally:
        conn.close()

    invalidate_stats_cache()
    return jsonify({"success": True})


# Edit an existing employee (Manage Employees panel).
# pin_code is optional here: leaving it blank keeps the current PIN unchanged.
# This is intentional — we don't want to send the existing plaintext PIN
# back to the browser just to pre-fill the edit form.
@app.route('/edit_employee/<int:emp_id>', methods=['POST'])
def edit_employee(emp_id):
    national_id    = request.form.get('national_id', '').strip()
    personnel_code = request.form.get('personnel_code', '').strip()
    full_name      = request.form.get('full_name', '').strip()
    role           = request.form.get('role', '').strip()
    card_uid       = request.form.get('card_uid', '').strip()
    pin_code       = request.form.get('pin_code', '').strip()

    if not all([national_id, full_name, card_uid]):
        return jsonify({"success": False, "error": "Please fill all required fields."}), 400
    if not national_id.isdigit() or len(national_id) != 10:
        return jsonify({"success": False, "error": "National ID must be exactly 10 digits."}), 400
    if pin_code and (not pin_code.isdigit() or len(pin_code) != 4):
        return jsonify({"success": False, "error": "PIN must be exactly 4 digits."}), 400
    if not card_uid.isdigit():
        return jsonify({"success": False, "error": "Card UID must be a number."}), 400

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id, card_uid, pin_code FROM employees WHERE id = ?", (emp_id,))
    existing = cursor.fetchone()
    if not existing:
        conn.close()
        return jsonify({"success": False, "error": "Employee not found."}), 404

    old_card_uid = existing[1]
    final_pin = pin_code if pin_code else existing[2]
    try:
        cursor.execute(
            """UPDATE employees
               SET national_id=?, personnel_code=?, full_name=?, role=?, card_uid=?, pin_code=?
               WHERE id=?""",
            (national_id, personnel_code, full_name, role, card_uid, final_pin, emp_id)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"success": False, "error": "Duplicate National ID, Card UID, or Personnel Code."}), 409
    finally:
        conn.close()

    # If the card UID changed, clear the wrong-PIN counter tied to the old one
    if old_card_uid != card_uid:
        wrong_pin_counter.pop(old_card_uid, None)

    invalidate_stats_cache()
    return jsonify({"success": True})


# Cache for /api/stats, keyed per time range.
# TTL is kept short (not the previous 60s) so the dashboard stays close to
# real-time; every admin action (block/unblock/add/edit) also invalidates
# it explicitly so changes show up immediately.
_stats_cache = {}
CACHE_TTL = 4  # seconds

def invalidate_stats_cache():
    _stats_cache.clear()

# Supported chart ranges, each mapped to (timeline window, timeline
# granularity, heatmap window). The weekday x hour heatmap isn't meaningful
# for a 24h window, so it always covers at least 7 days.
RANGE_CONFIG = {
    "24h": {"timeline_hours": 24,  "timeline_gran": "hour", "heatmap_days": 7},
    "7d":  {"timeline_hours": 168, "timeline_gran": "day",  "heatmap_days": 7},
    "30d": {"timeline_hours": 720, "timeline_gran": "day",  "heatmap_days": 30},
    "90d": {"timeline_hours": 2160,"timeline_gran": "day",  "heatmap_days": 90},
    "all": {"timeline_hours": None,"timeline_gran": "day",  "heatmap_days": None},
}

@app.route('/api/stats')
def api_stats():
    rng = request.args.get('range', '7d')
    if rng not in RANGE_CONFIG:
        rng = '7d'
    cfg = RANGE_CONFIG[rng]

    now = time.time()
    cached = _stats_cache.get(rng)
    if cached and (now - cached["ts"]) < CACHE_TTL:
        return jsonify(cached["data"])

    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Overall stats (all-time, independent of the chart range)
    cursor.execute("""
        SELECT
            COUNT(*) as total,
            SUM(CASE WHEN status='ALLOWED' THEN 1 ELSE 0 END) as allowed,
            SUM(CASE WHEN status='INVALID_AUTH' THEN 1 ELSE 0 END) as wrong_pin,
            SUM(CASE WHEN status IN ('INVALID_AUTH','BLOCKED_CARD','EXPIRED_CARD',
                'UNKNOWN_CARD','CARD_LOCKED','EMERGENCY_EXIT') THEN 1 ELSE 0 END) as denied
        FROM access_logs
    """)
    stats = cursor.fetchone()
    total   = stats['total'] or 0
    allowed = stats['allowed'] or 0
    denied  = stats['denied'] or 0
    failure_rate = round((stats['wrong_pin'] / total) * 100, 1) if total > 0 else 0
    success_rate = round((allowed / total) * 100, 1) if total > 0 else 0

    # Peak hour — previously missing from this JSON, even though the
    # frontend's "Traffic Peak" card reads data.peak_hour for live updates
    cursor.execute("SELECT strftime('%H', timestamp) as hour, COUNT(*) as cnt FROM access_logs GROUP BY hour ORDER BY cnt DESC LIMIT 1")
    peak_row = cursor.fetchone()
    peak_hour = peak_row['hour'] if peak_row else "10"

    # Heatmap, scoped to the selected range (minimum 7 days)
    if cfg["heatmap_days"] is None:
        heatmap_where = "1=1"
        heatmap_params = ()
    else:
        heatmap_where = "timestamp >= datetime('now', ?)"
        heatmap_params = (f"-{cfg['heatmap_days']} days",)
    cursor.execute(f"""
        SELECT strftime('%w', timestamp) as day_of_week,
               strftime('%H', timestamp) as hour,
               COUNT(*) as count
        FROM access_logs
        WHERE {heatmap_where}
        GROUP BY day_of_week, hour
    """, heatmap_params)
    heatmap_data = [{"day": r["day_of_week"], "hour": r["hour"], "count": r["count"]} for r in cursor.fetchall()]

    # Timeline granularity depends on the range: hourly for the last 24h, daily otherwise
    if cfg["timeline_gran"] == "hour":
        cursor.execute("""
            SELECT strftime('%Y-%m-%d %H:00', timestamp) as bucket,
                   SUM(CASE WHEN status='ALLOWED' THEN 1 ELSE 0 END) as granted,
                   SUM(CASE WHEN status != 'ALLOWED' THEN 1 ELSE 0 END) as denied
            FROM access_logs
            WHERE timestamp >= datetime('now', '-24 hours')
            GROUP BY bucket ORDER BY bucket
        """)
    else:
        if cfg["timeline_hours"] is None:
            tl_where = "1=1"
            tl_params = ()
        else:
            tl_where = "timestamp >= datetime('now', ?)"
            tl_params = (f"-{cfg['timeline_hours']} hours",)
        cursor.execute(f"""
            SELECT date(timestamp) as bucket,
                   SUM(CASE WHEN status='ALLOWED' THEN 1 ELSE 0 END) as granted,
                   SUM(CASE WHEN status != 'ALLOWED' THEN 1 ELSE 0 END) as denied
            FROM access_logs
            WHERE {tl_where}
            GROUP BY bucket ORDER BY bucket
        """, tl_params)
    line_data = [{"label": r["bucket"], "granted": r["granted"], "denied": r["denied"]} for r in cursor.fetchall()]

    # Card with the most block events
    cursor.execute("""
        SELECT employee_name, COUNT(*) as cnt
        FROM access_logs WHERE status='BLOCKED_CARD'
        GROUP BY employee_name ORDER BY cnt DESC LIMIT 1
    """)
    ba = cursor.fetchone()

    # Currently blocked employees
    cursor.execute("""
        SELECT e.card_uid, e.full_name, e.role,
               COALESCE(
                   (SELECT l.status FROM access_logs l
                    WHERE l.card_uid = e.card_uid
                    AND l.status IN ('CARD_LOCKED','BLOCKED_CARD')
                    ORDER BY l.id DESC LIMIT 1),
                   'BLOCKED_CARD'
               ) as reason
        FROM employees e WHERE e.is_active = 0
    """)
    blocked = [{"card_uid": r["card_uid"], "name": r["full_name"], "role": r["role"], "reason": r["reason"]} for r in cursor.fetchall()]

    # Full employee list, for live updates to the "Manage Employees" table
    cursor.execute("""
        SELECT id, national_id, personnel_code, full_name, role, card_uid, is_active
        FROM employees ORDER BY full_name COLLATE NOCASE
    """)
    employees = [{
        "id": r["id"], "national_id": r["national_id"], "personnel_code": r["personnel_code"],
        "full_name": r["full_name"], "role": r["role"], "card_uid": r["card_uid"], "is_active": r["is_active"]
    } for r in cursor.fetchall()]

    conn.close()

    result = {
        "range": rng,
        "total": total, "allowed": allowed, "denied": denied,
        "failure_rate": failure_rate, "success_rate": success_rate,
        "peak_hour": peak_hour,
        "heatmap": heatmap_data,
        "blocked_analysis": {"name": ba["employee_name"], "count": ba["cnt"]} if ba else None,
        "line": line_data,
        "timeline_gran": cfg["timeline_gran"],
        "blocked_employees": blocked,
        "employees": employees,
    }
    _stats_cache[rng] = {"data": result, "ts": now}
    return jsonify(result)


if __name__ == "__main__":
    if arduino:
        threading.Thread(target=serial_listener, daemon=True).start()
    app.run(port=5000, debug=False, threaded=True)