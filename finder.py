import requests
import asyncio as asy
import time as t
from bleak import BleakScanner as bs

SENDTIME = 1
last_seen = {}
def scanner(device , adv):
    if 65535 in adv.manufacturer_data :
        raw_hex = adv.manufacturer_data[65535].hex()
        captured_id = raw_hex[:16]
        report = {
           "tag_id": captured_id,
            "rssi": adv.rssi,
            "time": t.time(),
        }           
       
     
        
        now = t.time()            
        before = last_seen.get(captured_id , 0)
        if now - before >= SENDTIME:
            print(
                #f"Tag ID: {captured_id}\n"
                #f"/Device address: {device.address}\n"
                #f"Device Name: {device.name}\n"
                f"RSSI: {adv.rssi}\n"
                #f"Manufacturer: {raw_hex}\n"
            )
                    
            print(requests.post("http://127.0.0.1:5000/add", json = report))
            last_seen[captured_id] = now
            #print("greeting" , captured_id)
      


async def main():
    async with bs(scanner):
      while True:
        await asy.sleep(10)
asy.run(main())
