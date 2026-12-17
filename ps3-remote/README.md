# PS3 Phone Remote

An Android app that turns your phone (tested target: Samsung Galaxy A15, Android 9+)
into a **Bluetooth keyboard + mouse for the PlayStation 3**. No root needed.

**Install:** copy `release/PS3PhoneRemote.apk` to the phone, open it, and allow
"Install unknown apps" when Android asks.

## What it can and can't do

| Works | Doesn't work |
|---|---|
| Moving around the PS3 menus (XMB) | Most games (they only accept real controllers) |
| YouTube / Netflix / video & Blu-ray apps | The PS button |
| Typing (search, PSN sign-in, web browser) | |
| Mouse pointer in the PS3 web browser | |

The PS3 only lets official Sony controllers play games. A phone can't pretend
to be a DualShock 3 without extra hardware, so for games the reliable fix is a
cheap wired USB PS3 controller.

## First-time pairing (once)

You need to press buttons on the PS3 one time to reach the pairing screen.
Easiest: plug any **USB keyboard** into the PS3 (arrows + Enter move the menu).

1. PS3: **Settings → Accessory Settings → Manage Bluetooth Devices → Register New Device**
2. Phone: open the app, tap **Make visible to PS3**
3. PS3: **Start Scanning**, choose the phone
4. Accept the pairing / passcode on the phone
5. Status turns green; unplug the USB keyboard

After that, just open the app; it reconnects to the PS3 by itself
(or tap **Connect to PS3**).

## Controls

- ▲ ▼ ◀ ▶ = arrow keys
- ✕ OK = Enter, ◯ Back = Esc
- **Mouse** tab: touchpad (drag, tap to click, 2-finger scroll)
- **Type** tab: type text and send it

## Build from source

```
gradle assembleDebug   # needs Android SDK 34 in local.properties (sdk.dir=...)
```
