import requests
from idgen import find_slot, secret_bytes,SLOTSEC
import time as t
import winsound as beep
MAXAGE = 10
WINDOW = 5



def beep_gap(smoothed):
    if smoothed > -50:
        return 0.1
    elif smoothed >= -56:
        return 0.3
    elif smoothed >= -62:
        return 0.6
    elif smoothed >= -68:
        return 1.0
    else:
        return 1.6


def getTrail():
    time = t.time()
    timeSlot = int(time // SLOTSEC)
    r = requests.get("http://127.0.0.1:5000/reports")
    items = r.json()

    trail = []
    for item in items:
        if "tag_id" not in item or "rssi" not in item or "time" not in item:
            continue
        val = item["tag_id"]     
        capturedId = val[:16]
        matchedSlot = find_slot(capturedId, secret_bytes, timeSlot, WINDOW)
    
        if matchedSlot is not None:
            trail.append({"slot": matchedSlot, "rssi": item["rssi"], "time": item["time"]})
  
    return trail

       
while True:
    data = getTrail()
    now = t.time()
    fresh = [current for current in data if now-current["time"] <= MAXAGE]
    if fresh:
        recent_rssi = [entry["rssi"] for entry in fresh[-5:]]
        smoothed = sum(recent_rssi) / len(recent_rssi)
        print("newest", fresh[-1]["rssi"], " smoothed", round(smoothed, 1))
        beep.Beep(1000, 150)
        t.sleep(beep_gap(smoothed))
    else:
        print("Tag not in range")
        t.sleep(1)