import asyncio as asy
from bleak import BleakScanner as bs

def scanner(device , adv):
    if 76 in adv.manufacturer_data :
        print(f"Device address{device.address}\nDevice Name: {device.name}\nRSSI: {adv.rssi}\nManufacturere{adv.manufacturer_data}")

async def main():
    async with bs(scanner):
      await asy.sleep(10)

asy.run(main())