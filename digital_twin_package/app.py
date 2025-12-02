
import os, json
from datetime import datetime, timezone
from flask import Flask, request, jsonify, send_from_directory
from flask_socketio import SocketIO
import psycopg2
import psycopg2.extras

DB_DSN = "host=db user=postgres password=postgres dbname=dtwin"

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

def get_conn():
    return psycopg2.connect(DB_DSN, cursor_factory=psycopg2.extras.DictCursor)

@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/ingest", methods=["POST"])
def ingest():
    payload = request.get_json()
    device = payload.get("device_id", "simulator")
    readings = payload.get("readings", [])
    now = datetime.now(timezone.utc).isoformat()

    try:
        conn = get_conn()
        with conn:
            with conn.cursor() as cur:
                for r in readings:
                    ts = r.get("ts", now)
                    cur.execute(
                        "INSERT INTO measurements (ts, device_id, point, value, unit) VALUES (%s,%s,%s,%s,%s)",
                        (ts, device, r["point"], r["value"], r["unit"])
                    )
    except Exception as e:
        return jsonify({"status":"error","msg":str(e)}), 500

    socketio.emit("update", {"device": device, "readings": readings})
    return jsonify({"status":"ok"})

if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5000)
