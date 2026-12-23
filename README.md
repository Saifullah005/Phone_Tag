# Phone Tag

A privacy-preserving lost-device tracker built from scratch: an Android phone acts as the tag and broadcasts a rotating Bluetooth Low Energy (BLE) ID, a laptop listens and reports what it hears, and an owner program that holds the secret decides which sightings are genuine, beeps as you get closer, and shows a live dashboard on an iPhone.

This document is the build-and-run guide. Follow it top to bottom.

## Contents

1. [How the pieces fit](#1-how-the-pieces-fit)
2. [Requirements](#2-requirements)
3. [Repository layout](#3-repository-layout)
4. [Setup (laptop)](#4-setup-laptop)
5. [Create your secret](#5-create-your-secret)
6. [Build and install the tag app (Android)](#6-build-and-install-the-tag-app-android)
7. [Launch sequence](#7-launch-sequence)
8. [Open the dashboard on the iPhone](#8-open-the-dashboard-on-the-iphone)
9. [Verify that everything works](#9-verify-that-everything-works)
10. [Configuration](#10-configuration)
11. [Troubleshooting](#11-troubleshooting)
12. [Security rules](#12-security-rules)
13. [Notes on AI-generated parts](#13-notes-on-ai-generated-parts)

---

## 1. How the pieces fit

| Piece | Runs on | File | Holds the secret? |
|---|---|---|---|
| Tag | Android phone | `tag-app/android-ble-tag/` | Yes |
| Finder | Laptop | `finder.py` | **No** |
| Report server | Laptop | `Server/server.py` | **No** |
| Owner (verifies, beeps, serves the dashboard) | Laptop | `Owner.py` | Yes |
| Dashboard | iPhone (Safari) | served by `Owner.py` | No |

Data flow: **tag** broadcasts an ID, **finder** hears it and POSTs a report `{tag_id, rssi, time}` to the **server**, and the **owner** reads the reports, keeps only those whose ID was produced from the secret, and shows them.

The tag ID for each 300-second time slot is:

```
slot   = int(unix_time) // 300
tag_id = first 16 hex characters of HMAC-SHA256(key = secret text, message = str(slot))
```

---

## 2. Requirements

### Hardware

- Windows 11 laptop with a working Bluetooth LE adapter (Bluetooth switched on)
- Android phone, Android 8.1 (API 27) or newer, with a USB data cable
- iPhone with Safari (it only displays the dashboard; no app and no Mac needed)
- Laptop and iPhone on the **same Wi-Fi network**

### Software

| Software | Notes |
|---|---|
| Python | Developed and tested on 3.13. Install from python.org and tick "Add Python to PATH". |
| Git | To clone the repository. |
| Android Studio | Download from `https://developer.android.com/studio` only. Needed once to install the tag app. |
| Python packages | Listed in `requirements.txt` (section 4). |

### Android phone preparation

1. Enable **Developer options**: Settings, About phone, tap the build number seven times (the exact path varies by phone).
2. Turn on **USB debugging**.
3. Set the date and time to **automatic**. The tag and the owner must agree on the time slot, so a wrong phone clock breaks verification.

---

## 3. Repository layout

```
Phone_Tag/
|-- README.md
|-- requirements.txt
|-- .gitignore               # must list secrets.txt, venv/ and __pycache__/
|-- idgen.py                 # make_id() and find_slot(); shared by the owner and tests
|-- finder.py                # listens for the tag, posts reports (no secret)
|-- Owner.py                 # verifies reports, proximity beep, dashboard + JSON API
|-- dashboard.html           # the iPhone dashboard page served by Owner.py
|-- scan.py                  # early test rig (finder and owner in one file)
|-- secrets.txt              # YOU create this; never committed
|-- Server/
|   |-- server.py            # report relay (Flask)
|   `-- try_post.py          # sends a hand-made report for testing
`-- tag-app/
    `-- android-ble-tag/     # Android Studio project (the tag)
```

---

## 4. Setup (laptop)

Open PowerShell and run these commands one by one.

```powershell
git clone https://github.com/Saifullah005/Phone_Tag.git
cd Phone_Tag

python -m venv venv
venv\Scripts\activate

python -m pip install -r requirements.txt
```

If PowerShell refuses to activate the environment ("running scripts is disabled"), run this once and try again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Confirm the install:

```powershell
pip show bleak flask requests
```

Every new terminal you open for this project needs `venv\Scripts\activate` first. The prompt shows `(venv)` when it is active.

---

## 5. Create your secret

The secret is a random 32-character value. It is written straight into `secrets.txt` without being displayed:

```powershell
python -c "import secrets; open('secrets.txt','w').write(secrets.token_hex(16))"
```

Check the file contains exactly 32 characters:

```powershell
python -c "print(len(open('secrets.txt').read().strip()))"
```

It must print `32`. Run the built-in tests:

```powershell
python idgen.py
```

All four tests must show `expected` and `got` with the same value (the two "None" tests print `None`).

To see the ID your tag should currently be broadcasting:

```powershell
python -c "import time; from idgen import make_id, secret_bytes, SLOTSEC; print(make_id(int(time.time()) // SLOTSEC, secret_bytes))"
```

---

## 6. Build and install the tag app (Android)

1. Plug the phone into the laptop and accept the **Allow USB debugging?** prompt (tick "Always allow").
2. Open Android Studio, choose **Open**, and select the folder `tag-app/android-ble-tag` (the one that contains `settings.gradle`). Choose **Trust Project** if asked.
3. Wait for the Gradle sync to finish. If it offers to install a missing SDK platform, accept. If it suggests updating the Android Gradle Plugin, you can ignore that.
4. Pick your phone in the device list at the top of the window.
5. Press the green **Run** button. The first build takes a few minutes. Some phones ask you to allow installation over USB; accept it.
6. On the phone, grant the permission prompts the app shows.
7. Type your secret (the 32 characters in `secrets.txt`) into the app's secret field and press **Start**. A notification appears while it broadcasts.
8. Open the phone's battery settings and set the app to **not optimized** (unrestricted), and allow auto-start if your phone has that option. Otherwise the phone may stop the broadcast in the background.

Check: the ID shown in the app must equal the ID printed by the last command in section 5. If they differ, see Troubleshooting.

---

## 7. Launch sequence

Start the programs in this order, each in its **own** terminal (activate `venv` in each). The laptop's Bluetooth must be on.

| Step | Terminal | Command | What you should see |
|---|---|---|---|
| 1 | A | `python Server\server.py` | `Running on http://127.0.0.1:5000`. Leave it open. |
| 2 | B | `python finder.py` | Lines appear once the tag is heard, each followed by `<Response [200]>`. Runs until you press Ctrl+C. |
| 3 | C | `python Owner.py` | `newest ... smoothed ... zone ...` lines, beeps, and two printed dashboard addresses. |
| 4 | Phone | Open the tag app, press **Start** | Notification shown; the phone is now broadcasting. |
| 5 | iPhone | Open the address printed by step 3 | The dashboard (section 8). |

To stop: press **Ctrl+C** in each terminal, then **Stop** in the tag app.

The server keeps its reports in memory, so restarting it clears them.

---

## 8. Open the dashboard on the iPhone

1. `Owner.py` prints a line such as `Dashboard on the iPhone : http://192.168.1.23:5001`. Type exactly that address into Safari on the iPhone.
2. If the page does not load, allow the port through Windows Firewall. Open PowerShell **as administrator** and run:

```powershell
New-NetFirewallRule -DisplayName "Phone Tag dashboard" -Direction Inbound -Protocol TCP -LocalPort 5001 -Action Allow -Profile Private
```

   Also accept the Windows prompt that asks whether Python may use the network on private networks.
3. To make it behave like an app: in Safari tap **Share**, then **Add to Home Screen**.
4. Open the page with `?demo=1` at the end of the address (for example `http://192.168.1.23:5001/?demo=1`) to see it with sample data and no Bluetooth.

The dashboard shows the proximity zone (very near, near, far, not in range), a signal meter, the signal over the last two minutes, and the verified sightings. Only sightings that match your secret appear.

---

## 9. Verify that everything works

| Check | How | Expected |
|---|---|---|
| ID agreement | Compare the app's ID with the command at the end of section 5 | Identical |
| Genuine tag | Run the launch sequence with the tag broadcasting | Owner prints readings; dashboard shows "Verified tag" |
| Proximity | Walk toward and away from the laptop | Beeps speed up when closer, slow down when farther |
| Tag leaves | Press **Stop** in the tag app | Within about 10 seconds the owner reports "Tag not in range" and the beeping stops |
| Fake tag | With the server running, edit `Server/try_post.py` so it posts a report with `"tag_id": "0123456789abcdef"` and the keys `tag_id`, `rssi`, `time` (lowercase), then run `python Server\try_post.py` | The report is never counted as genuine |
| Slot rollover | Leave the tag running past a 5-minute boundary | The app's ID changes and the owner keeps recognizing it |

---

## 10. Configuration

| Setting | File | Default | Meaning |
|---|---|---|---|
| `SLOTSEC` | `idgen.py` | `300` | Length of a time slot in seconds. The tag app uses 300 too; change both or neither. |
| `WINDOW` | `Owner.py` | `5` | Accept IDs from the current slot and the previous four (about 25 minutes). |
| `MAXAGE` | `Owner.py` | `10` | A sighting older than this many seconds no longer counts as "in range". |
| `SMOOTH_N` | `Owner.py` | `5` | Number of recent readings averaged to steady the signal. |
| `SENDTIME` | `finder.py` | `1` | Minimum seconds between reports for the same ID. |
| Zone limits | `Owner.py` | -56 and -68 dBm | Boundaries between very near, near and far. |
| Beep gaps | `Owner.py` | 0.1 to 1.6 s | Waiting time between beeps, shorter when the signal is stronger. |
| Server port | `Server/server.py` | `5000` | Where finders post reports. |
| Dashboard port | `Owner.py` | `5001` | Where the dashboard is served. |

RSSI values are negative; a number closer to zero means a stronger signal.

---

## 11. Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| `Fatal error in launcher` when running `pip` | The virtual environment was moved or copied. Delete the `venv` folder and repeat section 4. |
| Finder prints nothing | Bluetooth is off, the tag is not broadcasting, or the tag app was stopped by the phone (battery settings, section 6 step 8). |
| Owner always says "Tag not in range" | The ID has expired or does not match. Check that the phone's secret is identical to `secrets.txt`, that the phone's clock is automatic, and that the finder is running and printing `200`. |
| The app's ID differs from the laptop's | Different secret text, or a wrong phone clock. The secret must be typed exactly, with no spaces. |
| `KeyError: 'tag_id'` | A malformed report is in the server's list. Restart `Server\server.py` to clear it. The current owner skips malformed reports. |
| `Connection refused` in the finder or owner | The server is not running. Start it first (section 7, step 1). |
| iPhone cannot open the dashboard | Different Wi-Fi networks, wrong address, or the firewall rule from section 8 is missing. |
| No beep | The beep uses `winsound`, which exists only on Windows. Also check the laptop volume. |
| Beeping speeds jump around while standing still | The smoothed signal sits on a zone limit. Move slightly or adjust the limits in `Owner.py`. |
| The tag's Bluetooth address keeps changing | Expected. Android rotates it for privacy; the tag is recognized by the ID in the packet, not the address. |

---

## 12. Security rules

- `secrets.txt` must **never** be committed, uploaded, or pasted into a chat or an AI tool. Confirm that `.gitignore` lists it, and run `git status` before every commit.
- Deleting a committed file does not remove it from git history. If a secret was ever committed or shared, generate a new one (section 5) and reinstall it on the phone.
- The secret is stored unencrypted in the tag app's private storage. This is a known limitation.
- Reports between the finder, the server and the owner are plain text on the local network; end-to-end encryption is not implemented.

---

## 13. Notes on AI-generated parts

The Android tag app and the dashboard page were generated by AI tools from a written specification and then reviewed and tested. The ID scheme, the verification logic (`idgen.py`, `Owner.py`), the finder, the report server and the tests were written by the project author.