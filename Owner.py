import requests
from idgen import find_slot, secret_bytes,SLOTSEC
import time as t

time = t.time()
timeSlot = int(time // 300)
WINDOW = 5

r = requests.get("http://127.0.0.1:5000/reports")
items = r.json()

for item in items:
    if "tag_id" not in item or "rssi" not in item or "time" not in item:
        continue
    val = item["tag_id"]     
    capturedId = val[:16]
    matchedID = find_slot(val, secret_bytes, timeSlot, WINDOW)
    
    print("Matched ID: " , matchedID)

    print("TagID: " , val , "\nRSSI" , item["rssi"])

    if matchedID is not None:
        print("Genuine")
    else:
        print("Not genuine")