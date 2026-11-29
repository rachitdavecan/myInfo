# RED ROOM

A low-poly, cartoon-style **3D jetpack arena shooter**. You fight in a small multi-level red arena with jetpacks, rifles, shotguns and grenades, either against AI bots or with friends over LAN or the internet.

- **3D models:** built in **Blender** from a script (`blender/build_assets.py`)
- **Game:** built in **Godot 4** (free, open source)

![Gameplay](docs/screenshot_game.png)
![Arena overview (Blender render)](docs/map_preview.png)

---

## Ready-made builds

| File | Runs on | How to use it |
|---|---|---|
| **`RedRoom.exe`** (about 98 MB) | Windows 10/11 PCs | Double-click it. It's a single file with nothing to install. If Windows shows "Windows protected your PC", click **More info → Run anyway** (this appears because the file isn't code-signed). |
| **`RedRoom.apk`** (about 52 MB, v1.2) | Android phones and tablets (Android 5+) | Copy it to the phone (WhatsApp to yourself, Google Drive or USB) and tap it. Allow **Install unknown apps** when Android asks. |

iPhone isn't supported. Apple only allows apps built on a Mac with Xcode and a paid Apple developer account.

PC and Android players **can play together** in the same match on the same Wi-Fi (see Multiplayer below).

### Touch controls (phone): PUBG-style
- **Joystick (left):** move. **Slide your thumb up past the stick onto RUN** to lock sprint (auto-run), and tap the stick to stop.
- **Right side:** drag anywhere to look around. **Hold FIRE and drag** to aim while shooting.
- **Left FIRE** button (top-left) for shooting with your left thumb. It can be turned off.
- **SCOPE:** tap to zoom in and tap again to zoom out. You can change it to hold.
- **JUMP:** tap to jump, hold to fly with the jetpack.
- **NADE** (shows grenades left), **R** reload, **L|R** switch shoulder.
- **Weapon slots** (bottom center): tap Pistol / Rifle / Shotgun. Each slot shows its ammo.
- **II** pauses, **TAB** shows scores, and the phone's back button also pauses.

**Customize:** go to Pause → **CONTROLS & SENSITIVITY** (or the same button on the main menu).
- Drag any button to move it. Tap a button and use the size slider to resize it. Use the opacity slider to make buttons more or less see-through.
- **MORE** has camera look sensitivity, scope sensitivity, all-buttons size, and switches for left fire, tap/hold scope, fixed/floating joystick and auto shoulder switch.
- **RESET** restores the defaults and **DONE** saves. Settings are kept on the phone.

### Camera
The camera never goes inside walls. Near a wall it pulls in and switches to your other shoulder, so you can peek around corners. Looking up tilts the view instead of swinging the camera under you. When the camera is squeezed close, or your body would cover the crosshair while aiming, your character is hidden. On PC, **V** switches shoulders.

To rebuild these files yourself, see "Making your own .exe / .apk" below.

## How to play it on your PC (Windows)

1. Download **Godot 4.4 or newer** (the standard version, not .NET) from <https://godotengine.org/download>. It's a single `.exe` that you just unzip and run, with no installer.
2. Download this repository. On GitHub, click **Code → Download ZIP**, then unzip it.
3. Open Godot and click **Import**. Select `red-room/game/project.godot`, then click **Import & Edit**.
   The first import takes a few seconds while Godot reads the Blender models.
4. Press **F5** (or the ▶ Play button at the top right).

### Controls

| Key | Action |
|---|---|
| **W A S D** | Move |
| **Mouse** | Aim |
| **Left click** | Shoot |
| **Right click** | Zoom / steadier aim |
| **Space** | Jump. **Hold in the air to use the JETPACK** (fuel refills on the ground) |
| **Shift** | Sprint |
| **R** | Reload |
| **1 / 2 / 3**, **mouse wheel**, **Q** | Switch weapon (pistol / rifle / shotgun) |
| **G** | Throw grenade |
| **Tab** | Scoreboard |
| **Esc** | Pause menu (mouse sensitivity, leave game) |

### Rules
- Free-for-all deathmatch. **First to 25 kills** or the **most kills after 5 minutes** wins. A new round starts automatically.
- You respawn 3.5 seconds after dying, with 2 seconds of spawn protection (you blink while it's active).
- Health **regenerates** (4 HP per second) after 5 seconds without taking damage.
- Shots to the head do 1.6× damage.

### Bot difficulty (menu: EASY / NORMAL / HARD)
| | Easy | Normal | Hard |
|---|---|---|---|
| Damage bots do to **you** | 30% | 55% | 90% |
| Reaction before shooting | 1.3 s | 0.8 s | 0.35 s |
| Aim | very shaky, short bursts | steadier | accurate, long bursts |
| Range they fight at | 32 m | 48 m | 80 m |

Bots still fight each other at full strength, so matches stay busy even on Easy.

### Weapons
You carry a **pistol + 2 main weapons**, like PUBG. Walk over a gun to pick it up. If both main slots are full, a **TAKE** button appears (**F** on PC) to swap it for the gun in your hands.

| Weapon | Damage | Fire | Magazine | Scopes |
|---|---|---|---|---|
| Pistol | 20 | semi | 12 (unlimited) | up to 2x |
| Rifle (AR) | 13 | auto | 30 | up to **6x** |
| SMG | 10 | very fast auto | 35 | up to 3x |
| Shotgun | 9 × 11 pellets | pump | 6 | up to 2x |
| **Sniper** | 90 | bolt | 5 | **built-in 3x**, up to 6x |
| LMG | 12 | auto | 75 | up to 3x |

**Scopes:** pick up **2x / 3x / 6x** scopes (green, orange and red rings). They're shared by all your guns, within each gun's limit. **SCOPE** (right click) aims. With 2x or more you look through a real scope. The **1x/2x/3x/6x** button (**Z** on PC) switches which scope you use.

### Aiming
- Bullets go where the crosshair points. The **first shot after a short pause is almost perfectly accurate**, and spread gets tighter when you aim (SCOPE) and tighter again through 2x/3x/6x scopes.
- **Recoil recovers:** the crosshair kicks up, then settles back. Fire in short bursts at long range.
- **Aim assist** (on by default; Settings → MORE → Aim assist):
  - Bullets that pass just beside an enemy still hit.
  - On phones, the crosshair slows down over an enemy and gently follows them while you aim or shoot.
  - It's strongest on Easy and lightest on Hard.

### Pickups
| Pickup | Effect |
|---|---|
| ❤ Health pack | +50 health |
| 🩹 Medkit (red bag) | full health |
| ⚡ Energy drink (blue can) | 12 s of +25% speed, fast healing and full jetpack fuel |
| 🛡 Armor vest | 100 armor that absorbs half of the damage you take |
| 🟨 Ammo box | refills ammo for the guns you carry |
| 🟢 Grenades | +2 grenades (max 4) |

### Maps (menu: MAP)
- **Red Room:** the original multi-level red arena.
- **Neon Rooftops:** a night city. Fight across rooftops, jet between buildings and use the plank bridges and the street below.
- **Container Yard:** a daytime shipping port with stacked containers, a crane walkway, a warehouse roof and a sniper tower.

When hosting, everyone who joins plays on the host's map.

---

## Multiplayer

### Same Wi-Fi / LAN
1. One person clicks **HOST GAME**. Their IP address appears in the kill feed and in the **Esc** menu (for example `192.168.1.5`).
2. Everyone else types that IP next to **JOIN** and clicks it.
3. The first time you host, Windows asks to allow Godot through the firewall. Click **Allow**.

### Over the internet
The game uses **UDP port 7777**. Pick one of these:
- **Easiest:** everyone installs a free virtual LAN app such as **Radmin VPN**, **ZeroTier** or **Tailscale** and joins the same network. Then use the host's VPN IP address.
- Or the host **port-forwards UDP 7777** on their router to their PC and shares their public IP.

You can add bots to a hosted game with **Bots when hosting** on the menu. Up to 12 players and bots can play in one game.

---

## Making your own .exe / .apk
Export settings are already in `game/export_presets.cfg`.

**Windows .exe**
1. In Godot, go to **Editor → Manage Export Templates → Download and Install**.
2. Go to **Project → Export → Windows Desktop → Export Project**. It produces one `.exe` with the game embedded, so there's no separate `.pck` to send.

**Android .apk**
1. Install **Android Studio** (it includes the Android SDK) and **JDK 17**.
2. In Godot, open **Editor → Editor Settings → Export → Android** and set the SDK path and Java path. Godot can create a debug keystore for you.
3. Go to **Project → Export → Android → Export Project** and untick **Export With Debug** only if you've set a release keystore.

The APK above was signed with a key that isn't stored in this repo. If you install your own build on a phone that has that version, **uninstall the old Red Room first**, because Android refuses an update signed with a different key.

---

## Editing the 3D models in Blender

Everything 3D (the arena, the soldier, the guns and the pickups) is generated by **`blender/build_assets.py`**.

- **From Blender:** open the **Scripting** tab, open `build_assets.py`, then press **Run Script**.
- **From a terminal:**
  ```
  blender --background --python blender/build_assets.py
  ```
- **With Claude + Blender MCP:** ask Claude to change the script (for example "add a second floor to the bases"), run it, and then reopen Godot so it re-imports the models.

The script writes the `.glb` files into `game/assets/models/` and an overview render to `docs/map_preview.png`.

**Naming rules the game uses** (in Blender object names):

| Name | Meaning in the game |
|---|---|
| `Something-col` | Solid. Players stand on it and bullets hit it |
| `Something-colonly` | An invisible wall or ceiling |
| `Spawn_01`, `Spawn_02` … | Player spawn points (empties) |
| `Way_01` … | Points the bots walk and fly between |
| `Pick_health_01`, `Pick_ammo_01`, `Pick_grenade_01`, `Pick_shotgun_01` | Pickup locations |
| `Lamp_01` … | Red lights |

You can also model by hand in Blender. Just keep these names and export as **glTF 2.0 (.glb)** to `game/assets/models/map.glb`.

---

## Project layout

```
red-room/
├── blender/build_assets.py   # builds all 3D models (Blender 4.x)
├── tools/make_sfx.py         # generates the sound effects (.wav)
├── docs/                     # screenshots
└── game/                     # the Godot 4 project (open project.godot)
    ├── assets/models/*.glb   # exported from Blender
    ├── assets/sfx/*.wav
    ├── scenes/               # main_menu, world, player
    └── scripts/
        ├── game.gd           # settings, controls, network mode, lighting
        ├── world.gd          # match rules, spawning, scores, effects, networking
        ├── player.gd         # movement, jetpack, weapons, damage, animation
        ├── bot_brain.gd      # AI bots
        ├── hud.gd            # HUD, scoreboard, pause and end screens
        ├── pickup.gd, grenade.gd, sfx.gd
```

## Ideas for next steps
- More maps (rooftop, factory, space station)
- Character skins and hats, and a sniper rifle
- Team deathmatch and capture the flag
- Real sound effects and music
