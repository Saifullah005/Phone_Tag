import hashlib
import hmac
import time

t = int(time.time())
SLOTSEC = 300
timeSlot = (t // SLOTSEC)

secret = "Secret_text"
secret_bytes = secret.encode()

def make_id(slot ,secret_bytes) -> str:
    slot_bytes = str(slot).encode()

    full_id = hmac.new(secret_bytes, slot_bytes, hashlib.sha256).hexdigest()
    device_id = full_id[:16]
    return device_id

def find_slot(ID , secret_bytes , slotNumber , window) -> str:
    s = None
    for i in range(window):
        devId =  make_id(slotNumber - i, secret_bytes)
        if ID == devId:
            s = slotNumber - i
            break
    return s

with open("secrets.txt") as f:
    text = f.read().strip()
print(text)

if __name__ == "__main__":

    current = timeSlot

    id_now = make_id(current, secret_bytes)
    id_2_ago = make_id(current - 2, secret_bytes)
    id_10_ago = make_id(current - 10, secret_bytes)
    id_future = make_id(current + 1, secret_bytes)

    print("TEST 1 (ID from now)")
    print("expected:", current)
    print("got:     ", find_slot(id_now, secret_bytes, current, 5))

    print("TEST 2 (ID from 2 slots ago)")
    print("expected:", current - 2)
    print("got:     ", find_slot(id_2_ago, secret_bytes, current, 5))

    print("TEST 3 (ID from 10 slots ago, window is only 5)")
    print("expected: None")
    print("got:     ", find_slot(id_10_ago, secret_bytes, current, 5))

    print("TEST 4 (ID from the future)")
    print("expected: None")
    print("got:     ", find_slot(id_future, secret_bytes, current, 5))
