"""
Red Room - extra maps for Blender 4.x (uses the helpers from build_assets.py)

  blender --background --python build_maps.py

Writes map_rooftops.glb (night city rooftops) and map_yard.glb (daytime
shipping container yard) to ../game/assets/models/, plus preview renders in
../docs/. Same naming rules as the Red Room map (-col, Spawn_, Way_, Pick_,
Lamp_).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_assets import (OUT, PREVIEW, box, cyl, empty, export, mat, reset_scene,  # noqa: E402
                          wedge, _mats)
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402


def bounds(W, D, H, floor_mat, wall_mat=None, visible_walls=False):
    box("Floor-col", (W + 6, D + 6, 1), (0, 0, -0.5), floor_mat)
    suffix = "-col" if visible_walls else "-colonly"
    wm = wall_mat or floor_mat
    box("WallN" + suffix, (W + 4, 2, H), (0, D / 2 + 1, H / 2), wm)
    box("WallS" + suffix, (W + 4, 2, H), (0, -D / 2 - 1, H / 2), wm)
    box("WallE" + suffix, (2, D + 4, H), (W / 2 + 1, 0, H / 2), wm)
    box("WallW" + suffix, (2, D + 4, H), (-W / 2 - 1, 0, H / 2), wm)
    box("Ceiling-colonly", (W + 4, D + 4, 1), (0, 0, H + 1), wm)


def picks_and_marks(spawns, ways, picks, lamps):
    for i, p in enumerate(spawns):
        empty(f"Spawn_{i:02d}", p)
    for i, p in enumerate(ways):
        empty(f"Way_{i:02d}", p)
    counts = {}
    for kind, p in picks:
        counts[kind] = counts.get(kind, 0) + 1
        empty(f"Pick_{kind}_{counts[kind]:02d}", p)
    for i, p in enumerate(lamps):
        empty(f"Lamp_{i:02d}", p)


def preview(name, cam_loc, look, world_col, sun_energy, sun_rot, lamp_col, lamp_energy, hide=()):
    scn = bpy.context.scene
    for o in scn.objects:
        if o.name.startswith("Ceiling") or o.name in hide:
            o.hide_render = True
    cd = bpy.data.cameras.new("Cam")
    cd.lens = 22
    cam = bpy.data.objects.new("Cam", cd)
    scn.collection.objects.link(cam)
    cam.location = cam_loc
    cam.rotation_euler = (Vector(look) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scn.camera = cam
    sd = bpy.data.lights.new("Sun", "SUN")
    sd.energy = sun_energy
    sun = bpy.data.objects.new("Sun", sd)
    sun.rotation_euler = sun_rot
    scn.collection.objects.link(sun)
    for o in list(scn.objects):
        if o.name.startswith("Lamp_"):
            ld = bpy.data.lights.new("L" + o.name, "POINT")
            ld.energy = lamp_energy
            ld.color = lamp_col
            lo = bpy.data.objects.new("L" + o.name, ld)
            lo.location = o.location
            scn.collection.objects.link(lo)
    w = bpy.data.worlds.new("W")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (*world_col, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    scn.world = w
    scn.render.engine = "CYCLES"
    scn.cycles.device = "CPU"
    scn.cycles.samples = 20
    scn.cycles.use_denoising = True
    scn.render.resolution_x = 1280
    scn.render.resolution_y = 720
    scn.view_settings.view_transform = "Standard"
    scn.render.filepath = os.path.join(PREVIEW, f"{name}_preview.png")
    bpy.ops.render.render(write_still=True)


# --------------------------------------------------------------------------
# NEON ROOFTOPS (night)
# --------------------------------------------------------------------------

def build_rooftops():
    reset_scene()
    _mats.clear()
    random.seed(21)
    W, D, H = 90.0, 60.0, 34.0
    street = mat("Asphalt", (0.07, 0.07, 0.09))
    walk = mat("Sidewalk", (0.25, 0.25, 0.3))
    bcols = [mat(f"Bldg{i}", c) for i, c in enumerate(
        [(0.18, 0.16, 0.28), (0.26, 0.2, 0.32), (0.14, 0.2, 0.3), (0.3, 0.22, 0.24), (0.2, 0.24, 0.26)])]
    roof = mat("Roof", (0.32, 0.32, 0.38))
    trim = mat("RoofTrim", (0.12, 0.12, 0.16))
    win = mat("Window", (1.0, 0.85, 0.5), emission=(1.0, 0.75, 0.35))
    pink = mat("NeonPink", (1.0, 0.2, 0.7), emission=(1.0, 0.1, 0.6))
    cyan = mat("NeonCyan", (0.1, 0.9, 1.0), emission=(0.0, 0.8, 1.0))
    metal = mat("Metal", (0.35, 0.37, 0.4), metal=0.6, rough=0.5)
    wood = mat("Plank", (0.45, 0.3, 0.15))
    tank = mat("Tank", (0.4, 0.28, 0.18))

    bounds(W, D, H, street)
    # sidewalks along the streets
    box("SidewalkA-col", (W, 3, 0.25), (0, -9.5, 0.12), walk)
    box("SidewalkB-col", (W, 3, 0.25), (0, 9.5, 0.12), walk)

    # buildings on a grid: (x, y, w, d, h)
    blocks = []
    xs = [-36, -21, -6, 9, 24, 38]
    for i, x in enumerate(xs):
        for j, y in enumerate((-21, 21)):
            w = random.choice((10, 11, 12))
            d = random.choice((12, 14))
            h = random.choice((8, 11, 14, 17, 20))
            blocks.append((x, y, w, d, h))
    # middle row (street between) only a few low buildings
    blocks += [(-28, 0, 8, 6, 6), (0, 0, 9, 7, 10), (28, 0, 8, 6, 7)]
    roofs = []
    for k, (x, y, w, d, h) in enumerate(blocks):
        m = bcols[k % len(bcols)]
        box(f"Bldg_{k:02d}-col", (w, d, h), (x, y, h / 2), m)
        box(f"RoofTop_{k:02d}-col", (w + 0.4, d + 0.4, 0.4), (x, y, h + 0.2), roof)
        # parapet edges (low cover)
        box(f"ParN_{k:02d}-col", (w + 0.4, 0.4, 0.9), (x, y + d / 2, h + 0.85), trim)
        box(f"ParS_{k:02d}-col", (w + 0.4, 0.4, 0.9), (x, y - d / 2, h + 0.85), trim)
        # lit windows on the street side
        side = -1 if y > 0 else 1
        if abs(y) > 5:
            for fz in range(2, int(h) - 1, 3):
                for fx in range(-int(w / 2) + 2, int(w / 2) - 1, 3):
                    if random.random() < 0.55:
                        box(f"Win_{k}_{fz}_{fx}", (1.2, 0.1, 1.2), (x + fx, y + side * (d / 2 + 0.02), fz), win)
        # roof props: AC units, water tank
        box(f"AC_{k:02d}-col", (1.6, 1.2, 1.1), (x - w / 4, y + d / 5, h + 0.95), metal, bevel=0.05)
        if k % 3 == 0:
            cyl(f"Tank_{k:02d}-col", 1.2, 2.2, (x + w / 4, y - d / 5, h + 1.5), tank, segs=10)
            for li, (lx, ly) in enumerate([(-0.8, -0.8), (0.8, 0.8)]):
                pass
        roofs.append((x, y, h + 0.4))

    # neon signs on building faces
    lamps = []
    for k, (x, y, w, d, h) in enumerate(blocks):
        if abs(y) < 5:
            continue
        side = -1 if y > 0 else 1
        mm = pink if k % 2 else cyan
        sx = x + random.uniform(-w / 4, w / 4)
        box(f"Neon_{k:02d}", (3.0, 0.2, 1.0), (sx, y + side * (d / 2 + 0.15), min(h - 2, 7.5)), mm)
        lamps.append((sx, y + side * (d / 2 + 2.5), min(h - 2, 7.5)))

    # plank bridges between some neighbouring rooftops
    for a, b in [(0, 2), (2, 4), (6, 8), (8, 10), (1, 3), (5, 7), (9, 11), (12, 13), (13, 14)]:
        if a >= len(blocks) or b >= len(blocks):
            continue
        xa, ya, wa, da, ha = blocks[a]
        xb, yb, wb, db, hb = blocks[b]
        h = min(ha, hb) + 0.4
        mid = ((xa + xb) / 2, (ya + yb) / 2)
        length = math.hypot(xb - xa, yb - ya)
        ang = math.atan2(yb - ya, xb - xa)
        box(f"Bridge_{a}_{b}-col", (length, 2.2, 0.25), (mid[0], mid[1], h + 0.12), wood, rot=(0, 0, ang))

    # street props: cars, crates, lamp posts
    for i, x in enumerate((-30, -12, 6, 20, 34)):
        y = random.choice((-4, 4))
        c = bcols[i % len(bcols)]
        box(f"Car_{i}-col", (4.2, 1.9, 1.0), (x, y, 0.6), c, bevel=0.15)
        box(f"CarTop_{i}-col", (2.4, 1.7, 0.8), (x - 0.3, y, 1.5), c, bevel=0.15)
    for i, x in enumerate((-40, -15, 15, 40)):
        cyl(f"Post_{i}", 0.12, 6, (x, -8, 3), metal, segs=6)
        box(f"PostLamp_{i}", (0.9, 0.4, 0.2), (x, -7.6, 6), win)
        lamps.append((x, -7, 5.5))

    spawns = [(r[0], r[1], r[2] + 0.4) for r in roofs[:12:2]] + \
        [(-38, 0, 0.5), (38, 0, 0.5), (-10, -5, 0.5), (10, 5, 0.5), (0, -12, 0.5), (0, 12, 0.5)]
    ways = [(r[0], r[1], r[2] + 0.5) for r in roofs] + \
        [(x, 0, 0.5) for x in range(-40, 41, 10)] + [(x, -9, 0.5) for x in (-30, 0, 30)] + \
        [(x, 9, 0.5) for x in (-30, 0, 30)]
    pk = []
    kinds = ["health", "ammo", "w_sniper", "scope6", "armor", "medkit", "w_smg", "scope3", "energy",
             "w_shotgun", "scope2", "grenade", "w_lmg", "health", "ammo", "w_rifle", "grenade", "energy"]
    for i, (x, y, z) in enumerate(roofs):
        pk.append((kinds[i % len(kinds)], (x + 1.5, y - 1.5, z + 0.1)))
    pk += [("health", (-20, 0, 0.3)), ("ammo", (20, 0, 0.3)), ("grenade", (0, -5, 0.3)),
           ("health", (0, 5, 0.3)), ("ammo", (-38, -6, 0.3)), ("armor", (38, 6, 0.3))]
    picks_and_marks(spawns, ways, pk, lamps)
    export(os.path.join(OUT, "map_rooftops.glb"))
    preview("rooftops", (0, -62, 36), (0, 0, 6), (0.02, 0.02, 0.06), 0.6,
            (math.radians(60), 0, math.radians(30)), (1.0, 0.3, 0.8), 1500, hide=("WallS-colonly",))


# --------------------------------------------------------------------------
# CONTAINER YARD (day)
# --------------------------------------------------------------------------

def build_yard():
    reset_scene()
    _mats.clear()
    random.seed(33)
    W, D, H = 90.0, 60.0, 30.0
    concrete = mat("Concrete", (0.55, 0.55, 0.52))
    fence = mat("Fence", (0.35, 0.38, 0.4))
    stripe = mat("Stripe", (0.95, 0.8, 0.1))
    crane = mat("Crane", (0.95, 0.55, 0.08))
    shed = mat("Shed", (0.6, 0.62, 0.66))
    shed_roof = mat("ShedRoof", (0.35, 0.4, 0.46))
    ccols = [mat(f"Cont{i}", c) for i, c in enumerate(
        [(0.75, 0.15, 0.1), (0.1, 0.35, 0.7), (0.15, 0.55, 0.3), (0.85, 0.55, 0.1), (0.5, 0.5, 0.55),
         (0.6, 0.2, 0.5)])]
    dark = mat("Dark", (0.12, 0.12, 0.14))

    bounds(W, D, H, concrete, fence, visible_walls=True)
    # painted lane lines
    for i, x in enumerate(range(-40, 41, 8)):
        box(f"Lane_{i}", (4, 0.3, 0.02), (x, 0, 0.01), stripe)

    def container(name, x, y, z, rot, length=6.0, col=None):
        m = col or random.choice(ccols)
        box(name + "-col", (length, 2.4, 2.6), (x, y, z + 1.3), m, rot=(0, 0, rot), bevel=0.06)
        # ribs for a corrugated look
        for k in range(int(length) - 1):
            off = -length / 2 + 1 + k
            dx, dy = math.cos(rot) * off, math.sin(rot) * off
            box(f"{name}_rib{k}", (0.12, 2.46, 2.5), (x + dx, y + dy, z + 1.3), m, rot=(0, 0, rot))

    stacks = [(-30, -16, 0, 3), (-30, -12, 0, 2), (-18, 14, math.pi / 2, 2), (-6, -18, 0, 1),
              (6, 18, 0, 3), (18, -14, math.pi / 2, 2), (30, 16, 0, 2), (30, 12, 0, 1),
              (-36, 8, math.pi / 2, 1), (36, -8, math.pi / 2, 3), (-10, 4, 0, 1), (10, -4, 0, 2),
              (0, 22, 0, 1), (0, -24, 0, 2), (-24, -2, math.pi / 4, 1), (24, 2, -math.pi / 4, 1)]
    tops = []
    for i, (x, y, rot, n) in enumerate(stacks):
        length = 12.0 if i % 3 == 0 else 6.0
        for lvl in range(n):
            container(f"Cont_{i:02d}_{lvl}", x, y, lvl * 2.6, rot, length)
        tops.append((x, y, n * 2.6))

    # gantry crane with a walkway on top
    for s in (-1, 1):
        for t in (-1, 1):
            box(f"CraneLeg_{s}_{t}-col", (0.9, 0.9, 16), (s * 10, t * 8, 8), crane)
        box(f"CraneBeam_{s}-col", (0.9, 17, 1.2), (s * 10, 0, 16.6), crane)
    box("CraneDeck-col", (21, 4, 0.5), (0, 0, 16.6), crane)
    box("CraneCab-col", (3, 3, 2.4), (4, 0, 18.1), dark, bevel=0.1)
    box("CraneRailN", (21, 0.15, 1.0), (0, 2, 17.3), dark)
    box("CraneRailS", (21, 0.15, 1.0), (0, -2, 17.3), dark)

    # open warehouse shed with a climbable roof
    box("ShedBack-col", (16, 0.6, 7), (-30, 26, 3.5), shed)
    box("ShedSideW-col", (0.6, 8, 7), (-38, 22, 3.5), shed)
    box("ShedSideE-col", (0.6, 8, 7), (-22, 22, 3.5), shed)
    box("ShedRoof-col", (17, 9, 0.5), (-30, 22, 7.25), shed_roof)
    box("ShedRamp-col", (3, 6, 0.3), (-20, 19, 1.2), dark, rot=(0.45, 0, 0))
    # watch tower
    for i, (x, y) in enumerate([(36, 24), (38.5, 24), (36, 26.5), (38.5, 26.5)]):
        box(f"TowerLeg_{i}-col", (0.4, 0.4, 11), (x, y, 5.5), dark)
    box("TowerDeck-col", (4.5, 4.5, 0.4), (37.25, 25.25, 11.2), shed_roof)
    box("TowerRoof", (5, 5, 0.3), (37.25, 25.25, 14), crane)

    # barrels and pallets for low cover
    for i in range(14):
        x, y = random.uniform(-40, 40), random.uniform(-26, 26)
        if abs(x) < 12 and abs(y) < 10:
            continue
        cyl(f"Barrel_{i}-col", 0.6, 1.4, (x, y, 0.7), random.choice(ccols), segs=10)

    lamps = [(-30, 22, 6), (0, 0, 15), (37, 25, 10), (30, -20, 8), (-30, -20, 8)]
    spawns = [(x, y, z + 0.4) for (x, y, z) in tops[:8]] + \
        [(-40, -26, 0.5), (40, 26, 0.5), (-40, 26, 0.5), (40, -26, 0.5), (0, 0, 17.2), (-30, 22, 7.8)]
    ways = [(x, y, z + 0.5) for (x, y, z) in tops] + \
        [(x, y, 0.5) for x in range(-36, 37, 12) for y in (-20, -8, 8, 20)] + \
        [(0, 0, 17.4), (-30, 22, 8.0), (37.25, 25.25, 11.9)]
    kinds = ["health", "ammo", "w_shotgun", "scope2", "armor", "w_smg", "scope3", "energy",
             "w_sniper", "medkit", "w_lmg", "grenade", "scope6", "health", "w_rifle", "ammo"]
    pk = [(kinds[i % len(kinds)], (x, y, z + 0.1)) for i, (x, y, z) in enumerate(tops)]
    pk += [("w_sniper", (0, 0.8, 16.9)), ("scope6", (37.25, 25.25, 11.5)), ("medkit", (-30, 22, 7.6)),
           ("health", (-30, 22, 0.3)), ("ammo", (0, 0, 0.3)), ("grenade", (20, 0, 0.3)), ("health", (-20, 0, 0.3))]
    picks_and_marks(spawns, ways, pk, lamps)
    export(os.path.join(OUT, "map_yard.glb"))
    preview("yard", (0, -66, 40), (0, 0, 4), (0.45, 0.62, 0.85), 3.0,
            (math.radians(45), 0, math.radians(-35)), (1.0, 0.85, 0.6), 400, hide=("WallS-col",))


if __name__ == "__main__":
    build_rooftops()
    build_yard()
    print("maps done ->", OUT)
