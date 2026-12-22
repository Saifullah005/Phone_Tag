"""Owner dashboard: serves the iPhone page and a small status API.

Run from the project root (next to idgen.py and secrets.txt):
    python dashboard.py
It only READS from the relay server, so Owner.py (the beeper) can run alongside.
The secret stays in this process: no response ever contains it or a tag ID.
"""
import socket
import time
from pathlib import Path

import requests
from flask import Flask, jsonify, send_file

from idgen import find_slot          # our own verification logic

HERE = Path(__file__).resolve().parent
REPORTS_URL = "http://127.0.0.1:5000/reports"
PORT = 8000
SLOTSEC = 300        # ID rotation period (must match idgen and the tag)
WINDOW = 5           # how many slots back a genuine ID is accepted
MAXAGE = 10          # seconds without a sighting before "not in range"
TRAIL_SECONDS = 60   # history shown on the chart
VERY_NEAR = -58      # zone thresholds in dBm: keep equal to Owner.py
NEAR = -70

# The HMAC key is the UTF-8 bytes of the secret TEXT (not hex-decoded).
secret_bytes = (HERE / "secrets.txt").read_text(encoding="utf-8-sig").strip().encode()

app = Flask(__name__)


def genuine_sightings(reports, now):
    """Keep recent, well-formed reports whose ID was made with our secret."""
    slot_now = int(now) // SLOTSEC                      # whole integer, computed fresh
    found = []
    for r in reports:
        try:
            tag_id, rssi, t = r["tag_id"], int(r["rssi"]), float(r["time"])
            if not -5 <= now - t <= TRAIL_SECONDS:      # too old or from the future
                continue
            slot = find_slot(tag_id, secret_bytes, slot_now, WINDOW)
        except (KeyError, TypeError, ValueError, OverflowError):
            continue                                    # malformed: skip, never crash
        if slot is not None:                            # test the RESULT, not the ID
            found.append({"time": t, "rssi": rssi, "slot": slot})
    return sorted(found, key=lambda s: s["time"])


def build_status(trail, now):
    fresh = [s for s in trail if now - s["time"] <= MAXAGE]
    since = round(max(0.0, now - trail[-1]["time"]), 1) if trail else None
    if not fresh:
        return {"in_range": False, "newest_rssi": None, "smoothed_rssi": None,
                "zone": "not in range", "seconds_since_seen": since, "trail": trail}
    last5 = [s["rssi"] for s in fresh[-5:]]             # smoothing against RSSI noise
    smoothed = sum(last5) / len(last5)
    zone = "very near" if smoothed >= VERY_NEAR else "near" if smoothed >= NEAR else "far"
    return {"in_range": True, "newest_rssi": fresh[-1]["rssi"],
            "smoothed_rssi": round(smoothed, 1), "zone": zone,
            "seconds_since_seen": since, "trail": trail}


@app.get("/api/status")
def status():
    try:
        reports = requests.get(REPORTS_URL, timeout=1.5).json()
        if not isinstance(reports, list):
            raise ValueError("expected a list")
    except (requests.RequestException, ValueError):
        return jsonify(error="relay server unreachable"), 503
    now = time.time()
    response = jsonify(build_status(genuine_sightings(reports, now), now))
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
def page():
    return send_file(HERE / "dashboard.html")           # only this one file is served


def lan_ip():
    """Best guess at the laptop's Wi-Fi address (no data is actually sent)."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
        except OSError:
            return "<run ipconfig and use the IPv4 Address>"


if __name__ == "__main__":
    print(f"\nOn the iPhone open:  http://{lan_ip()}:{PORT}\n")
    app.run(host="0.0.0.0", port=PORT, debug=False)     # 0.0.0.0 = reachable over Wi-Fi
