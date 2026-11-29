# Red Room: Instagram reel kit

| File | What it is |
|---|---|
| `../export/red_room_reel.mp4` (not in git, sent separately) | The 30 s reel: 1080×1920, 30 fps, H.264 with AAC audio at about -14 LUFS (Instagram's loudness) |
| `../docs/reel_cover.jpg` | Cover image (1080×1920). The title sits in the middle so the square grid crop still shows it |
| `make_music.py` | Synthesizes the original 128 BPM soundtrack (no samples, so it's copyright-free) |
| `make_reel.py` | Cuts the gameplay recording, adds text and beat flashes, and mixes the music with game sounds |
| `../game/scripts/trailer_director.gd` | The in-game cinematic camera (`-- --trailer`) that recorded the gameplay |

## Posting checklist
1. **Put your Google Drive link in your Instagram bio.** Edit profile → Links → Add external link. Links in captions and comments **aren't clickable**, so "Link in bio" is what the reel says.
2. In Google Drive, set both game files to **Share → Anyone with the link → Viewer**. Otherwise people get "Request access".
3. Post as a **Reel**. Upload `red_room_reel.mp4` and pick `red_room_cover.jpg` as the cover (Edit cover → Add from camera roll).
4. **Keep the reel's own audio.** It's original music, so it won't be muted. Don't add a song from Instagram's library on top.
5. Paste the caption below.
6. Optional: share the reel to your **Story** with a **Link sticker** pointing to the Drive link. Story links *are* clickable.

## Caption (copy and paste)

```
🔥 RED ROOM is here! 🔥
A low-poly 3D jetpack arena shooter I made 🚀🔫

✈️ Fly with jetpacks
🔫 Rifles, shotguns & grenades
🤖 Smart AI bots (easy / normal / hard)
👥 Play with friends on the same Wi-Fi
📱 Android + 💻 Windows PC

⬇️ FREE DOWNLOAD: link in bio 🔗

Made with Blender + Godot 🎮
Drop your high score in the comments 👇

#indiegame #gamedev #madewithgodot #godotengine #blender3d #lowpoly #indiedev #shootergame #androidgames #mobilegaming #pcgaming #jetpack #fps #tps #gaming #newgame #freegame #gamersofinstagram
```

**Short version:**
```
Fly. Shoot. Win. 🚀🔫 RED ROOM: my free 3D jetpack shooter for Android + PC. Download: link in bio 🔗 #indiegame #gamedev #madewithgodot #lowpoly
```

## Rebuilding the reel
```bash
# 1. record gameplay (about 20 min on a CPU-only machine; much faster with a GPU)
cd ../game
xvfb-run -a -s "-screen 0 1080x1920x24" godot --rendering-driver opengl3 \
  --resolution 1080x1920 --fixed-fps 30 --write-movie /tmp/gameplay.avi -- --trailer
# On Windows with Godot: godot --resolution 1080x1920 --fixed-fps 30 --write-movie gameplay.avi -- --trailer

# 2. music + edit
cd ../trailer
python3 make_music.py /tmp/music.wav
python3 make_reel.py /tmp/gameplay.avi /tmp/music.wav red_room_reel.mp4
```
Every recording is different, because the bots fight differently each time. Re-record if you want other action.
