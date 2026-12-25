
import requests
from idgen import find_slot, secret_bytes, SLOTSEC
import time as t
import winsound as beep
import statistics

MAXAGE = 10
WINDOW = 2
POLL_INTERVAL = 0.5


def get_beep_interval(smoothed):
    if smoothed >= -50:
        return 0.2
    elif smoothed >= -56:
        return 0.4
    elif smoothed >= -62:
        return 0.8
    elif smoothed >= -68:
        return 1.3
    else:
        return 2.0


def getTrail():
    timeSlot = int(t.time() // SLOTSEC)

    r = requests.get(
        "http://127.0.0.1:5000/reports",
        timeout=3
    )

    items = r.json()
    trail = []

    for item in items:
        if "tag_id" not in item or "rssi" not in item or "time" not in item:
            continue

        capturedId = item["tag_id"][:16]

        matchedSlot = find_slot(capturedId, secret_bytes, timeSlot, WINDOW)

        if matchedSlot is not None:
            trail.append({"slot": matchedSlot, "rssi": item["rssi"], "time": item["time"]})

    return trail


last_processed_time = 0
next_beep_time = 0
smoothed = None

while True:
        now = t.time()

        data = getTrail()

        fresh = [
            item for item in data
            if 0 <= now - item["time"] <= MAXAGE
        ]

        for i in range(len(fresh)):
            earliest = i

            for j in range(i + 1, len(fresh)):

                if fresh[j]["time"] < fresh[earliest]["time"]:
                    earliest = j

            fresh[i] = fresh[earliest]
            fresh[earliest] = fresh[i]

        if fresh:
            latest_time = fresh[-1]["time"]

            if latest_time > last_processed_time:
                last_processed_time = latest_time

                recent_rssi = [
                    entry["rssi"] for entry in fresh[-5:]
                ]

                smoothed = statistics.median(recent_rssi)

                print("Readings:", recent_rssi, "| Median:", smoothed)

        else:
            smoothed = None
            print("No recent sighting")

        if smoothed is not None and now - last_processed_time <= MAXAGE:

            if now >= next_beep_time:
                beep.Beep(5000, 150)

                interval = get_beep_interval(smoothed)
                next_beep_time = t.time() + interval

        else:
            smoothed = None
            next_beep_time = now

        t.sleep(POLL_INTERVAL)

