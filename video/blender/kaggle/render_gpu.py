# Kaggle GPU render job for the Shiva story video (pushed by kaggle_push.py, which fills JOBS and BUDGET_H).
# Clones the branch, installs Blender + assets, builds the story scenes and renders the given sub-chunks
# on the GPUs (OptiX/CUDA), encoding each to /kaggle/working/<story>_SSSS_EEEE.mp4 exactly like render_story.sh.
import os
import subprocess
import time

JOBS = __JOBS__          # list of (story, start, end)
BUDGET_H = __BUDGET_H__  # stop starting new sub-chunks after this many hours
T0 = time.time()
OUT = "/kaggle/working"
REPO = "/tmp/repo"
WORK = "/tmp/work"
BR = "claude/dreamy-franklin-xvbmb3"
LOG = open(f"{OUT}/log.txt", "a", buffering=1)


def log(*a):
    msg = f"[{(time.time() - T0) / 60:6.1f}m] " + " ".join(str(x) for x in a)
    print(msg, flush=True)
    LOG.write(msg + "\n")


def sh(cmd, check=True, quiet=False):
    r = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True)
    if not quiet or r.returncode:
        log("$", cmd if isinstance(cmd, str) else " ".join(cmd)[:200], "->", r.returncode)
        tail = (r.stdout + r.stderr).strip().splitlines()[-12:]
        for line in tail:
            log("   ", line[:300])
    if check and r.returncode:
        raise SystemExit(f"command failed: {cmd}")
    return r


GPU_EXPR = """
import bpy
p = bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX', 'CUDA'):
    try:
        p.compute_device_type = t
        p.refresh_devices()
        if any(d.type == t for d in p.devices):
            break
    except Exception as e:
        print('no', t, e)
for d in p.devices:
    d.use = d.type != 'CPU'
print('DEVICES', p.compute_device_type, [(d.name, d.type, d.use) for d in p.devices])
sc = bpy.context.scene
sc.cycles.device = 'GPU'
sc.render.use_overwrite = False
sc.render.use_placeholder = True
"""

sh("nvidia-smi --query-gpu=name,memory.total --format=csv", check=False)
sh("apt-get install -y -q libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libgl1 unzip ffmpeg "
   "|| (apt-get update -q && apt-get install -y -q libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libgl1 unzip ffmpeg)",
   check=False, quiet=True)
sh(f"git clone -q --depth 1 --single-branch -b {BR} https://github.com/rachitdavecan/myInfo {REPO}", quiet=True)
env = dict(os.environ, WORK=WORK, ASSETS=f"{WORK}/assets", SAMPLES="22")
os.environ.update(env)
sh(f"bash {REPO}/video/blender/setup_assets.sh", quiet=True)
log("setup done")
B = f"{WORK}/blender-4.5.17-linux-x64/blender"

per_frame = None
done = []
for story, s, e in JOBS:
    n = e - s + 1
    name = f"{story}_{s:04d}_{e:04d}.mp4"
    elapsed = time.time() - T0
    est = (per_frame or 12.0) * n + 240
    if elapsed + est > BUDGET_H * 3600:
        log("SKIP (budget)", name)
        continue
    blend = f"{WORK}/{story}.blend"
    if not os.path.exists(blend):
        t = time.time()
        sh([B, "-b", "--python", f"{REPO}/video/blender/stories/{story}.py", "--", blend], check=False, quiet=True)
        if not os.path.exists(blend):
            log("BUILD FAILED", story)
            continue
        log("built", story, f"{time.time() - t:.0f}s")
    fdir = f"{WORK}/frames/{story}"
    os.makedirs(fdir, exist_ok=True)
    t = time.time()
    r = subprocess.run([B, "-b", blend, "-o", f"{fdir}/f_####", "-F", "PNG", "--python-expr", GPU_EXPR,
                        "-s", str(s), "-e", str(e), "-a"], capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if line.startswith("DEVICES") and not done:
            log(line[:300])
    def ok(f):
        p = f"{fdir}/f_{f:04d}.png"
        return os.path.exists(p) and os.path.getsize(p) > 0
    missing = [f for f in range(s, e + 1) if not ok(f)]
    if missing:
        log("MISSING frames", name, missing[:10], r.stderr[-500:])
        continue
    per_frame = (time.time() - t) / n
    sh(f"ffmpeg -y -loglevel error -framerate 24 -start_number {s} -i {fdir}/f_%04d.png -frames:v {n} "
       f"-c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p {OUT}/{name}")
    done.append(name)
    log("DONE", name, f"{per_frame:.1f} s/frame")
    if per_frame > 30:
        log("GPU looks inactive (too slow); stopping")
        break
log("FINISHED", len(done), "chunks:", " ".join(done))
