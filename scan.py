import asyncio as asy
import time as t
from bleak import BleakScanner as bs
from idgen import find_slot,make_id,SLOTSEC,secret_bytes

WINDOW = 5
newSlot = int(t.time() // SLOTSEC)
print(make_id(newSlot,secret_bytes))
print(newSlot)

def scanner(device , adv):
    if 65535 in adv.manufacturer_data :
        raw_hex = adv.manufacturer_data[65535].hex()
        captured_id = raw_hex[:16]
        current_slot = int(t.time() // SLOTSEC)
        matched_slot = find_slot(captured_id, secret_bytes, current_slot, WINDOW)

        print(
                  f"Device address: {device.address}\n"
                  f"Device Name: {device.name}\n"
                  f"RSSI: {adv.rssi}\n"
                  f"Manufacturer: {raw_hex}\n"
                  f"Matched Slot: {matched_slot}"
              )

              
        if matched_slot is not None:
            print("Genuine")
        else:
            print("Not Genuine")
      

async def main():
    async with bs(scanner):
      await asy.sleep(20)

asy.run(main())