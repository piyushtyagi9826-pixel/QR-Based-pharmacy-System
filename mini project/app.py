"""
PharmacyQR – Flask Backend
Serves the frontend, handles prescription CRUD, generates QR codes,
and provides a patient-facing schedule page with alarm support.
"""

import os
import socket
import sqlite3
import io
import base64
import secrets
from datetime import datetime

from flask import (
    Flask, request, jsonify, send_from_directory, send_file, Response
)
import qrcode

# ─── App Setup ─────────────────────────────────────────────
app = Flask(__name__, static_folder='.', static_url_path='')
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pharmacyqr.db')


def get_network_base_url():
    """Return a base URL using the network IP so QR codes work on phones."""
    host = request.host  # e.g. 'localhost:5000' or '10.x.x.x:5000'
    if host.startswith('localhost') or host.startswith('127.'):
        ip = socket.gethostbyname(socket.gethostname())
        port = request.host.split(':')[-1] if ':' in request.host else '5000'
        return f'http://{ip}:{port}/'
    return request.host_url


# ─── Database ──────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    conn.executescript('''
        CREATE TABLE IF NOT EXISTS patients (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            phone       TEXT NOT NULL,
            age         INTEGER,
            created_at  TEXT DEFAULT (datetime('now','localtime'))
        );

        CREATE TABLE IF NOT EXISTS prescriptions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            rx_code     TEXT UNIQUE NOT NULL,
            patient_id  INTEGER NOT NULL,
            created_at  TEXT DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (patient_id) REFERENCES patients(id)
        );

        CREATE TABLE IF NOT EXISTS medicines (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            prescription_id INTEGER NOT NULL,
            name            TEXT NOT NULL,
            instruction     TEXT DEFAULT 'Before food',
            frequency       INTEGER DEFAULT 1,
            time_morning    TEXT DEFAULT '08:00',
            time_afternoon  TEXT DEFAULT '14:00',
            time_night      TEXT DEFAULT '21:00',
            FOREIGN KEY (prescription_id) REFERENCES prescriptions(id)
        );
    ''')
    conn.commit()
    conn.close()


init_db()


# ─── Helpers ───────────────────────────────────────────────
def generate_rx_code():
    return 'rx_' + secrets.token_urlsafe(6)


def make_qr_base64(data_str):
    qr = qrcode.QRCode(version=None, box_size=10, border=2,
                        error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(data_str)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    return base64.b64encode(buf.getvalue()).decode('utf-8')


# ─── Static Pages ──────────────────────────────────────────
@app.route('/')
def index():
    return send_from_directory('.', 'index.html')


# ─── Patient Schedule Page ─────────────────────────────────
@app.route('/schedule/<rx_code>')
def schedule_page(rx_code):
    return send_from_directory('.', 'schedule.html')


# ─── API: Create Prescription ──────────────────────────────
@app.route('/api/prescription', methods=['POST'])
def create_prescription():
    data = request.get_json(force=True)

    name  = data.get('name', '').strip()
    phone = data.get('phone', '').strip()
    age   = data.get('age')
    meds  = data.get('medicines', [])

    if not name or not phone:
        return jsonify(error="Patient name and phone are required."), 400
    if not meds:
        return jsonify(error="At least one medicine is required."), 400

    rx_code = generate_rx_code()
    conn = get_db()
    try:
        cur = conn.execute(
            "INSERT INTO patients (name, phone, age) VALUES (?, ?, ?)",
            (name, phone, int(age) if age else None)
        )
        patient_id = cur.lastrowid

        conn.execute(
            "INSERT INTO prescriptions (rx_code, patient_id) VALUES (?, ?)",
            (rx_code, patient_id)
        )
        rx_id = conn.execute(
            "SELECT id FROM prescriptions WHERE rx_code = ?", (rx_code,)
        ).fetchone()['id']

        for m in meds:
            conn.execute('''
                INSERT INTO medicines
                    (prescription_id, name, instruction, frequency,
                     time_morning, time_afternoon, time_night)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                rx_id,
                m.get('name', 'Unnamed'),
                m.get('instruction', 'Before food'),
                int(m.get('frequency', 1)),
                m.get('timeMorning', '08:00'),
                m.get('timeAfternoon', '14:00'),
                m.get('timeNight', '21:00'),
            ))

        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify(error=str(e)), 500
    finally:
        conn.close()

    schedule_url = f"{get_network_base_url()}schedule/{rx_code}"
    qr_b64 = make_qr_base64(schedule_url)

    return jsonify(
        rx_code=rx_code,
        schedule_url=schedule_url,
        qr_png_base64=qr_b64,
        patient_name=name,
        patient_phone=phone,
        created_at=datetime.now().strftime('%d %b %Y, %I:%M %p')
    ), 201


# ─── API: Get Prescription ─────────────────────────────────
@app.route('/api/prescription/<rx_code>', methods=['GET'])
def get_prescription(rx_code):
    conn = get_db()
    row = conn.execute('''
        SELECT p.rx_code, p.created_at,
               pt.name, pt.phone, pt.age
        FROM prescriptions p
        JOIN patients pt ON pt.id = p.patient_id
        WHERE p.rx_code = ?
    ''', (rx_code,)).fetchone()

    if not row:
        conn.close()
        return jsonify(error="Prescription not found."), 404

    meds = conn.execute('''
        SELECT name, instruction, frequency,
               time_morning, time_afternoon, time_night
        FROM medicines
        WHERE prescription_id = (
            SELECT id FROM prescriptions WHERE rx_code = ?
        )
    ''', (rx_code,)).fetchall()
    conn.close()

    return jsonify(
        rx_code=row['rx_code'],
        created_at=row['created_at'],
        patient=dict(name=row['name'], phone=row['phone'], age=row['age']),
        medicines=[dict(m) for m in meds]
    )


# ─── API: List All Prescriptions ───────────────────────────
@app.route('/api/prescriptions', methods=['GET'])
def list_prescriptions():
    conn = get_db()
    rows = conn.execute('''
        SELECT p.rx_code, p.created_at,
               pt.name, pt.phone
        FROM prescriptions p
        JOIN patients pt ON pt.id = p.patient_id
        ORDER BY p.created_at DESC
    ''').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ─── API: QR Image Download ────────────────────────────────
@app.route('/api/qr-image/<rx_code>')
def qr_image(rx_code):
    schedule_url = f"{get_network_base_url()}schedule/{rx_code}"
    qr = qrcode.QRCode(version=None, box_size=10, border=2,
                        error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(schedule_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return send_file(buf, mimetype='image/png',
                     download_name=f'PharmacyQR_{rx_code}.png')


# ─── API: Calendar Alarm (.ics) ────────────────────────────
@app.route('/api/alarm.ics')
def alarm_ics():
    med_name = request.args.get('med', 'Medicine')
    time_str = request.args.get('time', '08:00')
    hour, minute = map(int, time_str.split(':'))

    now = datetime.now()
    # Create event for today (or tomorrow if time has passed)
    event_date = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if event_date < now:
        from datetime import timedelta
        event_date += timedelta(days=1)

    dt_start = event_date.strftime('%Y%m%dT%H%M%S')
    dt_end = (event_date.replace(minute=minute + 5) if minute < 55
              else event_date.replace(hour=hour + 1, minute=0)).strftime('%Y%m%dT%H%M%S')
    uid = f"{med_name}-{time_str}-{now.strftime('%Y%m%d')}@pharmacyqr"

    ics_content = (
        "BEGIN:VCALENDAR\r\n"
        "VERSION:2.0\r\n"
        "PRODID:-//PharmacyQR//Medicine Reminder//EN\r\n"
        "CALSCALE:GREGORIAN\r\n"
        "METHOD:PUBLISH\r\n"
        "BEGIN:VEVENT\r\n"
        f"UID:{uid}\r\n"
        f"DTSTART:{dt_start}\r\n"
        f"DTEND:{dt_end}\r\n"
        "RRULE:FREQ=DAILY\r\n"
        f"SUMMARY:Take {med_name}\r\n"
        f"DESCRIPTION:Medicine reminder from PharmacyQR - Time to take {med_name}\r\n"
        "STATUS:CONFIRMED\r\n"
        "BEGIN:VALARM\r\n"
        "TRIGGER:PT0M\r\n"
        "ACTION:DISPLAY\r\n"
        f"DESCRIPTION:Time to take {med_name}!\r\n"
        "END:VALARM\r\n"
        "BEGIN:VALARM\r\n"
        "TRIGGER:-PT5M\r\n"
        "ACTION:DISPLAY\r\n"
        f"DESCRIPTION:{med_name} in 5 minutes\r\n"
        "END:VALARM\r\n"
        "END:VEVENT\r\n"
        "END:VCALENDAR\r\n"
    )

    return Response(
        ics_content,
        mimetype='text/calendar',
        headers={
            'Content-Disposition': f'inline; filename="Reminder_{med_name}.ics"',
            'Content-Type': 'text/calendar; charset=utf-8',
        }
    )


# ─── Run ───────────────────────────────────────────────────
if __name__ == '__main__':
    import socket
    hostname = socket.gethostname()
    local_ip = socket.gethostbyname(hostname)
    print("\n  PharmacyQR Backend running!")
    print(f"  -> Local:   http://localhost:5000")
    print(f"  -> Network: http://{local_ip}:5000  (use this on your phone)\n")
    app.run(debug=True, host='0.0.0.0', port=5000)
