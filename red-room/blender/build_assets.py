"""
Red Room - asset builder for Blender 4.x

Builds every 3D model the game uses (arena map, soldier, weapons, pickups)
out of low-poly primitives and exports them as .glb files into
../game/assets/models/.

Run it from a terminal:
    blender --background --python build_assets.py
or open it in Blender's Scripting tab and press "Run Script".

Naming rules the Godot game relies on:
  *-col        mesh gets a static collision shape in Godot
  *-colonly    invisible collision only (arena ceiling)
  Spawn_xx     player spawn point (empty)
  Way_xx       AI bot waypoint (empty)
  Pick_<kind>_xx  pickup location (kind = health / ammo / grenade)
  Lamp_xx      red point light location
"""

import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "game", "assets", "models"))
PREVIEW = os.path.normpath(os.path.join(HERE, "..", "docs"))
os.makedirs(OUT, exist_ok=True)
os.makedirs(PREVIEW, exist_ok=True)

random.seed(7)

# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


_mats = {}


def mat(name, color, emission=None, rough=0.85, metal=0.0):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 3.0
    _mats[name] = m
    return m


def _finish(bm, name, material, loc, rot, parent, bevel):
    if bevel > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel,
            segments=1,
            affect="EDGES",
            profile=0.5,
        )
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new(name, me)
    me.materials.append(material)
    obj.location = loc
    obj.rotation_euler = rot
    bpy.context.scene.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def box(name, size, loc, material, rot=(0, 0, 0), parent=None, bevel=0.0, pivot=None):
    """Axis-aligned box. `pivot` = object origin (world/parent space); the box
    is still centred on `loc`."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    origin = Vector(pivot) if pivot else Vector(loc)
    bmesh.ops.translate(bm, vec=Vector(loc) - origin, verts=bm.verts)
    return _finish(bm, name, material, origin, rot, parent, bevel)


def cyl(name, radius, depth, loc, material, axis="Z", segs=8, radius2=None,
        rot=(0, 0, 0), parent=None, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=radius, radius2=radius if radius2 is None else radius2,
        depth=depth,
    )
    if axis == "Y":
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0),
                         matrix=Matrix.Rotation(math.radians(-90), 3, "X"))
    elif axis == "X":
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0),
                         matrix=Matrix.Rotation(math.radians(90), 3, "Y"))
    return _finish(bm, name, material, loc, rot, parent, bevel)


def sphere(name, radius, loc, material, subdiv=1, parent=None, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    return _finish(bm, name, material, loc, (0, 0, 0), parent, 0.0)


def wedge(name, size, loc, material, rot_z=0.0, parent=None):
    """Ramp: rises along +Y from 0 to size.z."""
    sx, sy, sz = size
    hx, hy = sx / 2, sy / 2
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in [
        (-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0),
        (-hx, hy, sz), (hx, hy, sz),
    ]]
    for f in [(0, 1, 2, 3), (3, 2, 5, 4), (0, 3, 4), (1, 5, 2), (0, 4, 5, 1)]:
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(bm, name, material, loc, (0, 0, rot_z), parent, 0.0)


def empty(name, loc, parent=None, size=0.3):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    e.location = loc
    bpy.context.scene.collection.objects.link(e)
    if parent:
        e.parent = parent
    return e


def export(path, objects=None):
    bpy.ops.object.select_all(action="DESELECT")
    objs = objects if objects is not None else list(bpy.context.scene.objects)
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_lights=False,
        export_cameras=False,
    )
    print("exported", path)


# --------------------------------------------------------------------------
# palette (low-poly cartoon)
# --------------------------------------------------------------------------

def palette():
    return dict(
        wall=mat("Wall", (0.42, 0.04, 0.05)),
        trim=mat("Trim", (0.85, 0.18, 0.14)),
        floor=mat("Floor", (0.80, 0.52, 0.32)),
        mound=mat("Mound", (0.62, 0.30, 0.18)),
        cream=mat("Cream", (0.93, 0.84, 0.68)),
        edge=mat("RedEdge", (0.75, 0.10, 0.08)),
        teal=mat("Teal", (0.10, 0.55, 0.55)),
        crate=mat("Crate", (0.72, 0.42, 0.16)),
        crate_dark=mat("CrateDark", (0.45, 0.24, 0.08)),
        metal=mat("Metal", (0.16, 0.16, 0.2), rough=0.5, metal=0.6),
        pillar=mat("Pillar", (0.30, 0.03, 0.04)),
        lamp=mat("Lamp", (1.0, 0.3, 0.2), emission=(1.0, 0.25, 0.15)),
        glow=mat("Glow", (1.0, 0.85, 0.5), emission=(1.0, 0.8, 0.4)),
    )


# --------------------------------------------------------------------------
# MAP - "Red Room" arena  (Blender: Z up, X = long axis)
# --------------------------------------------------------------------------

def build_map():
    reset_scene()
    P = palette()
    W, D, H = 84.0, 54.0, 24.0  # arena width (x), depth (y), wall height

    # floor + walls -------------------------------------------------------
    box("Floor-col", (W + 4, D + 4, 1), (0, 0, -0.5), P["floor"])
    box("WallN-col", (W + 4, 2, H), (0, D / 2 + 1, H / 2), P["wall"])
    box("WallS-col", (W + 4, 2, H), (0, -D / 2 - 1, H / 2), P["wall"])
    box("WallE-col", (2, D + 4, H), (W / 2 + 1, 0, H / 2), P["wall"])
    box("WallW-col", (2, D + 4, H), (-W / 2 - 1, 0, H / 2), P["wall"])
    box("Ceiling-colonly", (W + 4, D + 4, 1), (0, 0, H + 2), P["wall"])

    # decorative trim bands on walls
    for i, z in enumerate((6.0, 13.0, 20.0)):
        box(f"TrimN_{i}", (W, 0.4, 0.5), (0, D / 2 - 0.1, z), P["trim"])
        box(f"TrimS_{i}", (W, 0.4, 0.5), (0, -D / 2 + 0.1, z), P["trim"])
        box(f"TrimE_{i}", (0.4, D, 0.5), (W / 2 - 0.1, 0, z), P["trim"])
        box(f"TrimW_{i}", (0.4, D, 0.5), (-W / 2 + 0.1, 0, z), P["trim"])

    # corner pillars
    for i, (x, y) in enumerate([(-W / 2 + 2, -D / 2 + 2), (W / 2 - 2, -D / 2 + 2),
                                (-W / 2 + 2, D / 2 - 2), (W / 2 - 2, D / 2 - 2)]):
        cyl(f"CornerPillar_{i}-col", 1.6, H, (x, y, H / 2), P["pillar"], segs=8)

    # wall lamps + light markers
    lamp_id = 0
    for x in (-30, -10, 10, 30):
        for side in (1, -1):
            y = side * (D / 2 - 0.3)
            box(f"LampBox_{lamp_id}", (2.0, 0.4, 0.8), (x, y, 16.5), P["lamp"])
            empty(f"Lamp_{lamp_id:02d}", (x, y - side * 3, 15))
            lamp_id += 1
    for x in (-W / 2, W / 2):
        for y in (-12, 12):
            sx = 1 if x < 0 else -1
            box(f"LampBox_{lamp_id}", (0.4, 2.0, 0.8), (x + sx * 0.3, y, 16.5), P["lamp"])
            empty(f"Lamp_{lamp_id:02d}", (x + sx * 3, y, 15))
            lamp_id += 1

    # central tower -----------------------------------------------------
    box("TowerBase-col", (10, 10, 4), (0, 0, 2), P["cream"], bevel=0.15)
    box("TowerBaseEdge", (10.3, 10.3, 0.4), (0, 0, 4.05), P["edge"])
    wedge("TowerRampS-col", (4, 8, 4), (0, -9, 0), P["teal"])
    wedge("TowerRampN-col", (4, 8, 4), (0, 9, 0), P["teal"], rot_z=math.pi)
    for i, (x, y) in enumerate([(-4.5, -4.5), (4.5, -4.5), (-4.5, 4.5), (4.5, 4.5)]):
        cyl(f"TowerPillar_{i}-col", 0.6, 5, (x, y, 6.5), P["pillar"], segs=6)
    box("TowerMid-col", (13, 13, 0.6), (0, 0, 9.3), P["cream"], bevel=0.12)
    box("TowerMidEdge", (13.3, 13.3, 0.25), (0, 0, 9.0), P["edge"])
    for i, (x, y) in enumerate([(-3, -3), (3, -3), (-3, 3), (3, 3)]):
        cyl(f"TowerTopPillar_{i}-col", 0.45, 6, (x, y, 12.6), P["pillar"], segs=6)
    box("TowerTop-col", (8, 8, 0.6), (0, 0, 15.9), P["cream"], bevel=0.12)
    box("TowerTopEdge", (8.3, 8.3, 0.25), (0, 0, 15.6), P["edge"])
    # cover walls on the mid level
    box("TowerCover_0-col", (4, 0.6, 1.2), (0, -5.5, 10.2), P["edge"], bevel=0.08)
    box("TowerCover_1-col", (4, 0.6, 1.2), (0, 5.5, 10.2), P["edge"], bevel=0.08)
    box("TowerCover_2-col", (0.6, 4, 1.2), (-5.5, 0, 10.2), P["edge"], bevel=0.08)
    box("TowerCover_3-col", (0.6, 4, 1.2), (5.5, 0, 10.2), P["edge"], bevel=0.08)
    # beacon on top
    cyl("Beacon", 0.5, 1.6, (0, 0, 17.0), P["glow"], segs=6)

    # bridges from tower mid level to side platforms
    for s in (-1, 1):
        box(f"Bridge_{'E' if s > 0 else 'W'}-col", (12, 3, 0.4), (s * 12.5, 0, 9.3), P["teal"], bevel=0.05)
        box(f"BridgeRail_{'E' if s > 0 else 'W'}_0", (12, 0.15, 0.8), (s * 12.5, 1.45, 9.9), P["metal"])
        box(f"BridgeRail_{'E' if s > 0 else 'W'}_1", (12, 0.15, 0.8), (s * 12.5, -1.45, 9.9), P["metal"])
        box(f"SidePlat_{'E' if s > 0 else 'W'}-col", (6, 8, 0.6), (s * 21.5, 0, 9.3), P["cream"], bevel=0.1)
        cyl(f"SidePlatLeg_{'E' if s > 0 else 'W'}-col", 0.7, 9, (s * 21.5, 0, 4.5), P["pillar"], segs=6)

    # bases (spawn decks) on both ends --------------------------------
    for s, tag in ((-1, "W"), (1, "E")):
        bx = s * 34
        box(f"Base{tag}-col", (12, 30, 3), (bx, 0, 1.5), P["cream"], bevel=0.15)
        box(f"Base{tag}Edge", (12.3, 30.3, 0.35), (bx, 0, 3.05), P["edge"])
        wedge(f"Base{tag}RampN-col", (5, 7, 3), (bx, 18.5, 0), P["teal"], rot_z=math.pi)
        wedge(f"Base{tag}RampS-col", (5, 7, 3), (bx, -18.5, 0), P["teal"])
        wedge(f"Base{tag}RampC-col", (6, 6, 3), (bx - s * 9, 0, 0), P["teal"],
              rot_z=s * math.pi / 2)
        # cover blocks on the deck
        box(f"Base{tag}Cover_0-col", (1.0, 5, 1.6), (bx - s * 4, 7, 3.8), P["edge"], bevel=0.1)
        box(f"Base{tag}Cover_1-col", (1.0, 5, 1.6), (bx - s * 4, -7, 3.8), P["edge"], bevel=0.1)
        # upper balcony
        box(f"Base{tag}Balcony-col", (6, 18, 0.5), (bx + s * 3, 0, 12.0), P["cream"], bevel=0.08)
        for i, y in enumerate((-8, 8)):
            cyl(f"Base{tag}BalconyLeg_{i}-col", 0.5, 8.7, (bx + s * 3, y, 7.6), P["pillar"], segs=6)

    # floating platforms ---------------------------------------------------
    floats = [
        (-18, -15, 6), (18, 15, 6), (-18, 15, 7), (18, -15, 7),
        (0, -19, 12), (0, 19, 12),
        (-12, -8, 19), (12, 8, 19),
        (-28, -18, 15), (28, 18, 15),
    ]
    for i, (x, y, z) in enumerate(floats):
        box(f"Float_{i:02d}-col", (6, 5, 0.6), (x, y, z), P["teal"], bevel=0.1)
        box(f"FloatUnder_{i:02d}", (4.5, 3.5, 0.5), (x, y, z - 0.5), P["metal"])
        box(f"FloatGlow_{i:02d}", (1.2, 1.2, 0.2), (x, y, z - 0.85), P["glow"])

    # mounds (low hills) ---------------------------------------------------
    mounds = [(-20, 2, 4.5), (20, -2, 4.5), (-8, -16, 3.5), (8, 16, 3.5), (-26, 18, 3), (26, -18, 3)]
    for i, (x, y, r) in enumerate(mounds):
        cyl(f"Mound_{i}-col", r, 1.6, (x, y, 0.5), P["mound"], segs=8, radius2=r * 0.55)

    # crates ----------------------------------------------------------------
    crate_spots = [
        (-12, 4), (12, -4), (-15, -6), (15, 6), (-6, 14), (6, -14),
        (-26, -6), (26, 6), (-24, 10), (24, -10), (-4, 22), (4, -22),
        (-36, 20), (36, -20), (-36, -21), (36, 21),
    ]
    ci = 0
    for (x, y) in crate_spots:
        stack = random.choice((1, 1, 2, 3))
        for k in range(stack):
            s = random.choice((1.6, 1.8, 2.0))
            ox, oy = random.uniform(-0.25, 0.25), random.uniform(-0.25, 0.25)
            z = k * 1.85 + s / 2
            m = P["crate"] if (ci % 3) else P["crate_dark"]
            box(f"Crate_{ci:02d}-col", (s, s, s), (x + ox, y + oy, z), m,
                rot=(0, 0, random.uniform(-0.3, 0.3)), bevel=0.12)
            ci += 1
        if stack == 1:  # side-by-side pair for low cover
            box(f"Crate_{ci:02d}-col", (1.5, 1.5, 1.5), (x + 1.8, y, 0.75), P["crate"],
                rot=(0, 0, random.uniform(-0.3, 0.3)), bevel=0.12)
            ci += 1

    # barrels
    for i, (x, y) in enumerate([(-10, -20), (10, 20), (-30, 0), (30, 0), (-2, 6), (2, -6)]):
        cyl(f"Barrel_{i}-col", 0.6, 1.4, (x, y, 0.7), P["edge"], segs=8)
        cyl(f"BarrelBand_{i}", 0.63, 0.15, (x, y, 1.0), P["metal"], segs=8)

    # pipes along the long walls (decor)
    for s in (-1, 1):
        cyl(f"Pipe_{s}", 0.45, W - 4, (0, s * (D / 2 - 0.6), 22), P["metal"], axis="X", segs=8)

    # gameplay markers -----------------------------------------------------
    spawns = [
        (-34, -8, 3.5), (-34, 8, 3.5), (34, -8, 3.5), (34, 8, 3.5),
        (-24, -22, 0.5), (24, 22, 0.5), (-24, 22, 0.5), (24, -22, 0.5),
        (0, -14, 0.5), (0, 14, 0.5), (-21.5, 0, 10), (21.5, 0, 10),
    ]
    for i, p in enumerate(spawns):
        empty(f"Spawn_{i:02d}", p)

    ways = [
        (0, 0, 10), (0, 0, 16.5), (-12.5, 0, 10), (12.5, 0, 10), (-21.5, 0, 10), (21.5, 0, 10),
        (-34, 0, 3.5), (34, 0, 3.5), (-31, 0, 12.5), (31, 0, 12.5),
        (-18, -15, 6.5), (18, 15, 6.5), (-18, 15, 7.5), (18, -15, 7.5),
        (0, -19, 12.5), (0, 19, 12.5), (-12, -8, 19.5), (12, 8, 19.5),
        (-28, -18, 15.5), (28, 18, 15.5),
        (-20, -10, 0.5), (20, 10, 0.5), (-10, 20, 0.5), (10, -20, 0.5),
        (-30, 22, 0.5), (30, -22, 0.5), (0, -10, 0.5), (0, 10, 0.5),
    ]
    for i, p in enumerate(ways):
        empty(f"Way_{i:02d}", p)

    picks = [
        ("health", (0, 0, 16.6)), ("health", (-34, 0, 3.6)), ("health", (34, 0, 3.6)),
        ("health", (-18, -15, 6.7)), ("health", (18, 15, 6.7)),
        ("ammo", (-12.5, 0, 9.9)), ("ammo", (12.5, 0, 9.9)), ("ammo", (0, -19, 12.7)),
        ("ammo", (0, 19, 12.7)), ("ammo", (-20, 10, 0.3)), ("ammo", (20, -10, 0.3)),
        ("grenade", (-12, -8, 19.7)), ("grenade", (12, 8, 19.7)),
        ("grenade", (-28, -18, 15.7)), ("grenade", (28, 18, 15.7)),
        ("w_shotgun", (0, 0, 10.0)), ("w_sniper", (0, 0, 16.6 + 0.0)),
        ("w_smg", (-31, 0, 12.6)), ("w_lmg", (31, 0, 12.6)),
        ("w_shotgun", (-24, 10, 0.3)), ("w_smg", (24, -10, 0.3)), ("w_rifle", (-12.5, 0, 9.9)),
        ("scope2", (-18, 15, 7.7)), ("scope2", (18, -15, 7.7)),
        ("scope3", (0, -19, 12.7)), ("scope3", (0, 19, 12.7)),
        ("scope6", (-28, -18, 15.7)), ("scope6", (28, 18, 15.7)),
        ("medkit", (0, 0, 10.0 + 0.0)), ("energy", (-20, -10, 0.3)), ("energy", (20, 10, 0.3)),
        ("armor", (-34, 8, 3.6)), ("armor", (34, -8, 3.6)),
    ]
    # don't stack two pickups on the same spot
    seen = {}
    for i, (kind, pos) in enumerate(picks):
        key = (round(pos[0]), round(pos[1]), round(pos[2]))
        n = seen.get(key, 0)
        seen[key] = n + 1
        if n:
            picks[i] = (kind, (pos[0] + 1.6 * n, pos[1] + 1.2 * n, pos[2]))
    counts = {}
    for kind, p in picks:
        counts[kind] = counts.get(kind, 0) + 1
        empty(f"Pick_{kind}_{counts[kind]:02d}", p)

    export(os.path.join(OUT, "map.glb"))
    render_preview()


def render_preview():
    """Render an overview image of the arena (Cycles, CPU)."""
    scn = bpy.context.scene
    # hide the invisible ceiling for the picture
    ceiling = bpy.data.objects.get("Ceiling-colonly")
    if ceiling:
        ceiling.hide_render = True
    for o in scn.objects:  # cut away the near (south) wall so we can look inside
        if o.name in ("WallS-col", "Pipe_-1") or o.name.startswith("TrimS_"):
            o.hide_render = True

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 22
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    scn.collection.objects.link(cam)
    cam.location = (0, -62, 40)
    direction = Vector((0, 0, 4)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scn.camera = cam

    sun_data = bpy.data.lights.new("Sun", "SUN")
    sun_data.energy = 3.5
    sun = bpy.data.objects.new("Sun", sun_data)
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(30))
    scn.collection.objects.link(sun)
    for o in list(scn.objects):
        if o.name.startswith("Lamp_"):
            ld = bpy.data.lights.new("L" + o.name, "POINT")
            ld.energy = 2500
            ld.color = (1.0, 0.35, 0.25)
            lo = bpy.data.objects.new("L" + o.name, ld)
            lo.location = o.location
            scn.collection.objects.link(lo)

    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.35, 0.18, 0.16, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
    scn.world = world

    scn.render.engine = "CYCLES"
    scn.cycles.device = "CPU"
    scn.cycles.samples = 24
    scn.cycles.use_denoising = True
    scn.render.resolution_x = 1280
    scn.render.resolution_y = 720
    scn.view_settings.view_transform = "Standard"
    scn.render.filepath = os.path.join(PREVIEW, "map_preview.png")
    bpy.ops.render.render(write_still=True)
    print("preview", scn.render.filepath)


# --------------------------------------------------------------------------
# CHARACTER - cartoon jetpack soldier (faces +Y in Blender = -Z in Godot)
# --------------------------------------------------------------------------

def build_character():
    reset_scene()
    team = mat("TeamColor", (0.85, 0.12, 0.1))
    skin = mat("Skin", (0.95, 0.72, 0.55))
    dark = mat("Dark", (0.12, 0.12, 0.14))
    boots = mat("Boots", (0.2, 0.15, 0.12))
    metal = mat("PackMetal", (0.55, 0.57, 0.62), rough=0.4, metal=0.5)
    visor = mat("Visor", (0.6, 0.95, 1.0), emission=(0.4, 0.9, 1.0))
    flame = mat("Flame", (1.0, 0.55, 0.1), emission=(1.0, 0.5, 0.05))

    root = empty("Character", (0, 0, 0))

    # legs: pivot at the hip so Godot can swing them
    for side, x in (("L", -0.16), ("R", 0.16)):
        leg = box(f"Leg{side}", (0.24, 0.26, 0.78), (x, 0, 0.47), dark,
                  parent=root, pivot=(x, 0, 0.86), bevel=0.03)
        box(f"Boot{side}", (0.28, 0.38, 0.16), (x, 0.05, 0.08), boots,
            parent=leg, pivot=(x, 0, 0.86))
        # boot is a child of the leg: re-base its location
        leg.children[-1].location = (0, 0, 0)

    body = box("Body", (0.62, 0.4, 0.66), (0, 0, 1.18), team, parent=root, bevel=0.05)
    box("Belt", (0.64, 0.42, 0.1), (0, 0, 0.9), dark, parent=root)
    box("Chest", (0.4, 0.06, 0.3), (0, 0.21, 1.25), dark, parent=root, bevel=0.02)
    sphere("Head", 0.27, (0, 0, 1.72), skin, subdiv=1, parent=root)
    box("Helmet", (0.62, 0.62, 0.26), (0, -0.02, 1.9), team, parent=root, bevel=0.06)
    box("Visor", (0.46, 0.08, 0.13), (0, 0.26, 1.74), visor, parent=root, bevel=0.02)

    # arms: pivot at the shoulder; Godot rotates them to aim
    for side, x in (("L", -0.41), ("R", 0.41)):
        arm = box(f"Arm{side}", (0.18, 0.18, 0.58), (x, 0, 1.22), team,
                  parent=root, pivot=(x, 0, 1.46), bevel=0.03)
        sphere(f"Hand{side}", 0.1, (0, 0, -0.62), skin, subdiv=1, parent=arm)

    # jetpack
    for i, x in enumerate((0.14, -0.14)):
        cyl(f"Tank_{i}", 0.13, 0.62, (x, -0.33, 1.2), metal, segs=8, parent=root)
        cyl(f"Nozzle_{i}", 0.09, 0.14, (x, -0.33, 0.84), dark, segs=8, radius2=0.12, parent=root)
    box("PackTop", (0.5, 0.2, 0.12), (0, -0.33, 1.52), dark, parent=root)
    flame_root = empty("Flame", (0, -0.33, 0.76), parent=root)
    for i, x in enumerate((0.14, -0.14)):
        cyl(f"FlameCone_{i}", 0.1, 0.5, (x, 0, -0.25), flame, segs=6, radius2=0.0,
            rot=(math.pi, 0, 0), parent=flame_root)

    # gun mount in the right hand (Godot parents the weapon here)
    empty("GunMount", (0.22, 0.42, 1.18), parent=root)
    empty("NameTag", (0, 0, 2.35), parent=root)

    export(os.path.join(OUT, "character.glb"))


# --------------------------------------------------------------------------
# WEAPONS & PICKUPS (point along +Y, origin at the grip)
# --------------------------------------------------------------------------

def build_weapons():
    def gun(name, fn, mount):
        reset_scene()
        _mats.clear()
        root = empty(name, (0, 0, 0))
        muzzle = fn(root)
        empty("Muzzle", muzzle, parent=root)
        empty("ScopeMount", mount, parent=root)
        export(os.path.join(OUT, f"{name.lower()}.glb"))

    def pistol(r):
        g = mat("GunDark", (0.15, 0.15, 0.17), rough=0.5, metal=0.4)
        a = mat("GunAccent", (0.9, 0.7, 0.2))
        box("Slide", (0.08, 0.32, 0.1), (0, 0.1, 0.07), g, parent=r, bevel=0.015)
        box("Grip", (0.07, 0.09, 0.16), (0, -0.02, -0.04), a, parent=r, bevel=0.015,
            rot=(math.radians(-12), 0, 0))
        return (0, 0.27, 0.08)

    def rifle(r):
        g = mat("GunDark", (0.15, 0.15, 0.17), rough=0.5, metal=0.4)
        a = mat("GunAccent", (0.25, 0.45, 0.2))
        box("Receiver", (0.09, 0.5, 0.14), (0, 0.12, 0.06), g, parent=r, bevel=0.02)
        cyl("Barrel", 0.025, 0.4, (0, 0.55, 0.08), g, axis="Y", segs=6, parent=r)
        box("Handguard", (0.1, 0.28, 0.1), (0, 0.42, 0.06), a, parent=r, bevel=0.02)
        box("Stock", (0.08, 0.26, 0.14), (0, -0.25, 0.03), a, parent=r, bevel=0.02)
        box("Mag", (0.06, 0.09, 0.2), (0, 0.18, -0.1), g, parent=r,
            rot=(math.radians(15), 0, 0))
        box("Grip", (0.06, 0.08, 0.14), (0, 0.0, -0.06), g, parent=r)
        box("Sight", (0.04, 0.1, 0.05), (0, 0.15, 0.16), g, parent=r)
        return (0, 0.76, 0.08)

    def shotgun(r):
        g = mat("GunDark", (0.15, 0.15, 0.17), rough=0.5, metal=0.4)
        w = mat("Wood", (0.55, 0.3, 0.12))
        cyl("Barrel", 0.045, 0.7, (0, 0.38, 0.1), g, axis="Y", segs=8, parent=r)
        cyl("Tube", 0.035, 0.55, (0, 0.33, 0.02), g, axis="Y", segs=8, parent=r)
        box("Pump", (0.1, 0.18, 0.09), (0, 0.38, 0.03), w, parent=r, bevel=0.02)
        box("Receiver", (0.1, 0.22, 0.14), (0, 0.0, 0.06), g, parent=r, bevel=0.02)
        box("Stock", (0.08, 0.32, 0.15), (0, -0.25, 0.02), w, parent=r, bevel=0.02)
        return (0, 0.74, 0.1)

    def smg(r):
        g = mat("GunDark", (0.15, 0.15, 0.17), rough=0.5, metal=0.4)
        a = mat("GunAccent", (0.2, 0.3, 0.55))
        box("Body", (0.09, 0.36, 0.13), (0, 0.08, 0.05), g, parent=r, bevel=0.02)
        cyl("Barrel", 0.022, 0.18, (0, 0.33, 0.07), g, axis="Y", segs=6, parent=r)
        box("Grip", (0.06, 0.07, 0.14), (0, 0.0, -0.06), a, parent=r, bevel=0.01)
        box("Mag", (0.05, 0.06, 0.24), (0, 0.14, -0.11), g, parent=r)
        box("Stock", (0.04, 0.2, 0.06), (0, -0.2, 0.06), a, parent=r)
        return (0, 0.43, 0.07)

    def sniper(r):
        g = mat("GunDark", (0.14, 0.14, 0.16), rough=0.5, metal=0.4)
        a = mat("GunAccent", (0.45, 0.38, 0.22))
        box("Body", (0.09, 0.55, 0.13), (0, 0.1, 0.05), a, parent=r, bevel=0.02)
        cyl("Barrel", 0.024, 0.75, (0, 0.72, 0.08), g, axis="Y", segs=8, parent=r)
        cyl("MuzzleBrake", 0.04, 0.09, (0, 1.1, 0.08), g, axis="Y", segs=8, parent=r)
        box("Stock", (0.08, 0.34, 0.16), (0, -0.33, 0.02), a, parent=r, bevel=0.02)
        box("Grip", (0.06, 0.08, 0.14), (0, -0.04, -0.06), g, parent=r)
        box("Mag", (0.06, 0.1, 0.1), (0, 0.12, -0.06), g, parent=r)
        box("Bolt", (0.12, 0.03, 0.03), (0.06, 0.02, 0.1), g, parent=r)
        return (0, 1.16, 0.08)

    def lmg(r):
        g = mat("GunDark", (0.15, 0.15, 0.17), rough=0.5, metal=0.4)
        a = mat("GunAccent", (0.35, 0.33, 0.2))
        box("Receiver", (0.12, 0.6, 0.16), (0, 0.12, 0.06), g, parent=r, bevel=0.02)
        cyl("Barrel", 0.03, 0.55, (0, 0.68, 0.08), g, axis="Y", segs=8, parent=r)
        cyl("Drum", 0.13, 0.1, (0, 0.18, -0.12), a, axis="X", segs=10, parent=r)
        box("Stock", (0.09, 0.3, 0.15), (0, -0.3, 0.03), a, parent=r, bevel=0.02)
        box("Grip", (0.06, 0.08, 0.14), (0, -0.02, -0.06), g, parent=r)
        box("BipodL", (0.02, 0.02, 0.25), (0.05, 0.75, -0.05), g, parent=r, rot=(0.3, 0.3, 0))
        box("BipodR", (0.02, 0.02, 0.25), (-0.05, 0.75, -0.05), g, parent=r, rot=(0.3, -0.3, 0))
        return (0, 0.97, 0.08)

    gun("Pistol", pistol, (0, 0.1, 0.12))
    gun("Rifle", rifle, (0, 0.12, 0.13))
    gun("Shotgun", shotgun, (0, 0.05, 0.13))
    gun("SMG", smg, (0, 0.08, 0.115))
    gun("Sniper", sniper, (0, 0.12, 0.115))
    gun("LMG", lmg, (0, 0.12, 0.14))

    # scopes (attached to guns and used as pickups); length/size grows with zoom
    for zoom, (ln, rad, lens) in {2: (0.12, 0.028, (0.3, 1.0, 0.4)), 3: (0.18, 0.032, (1.0, 0.7, 0.2)),
                                  6: (0.3, 0.04, (1.0, 0.25, 0.25))}.items():
        reset_scene()
        _mats.clear()
        dk = mat("ScopeDark", (0.08, 0.08, 0.1), rough=0.4, metal=0.5)
        ln_m = mat("Lens", lens, emission=lens)
        root = empty(f"Scope{zoom}x", (0, 0, 0))
        cyl("Tube", rad, ln, (0, 0, rad + 0.02), dk, axis="Y", segs=10, parent=root)
        cyl("Front", rad * 1.35, 0.05, (0, ln / 2, rad + 0.02), dk, axis="Y", segs=10, parent=root)
        cyl("Back", rad * 1.2, 0.04, (0, -ln / 2, rad + 0.02), dk, axis="Y", segs=10, parent=root)
        cyl("LensF", rad * 1.2, 0.01, (0, ln / 2 + 0.026, rad + 0.02), ln_m, axis="Y", segs=10, parent=root)
        box("Mount", (0.03, ln * 0.6, 0.03), (0, 0, 0.012), dk, parent=root)
        export(os.path.join(OUT, f"scope_{zoom}x.glb"))

    # grenade (thrown + held)
    reset_scene()
    _mats.clear()
    gm = mat("GrenadeGreen", (0.25, 0.45, 0.18))
    dk = mat("GrenadeDark", (0.15, 0.15, 0.15))
    r = empty("Grenade", (0, 0, 0))
    sphere("Shell", 0.13, (0, 0, 0), gm, subdiv=1, parent=r, scale=(1, 1, 1.15))
    cyl("Cap", 0.05, 0.08, (0, 0, 0.16), dk, segs=6, parent=r)
    box("Lever", (0.03, 0.04, 0.14), (0.06, 0, 0.12), dk, parent=r)
    export(os.path.join(OUT, "grenade.glb"))

    # pickups
    def pickup(name, fn):
        reset_scene()
        _mats.clear()
        root = empty(name, (0, 0, 0))
        fn(root)
        export(os.path.join(OUT, f"pickup_{name.lower()}.glb"))

    def health(r):
        w = mat("White", (0.95, 0.95, 0.95))
        red = mat("Cross", (0.9, 0.1, 0.1), emission=(0.9, 0.05, 0.05))
        box("Case", (0.7, 0.45, 0.5), (0, 0, 0.25), w, parent=r, bevel=0.06)
        box("CrossA", (0.36, 0.47, 0.1), (0, 0, 0.25), red, parent=r)
        box("CrossB", (0.1, 0.47, 0.36), (0, 0, 0.25), red, parent=r)
        box("CrossC", (0.36, 0.1, 0.1), (0, 0, 0.51), red, parent=r)
        box("CrossD", (0.1, 0.36, 0.1), (0, 0, 0.51), red, parent=r)

    def ammo(r):
        o = mat("Olive", (0.3, 0.36, 0.16))
        y = mat("Stripe", (1.0, 0.8, 0.1), emission=(0.6, 0.45, 0.0))
        box("Box", (0.8, 0.45, 0.4), (0, 0, 0.2), o, parent=r, bevel=0.04)
        box("Stripe", (0.82, 0.47, 0.08), (0, 0, 0.25), y, parent=r)
        box("Lid", (0.84, 0.49, 0.06), (0, 0, 0.42), o, parent=r)

    def grenades(r):
        b = mat("Base", (0.2, 0.2, 0.22))
        gm2 = mat("GrenadeGreen", (0.25, 0.45, 0.18), emission=(0.08, 0.2, 0.04))
        box("Tray", (0.7, 0.5, 0.1), (0, 0, 0.05), b, parent=r, bevel=0.03)
        for i, (x, y) in enumerate([(-0.16, -0.1), (0.16, -0.1), (0, 0.12)]):
            sphere(f"G{i}", 0.13, (x, y, 0.25), gm2, subdiv=1, parent=r, scale=(1, 1, 1.15))

    def shotgun_pick(r):
        g = mat("GunDark", (0.15, 0.15, 0.17))
        w = mat("Wood", (0.55, 0.3, 0.12), emission=(0.25, 0.12, 0.03))
        cyl("Barrel", 0.06, 0.9, (0, 0.2, 0.2), g, axis="Y", segs=8, parent=r)
        box("Pump", (0.13, 0.24, 0.12), (0, 0.25, 0.1), w, parent=r, bevel=0.02)
        box("Stock", (0.11, 0.42, 0.2), (0, -0.4, 0.15), w, parent=r, bevel=0.03)

    def medkit(r):
        w = mat("White", (0.95, 0.95, 0.95))
        red = mat("Cross", (0.9, 0.1, 0.1), emission=(0.9, 0.05, 0.05))
        gold = mat("Gold", (1.0, 0.75, 0.2), emission=(0.6, 0.4, 0.05))
        box("Bag", (0.9, 0.5, 0.6), (0, 0, 0.3), red, parent=r, bevel=0.1)
        box("CrossA", (0.4, 0.52, 0.12), (0, 0, 0.35), w, parent=r)
        box("CrossB", (0.12, 0.52, 0.4), (0, 0, 0.35), w, parent=r)
        box("Handle", (0.4, 0.08, 0.1), (0, 0, 0.66), gold, parent=r)

    def energy(r):
        can = mat("Can", (0.1, 0.5, 0.95), emission=(0.05, 0.25, 0.6))
        y = mat("Bolt", (1.0, 0.9, 0.1), emission=(1.0, 0.8, 0.0))
        cyl("Can", 0.16, 0.5, (0, 0, 0.25), can, segs=12, parent=r)
        cyl("Top", 0.13, 0.04, (0, 0, 0.52), mat("Silver", (0.8, 0.8, 0.85), metal=0.8), segs=12, parent=r)
        box("BoltA", (0.06, 0.34, 0.08), (0.0, -0.16, 0.3), y, parent=r, rot=(0, 0.5, 0))
        box("BoltB", (0.06, 0.34, 0.08), (0.0, -0.16, 0.18), y, parent=r, rot=(0, -0.5, 0))

    def armor(r):
        v = mat("Vest", (0.2, 0.3, 0.45), emission=(0.03, 0.06, 0.12))
        s2 = mat("Plate", (0.5, 0.55, 0.6), metal=0.5)
        box("Front", (0.6, 0.18, 0.7), (0, 0.05, 0.4), v, parent=r, bevel=0.06)
        box("PlateF", (0.4, 0.05, 0.4), (0, 0.16, 0.45), s2, parent=r, bevel=0.03)
        box("StrapL", (0.12, 0.3, 0.1), (-0.2, 0, 0.78), v, parent=r)
        box("StrapR", (0.12, 0.3, 0.1), (0.2, 0, 0.78), v, parent=r)

    pickup("Medkit", medkit)
    pickup("Energy", energy)
    pickup("Armor", armor)
    pickup("Health", health)
    pickup("Ammo", ammo)
    pickup("Grenade", grenades)
    pickup("Shotgun", shotgun_pick)


if __name__ == "__main__":
    build_character()
    build_weapons()
    build_map()
    print("RED ROOM assets done ->", OUT)
