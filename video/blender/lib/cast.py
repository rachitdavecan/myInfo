"""The cast: Shiva, Parvati, boy Ganesha, Ganesha (elephant head), ganas, Kamadeva, Rati."""
import bpy, math
from mathutils import Vector, Matrix
import characters as C


def _head_metrics(ch):
    """Top-of-head z, forehead point, neck point (world)."""
    body = ch["body"]
    gi = body.vertex_groups["head"].index
    mw = body.matrix_world
    hv = []
    for v in body.data.vertices:
        for g in v.groups:
            if g.group == gi and g.weight > 0.8:
                hv.append(mw @ v.co)
    top = max(p.z for p in hv)
    zf = top - 0.055
    band = [p for p in hv if abs(p.z - zf) < 0.012 and abs(p.x) < 0.015]
    fore = min(band, key=lambda p: p.y) if band else Vector((0, -0.1, zf))
    return top, fore


def ring_on_bone(ch, bone, t, radius, minor, m, name):
    rig = ch["rig"]
    b = rig.data.bones[bone]
    h = rig.matrix_world @ b.head_local
    tl = rig.matrix_world @ b.tail_local
    p = h.lerp(tl, t)
    ob = C.prim("torus", name, major_radius=radius, minor_radius=minor, major_segments=32, minor_segments=8,
                location=p)
    d = (tl - h).normalized()
    ob.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler()
    ob.data.materials.append(m)
    bpy.context.view_layer.update()
    C.parent_keep(ob, rig, bone)
    ch["parts"].append(ob)
    return ob


def _bone_z(ch, bone, end="head"):
    rig = ch["rig"]
    b = rig.data.bones[bone]
    return (rig.matrix_world @ (b.head_local if end == "head" else b.tail_local)).z


def shiva(x=0.0, y=0.0, with_trishul=True):
    ch = C.human("Shiva", {"gender": 1.0, "age": 0.42, "muscle": 1.0, "weight": 0.68, "proportions": 0.85,
                           "height": 0.78, "race": {"asian": 0.75, "caucasian": 0.1, "african": 0.15}},
                 skin="young_asian_male", hair="long01", brows="eyebrow001", tint=(0.16, 0.36, 0.85),
                 tint_strength=0.78)
    knee = _bone_z(ch, "calf_l")
    C.helper_garment_z(ch, "helper-skirt", "TigerSkin", C.mat_tiger(), zmin=knee + 0.14, push=0.012)
    top, fore = _head_metrics(ch)
    rig = ch["rig"]
    # jata bun on the crown
    j = C.jata(ch, "Shiva_Jata")
    j.location = (fore.x, fore.y + 0.09, top - 0.035)
    bpy.context.view_layer.update(); C.parent_keep(j, rig, "head"); ch["parts"].append(j)
    moon = C.crescent("Shiva_Moon")
    moon.location = (fore.x + 0.07, fore.y + 0.06, top + 0.02); moon.rotation_euler = (math.radians(80), 0, 0.4)
    bpy.context.view_layer.update(); C.parent_keep(moon, rig, "head"); ch["parts"].append(moon)
    # third eye + tripundra (three ash stripes)
    ash = C.mat("Vibhuti", (0.85, 0.85, 0.82), 0.9)
    for k in range(3):
        s = C.prim("cyl", "Shiva_ash", vertices=8, radius=0.0022, depth=0.075,
                   location=(fore.x, fore.y - 0.003, fore.z - 0.004 - k * 0.008), rotation=(0, math.pi / 2, 0))
        s.data.materials.append(ash)
        bpy.context.view_layer.update(); C.parent_keep(s, rig, "head"); ch["parts"].append(s)
    te = C.prim("sphere", "Shiva_ThirdEye", segments=16, ring_count=8, radius=0.006,
                location=(fore.x, fore.y - 0.004, fore.z + 0.012))
    te.scale = (0.55, 0.3, 1.4)
    te.data.materials.append(C.mat("ThirdEye", (0.6, 0.05, 0.02), 0.3, emit=(1.0, 0.35, 0.05), emit_str=0.0))
    bpy.context.view_layer.update(); C.parent_keep(te, rig, "head"); ch["parts"].append(te)
    ch["props"]["third_eye"] = te
    # snake and rudraksha around the neck
    nk = rig.matrix_world @ rig.data.bones["neck_01"].head_local
    sn = C.snake("Shiva_Vasuki", radius=0.085, thick=0.014)
    sn.location = (nk.x, nk.y + 0.005, nk.z - 0.01)
    bpy.context.view_layer.update(); C.parent_keep(sn, rig, "spine_03"); ch["parts"].append(sn)
    ml = C.rudraksha_mala("Shiva_Mala", radius=0.105)
    ml.location = (nk.x, nk.y + 0.01, nk.z - 0.06)
    bpy.context.view_layer.update(); C.parent_keep(ml, rig, "spine_03"); ch["parts"].append(ml)
    rud = C.mat("Rudraksha", (0.28, 0.1, 0.04), 0.55)
    for side in ("l", "r"):
        ring_on_bone(ch, f"upperarm_{side}", 0.25, 0.058, 0.007, rud, f"Shiva_armlet_{side}")
        ring_on_bone(ch, f"lowerarm_{side}", 0.9, 0.04, 0.006, rud, f"Shiva_wrist_{side}")
    if with_trishul:
        t = C.trishul("Shiva_Trishul")
        ch["props"]["trishul"] = t
    _place(ch, x, y)
    return ch


def parvati(x=0.0, y=0.0):
    ch = C.human("Parvati", {"gender": 0.0, "age": 0.38, "muscle": 0.45, "weight": 0.45, "proportions": 0.9,
                             "height": 0.5, "cupsize": 0.55, "race": {"asian": 0.85, "caucasian": 0.1, "african": 0.05}},
                 skin="young_asian_female", hair="long01", brows="eyebrow010", lashes="eyelashes02",
                 tint=(1.0, 0.72, 0.45), tint_strength=0.12)
    ankle = _bone_z(ch, "foot_l")
    hip = _bone_z(ch, "pelvis")
    red = C.mat_silk("SareeRed", (0.22, 0.0, 0.012), border_z=[(ankle + 0.02, ankle + 0.09)])
    sk = C.helper_garment_z(ch, "helper-skirt", "Saree", red, push=0.01)
    blouse = C.mat_silk("Blouse", (0.45, 0.2, 0.0), border_z=None)
    chest = _bone_z(ch, "spine_02")
    under_bust = _bone_z(ch, "spine_03") - 0.06
    C.wrap(ch, "Blouse", ["spine_03", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r", "spine_02", "neck_01"],
           blouse, zmin=under_bust, zmax=_bone_z(ch, "neck_01") - 0.02, thresh=0.5, push=0.004)
    # pallu: diagonal sash from left shoulder down to right hip, over blouse
    body = ch["body"]
    zs = _bone_z(ch, "clavicle_l")
    zc = hip + 0.24
    def keep(co, g):
        if g.get("body", 0) < 0.5:
            return False
        if sum(g.get(b, 0) for b in ("upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "neck_01", "head")) > 0.3:
            return False
        if co.z < hip - 0.02 or co.z > zs + 0.06:
            return False
        return abs((co.z - zc) - 1.3 * co.x) < 0.075
    C._copy_region(ch, "Pallu", keep, push=0.014, solidify=0.004, mat_=red)
    gold = C.mat_gold()
    nk = ch["rig"].matrix_world @ ch["rig"].data.bones["neck_01"].head_local
    for k, (r, dz) in enumerate([(0.075, -0.02), (0.09, -0.05)]):
        n = C.prim("torus", f"Parvati_hara{k}", major_radius=r, minor_radius=0.004 + 0.002 * k,
                   location=(nk.x, nk.y + 0.005, nk.z + dz))
        n.scale = (1, 0.85, 1); n.rotation_euler = (math.radians(-12), 0, 0); n.data.materials.append(gold)
        bpy.context.view_layer.update(); C.parent_keep(n, ch["rig"], "spine_03"); ch["parts"].append(n)
    for side in ("l", "r"):
        for k in range(4):
            ring_on_bone(ch, f"lowerarm_{side}", 0.86 + 0.03 * k, 0.034, 0.0035,
                         gold if k % 2 == 0 else C.mat("GlassRed", (0.6, 0.01, 0.02), 0.05, coat=1.0),
                         f"Parvati_bangle_{side}{k}")
    top, fore = _head_metrics(ch)
    bi = C.prim("cyl", "Parvati_bindi", vertices=16, radius=0.0045, depth=0.002,
                location=(fore.x, fore.y - 0.002, fore.z - 0.012), rotation=(math.pi / 2, 0, 0))
    bi.data.materials.append(C.mat("Kumkum", (0.7, 0.02, 0.01), 0.6))
    bpy.context.view_layer.update(); C.parent_keep(bi, ch["rig"], "head"); ch["parts"].append(bi)
    _place(ch, x, y)
    return ch


def ganesha_boy(x=0.0, y=0.0, name="Bal_Ganesha"):
    ch = C.human(name, {"gender": 1.0, "age": 0.17, "muscle": 0.45, "weight": 0.85, "proportions": 0.6,
                        "height": 0.55, "race": {"asian": 0.85, "caucasian": 0.05, "african": 0.1}},
                 skin="young_asian_male", hair="short02", brows="eyebrow002",
                 tint=(1.0, 0.62, 0.22), tint_strength=0.28)
    saff = C.mat_silk("Saffron", (0.85, 0.32, 0.02), border_z=None)
    C.helper_garment_z(ch, "helper-skirt", "Dhoti", saff, zmin=_bone_z(ch, "foot_l") + 0.12, push=0.01)
    gold = C.mat_gold()
    nk = ch["rig"].matrix_world @ ch["rig"].data.bones["neck_01"].head_local
    n = C.prim("torus", name + "_hara", major_radius=0.07, minor_radius=0.006, location=(nk.x, nk.y, nk.z - 0.03))
    n.scale = (1, 0.85, 1); n.data.materials.append(gold)
    bpy.context.view_layer.update(); C.parent_keep(n, ch["rig"], "spine_03"); ch["parts"].append(n)
    for side in ("l", "r"):
        ring_on_bone(ch, f"upperarm_{side}", 0.3, 0.05, 0.006, gold, f"{name}_armlet_{side}")
        ring_on_bone(ch, f"lowerarm_{side}", 0.9, 0.035, 0.005, gold, f"{name}_kada_{side}")
    ch["props"]["staff"] = C.staff(name + "_Danda", 1.45)
    _place(ch, x, y)
    return ch


def ganesha(x=0.0, y=0.0, name="Ganesha"):
    ch = C.human(name, {"gender": 1.0, "age": 0.2, "muscle": 0.4, "weight": 1.0, "proportions": 0.5,
                        "height": 0.6, "race": {"asian": 0.85, "caucasian": 0.05, "african": 0.1}},
                 skin="young_asian_male", hair=None, brows=None, lashes=None,
                 tint=(0.95, 0.55, 0.45), tint_strength=0.4)
    C.hide_head(ch)
    C.elephant_head(ch, name + "_Head", scale=0.95)
    yel = C.mat_silk("YellowSilk", (0.9, 0.55, 0.02))
    C.helper_garment_z(ch, "helper-skirt", "Dhoti", yel, zmin=_bone_z(ch, "foot_l") + 0.12, push=0.012)
    gold = C.mat_gold()
    nk = ch["rig"].matrix_world @ ch["rig"].data.bones["neck_01"].head_local
    for k, r in enumerate((0.09, 0.11)):
        n = C.prim("torus", f"{name}_hara{k}", major_radius=r, minor_radius=0.007, location=(nk.x, nk.y, nk.z - 0.02 - 0.03 * k))
        n.scale = (1, 0.85, 1); n.data.materials.append(gold)
        bpy.context.view_layer.update(); C.parent_keep(n, ch["rig"], "spine_03"); ch["parts"].append(n)
    for side in ("l", "r"):
        ring_on_bone(ch, f"upperarm_{side}", 0.3, 0.055, 0.007, gold, f"{name}_armlet_{side}")
        ring_on_bone(ch, f"lowerarm_{side}", 0.9, 0.04, 0.006, gold, f"{name}_kada_{side}")
    _place(ch, x, y)
    return ch


def gana(i, x=0.0, y=0.0):
    """Shiva's wild attendants: ash-smeared, dark, matted hair, spears."""
    import random
    rnd = random.Random(i)
    skins = ["young_african_male", "middleage_african_male", "young_asian_male", "middleage_asian_male"]
    hairs = ["afro01", "short04", "long01", None]
    ch = C.human(f"Gana{i}", {"gender": 1.0, "age": 0.35 + rnd.random() * 0.25, "muscle": 0.6 + rnd.random() * 0.4,
                              "weight": 0.4 + rnd.random() * 0.5, "height": 0.4 + rnd.random() * 0.4,
                              "race": {"asian": 0.4, "caucasian": 0.1, "african": 0.5}},
                 skin=rnd.choice(skins), hair=rnd.choice(hairs), brows="eyebrow003",
                 tint=(0.55, 0.55, 0.58), tint_strength=0.35, subdiv=0)
    cloth = C.mat(f"GanaCloth{i % 3}", [(0.25, 0.12, 0.05), (0.12, 0.1, 0.09), (0.35, 0.05, 0.03)][i % 3], 0.9)
    C.helper_garment_z(ch, "helper-skirt", "Wrap", cloth, zmin=_bone_z(ch, "calf_l") + 0.12, push=0.01)
    ch["props"]["spear"] = C.staff(f"Gana{i}_Spear", 1.9, (0.2, 0.12, 0.06))
    _place(ch, x, y)
    return ch


def _place(ch, x, y, yaw=0.0):
    rig = ch["rig"]
    rig.location = (x, y, 0)
    rig.rotation_euler = (0, 0, yaw)
    # MPFB parents the body to the rig, so moving the rig moves everything


def hold(ch, prop, bone="hand_r", loc=(0.0, 0.08, 0.03), rot=(0, 0, 0), grip=0.35):
    """Put a long prop (built along +Z from origin) into a hand: grip point `grip` metres up the shaft."""
    rig = ch["rig"]
    prop.location = (0, 0, -grip)
    bpy.context.view_layer.objects.active = prop
    bpy.ops.object.select_all(action="DESELECT"); prop.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    prop.parent = rig; prop.parent_type = "BONE"; prop.parent_bone = bone
    prop.matrix_parent_inverse = Matrix.Identity(4)
    prop.location = loc
    prop.rotation_euler = rot
    return prop


# ---------------------------------------------------------------- more cast for stories 1-4, 6
def _mukut(ch, name, scale=1.0, jewel=(0.7, 0.02, 0.03)):
    """Gold crown on the head."""
    top, fore = _head_metrics(ch)
    gold = C.mat_gold()
    parts = []
    base = C.prim("cyl", name + "_band", vertices=24, radius=0.085 * scale, depth=0.04 * scale,
                  location=(fore.x, fore.y + 0.085, top - 0.05))
    base.scale = (1, 1.1, 1)
    cone = C.prim("cone", name + "_spire", vertices=16, radius1=0.07 * scale, radius2=0.012 * scale,
                  depth=0.12 * scale, location=(fore.x, fore.y + 0.085, top + 0.02))
    gem = C.prim("sphere", name + "_gem", segments=12, ring_count=8, radius=0.012 * scale,
                 location=(fore.x, fore.y + 0.0 - 0.005, top - 0.05))
    for o in (base, cone):
        o.data.materials.append(gold)
    gem.data.materials.append(C.mat(name + "_jewel", jewel, 0.05, coat=1.0))
    m = C.join([base, cone, gem], name)
    bpy.context.view_layer.update(); C.parent_keep(m, ch["rig"], "head"); ch["parts"].append(m)
    return m


def _necklace(ch, name, radii=(0.08,), m=None, flowers=False):
    m = m or C.mat_gold()
    nk = ch["rig"].matrix_world @ ch["rig"].data.bones["neck_01"].head_local
    for k, r in enumerate(radii):
        if flowers:
            n = C.rudraksha_mala(f"{name}{k}", radius=r, beads=40, bead_r=0.011, color=(0.95, 0.42, 0.02))
            n.location = (nk.x, nk.y + 0.01, nk.z - 0.07)
        else:
            n = C.prim("torus", f"{name}{k}", major_radius=r, minor_radius=0.005,
                       location=(nk.x, nk.y + 0.005, nk.z - 0.025 - 0.03 * k))
            n.scale = (1, 0.85, 1); n.data.materials.append(m)
        bpy.context.view_layer.update(); C.parent_keep(n, ch["rig"], "spine_03"); ch["parts"].append(n)


def woman(name, x=0.0, y=0.0, saree=(0.02, 0.2, 0.05), blouse=(0.45, 0.2, 0.0), skin="young_asian_female",
          hair="long01", tint=(1.0, 0.72, 0.45), tint_strength=0.12, age=0.35):
    ch = C.human(name, {"gender": 0.0, "age": age, "muscle": 0.45, "weight": 0.42, "proportions": 0.9,
                        "height": 0.5, "cupsize": 0.5, "race": {"asian": 0.85, "caucasian": 0.1, "african": 0.05}},
                 skin=skin, hair=hair, brows="eyebrow010", lashes="eyelashes02", tint=tint, tint_strength=tint_strength)
    ankle = _bone_z(ch, "foot_l")
    sm = C.mat_silk(name + "_Saree", saree, border_z=[(ankle + 0.02, ankle + 0.09)])
    C.helper_garment_z(ch, "helper-skirt", "Saree", sm, push=0.01)
    bm = C.mat_silk(name + "_Blouse", blouse, border_z=None)
    C.wrap(ch, "Blouse", ["spine_03", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r", "spine_02", "neck_01"],
           bm, zmin=_bone_z(ch, "spine_03") - 0.06, zmax=_bone_z(ch, "neck_01") - 0.02, thresh=0.5, push=0.004)
    hip = _bone_z(ch, "pelvis"); zs = _bone_z(ch, "clavicle_l"); zc = hip + 0.24
    def keep(co, g):
        if g.get("body", 0) < 0.5:
            return False
        if sum(g.get(b, 0) for b in ("upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "neck_01", "head")) > 0.3:
            return False
        if co.z < hip - 0.02 or co.z > zs + 0.06:
            return False
        return abs((co.z - zc) - 1.3 * co.x) < 0.075
    C._copy_region(ch, "Pallu", keep, push=0.014, solidify=0.004, mat_=sm)
    _necklace(ch, name + "_hara", (0.075, 0.09))
    gold = C.mat_gold()
    for side in ("l", "r"):
        for k in range(3):
            ring_on_bone(ch, f"lowerarm_{side}", 0.86 + 0.03 * k, 0.034, 0.0035, gold, f"{name}_bangle_{side}{k}")
    _place(ch, x, y)
    return ch


def man(name, x=0.0, y=0.0, dhoti=(0.9, 0.85, 0.75), skin="young_asian_male", hair="short02", tint=None,
        tint_strength=0.0, age=0.35, muscle=0.6, weight=0.5, height=0.55, crown=False, garland=False,
        uttariya=None, brows="eyebrow001", hair_color=(0.012, 0.009, 0.007), subdiv=1):
    ch = C.human(name, {"gender": 1.0, "age": age, "muscle": muscle, "weight": weight, "proportions": 0.75,
                        "height": height, "race": {"asian": 0.8, "caucasian": 0.1, "african": 0.1}},
                 skin=skin, hair=hair, brows=brows, tint=tint, tint_strength=tint_strength, subdiv=subdiv,
                 hair_color=hair_color)
    dm = C.mat_silk(name + "_Dhoti", dhoti, border_z=None)
    C.helper_garment_z(ch, "helper-skirt", "Dhoti", dm, zmin=_bone_z(ch, "calf_l") + 0.02, push=0.011)
    if uttariya:
        um = C.mat_silk(name + "_Uttariya", uttariya, border_z=None)
        hip = _bone_z(ch, "pelvis"); zc = hip + 0.3
        def keep(co, g):
            if g.get("body", 0) < 0.5:
                return False
            if sum(g.get(b, 0) for b in ("upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "neck_01", "head")) > 0.3:
                return False
            if co.z < hip + 0.05:
                return False
            return abs((co.z - zc) + 1.2 * co.x) < 0.06
        C._copy_region(ch, "Uttariya", keep, push=0.012, solidify=0.003, mat_=um)
    if crown:
        _mukut(ch, name + "_Mukut")
    _necklace(ch, name + "_mala", (0.12,), flowers=True) if garland else _necklace(ch, name + "_hara", (0.08,))
    gold = C.mat_gold()
    for side in ("l", "r"):
        ring_on_bone(ch, f"upperarm_{side}", 0.3, 0.052, 0.006, gold, f"{name}_armlet_{side}")
        ring_on_bone(ch, f"lowerarm_{side}", 0.9, 0.037, 0.005, gold, f"{name}_kada_{side}")
    _place(ch, x, y)
    return ch


def kamadeva(x=0.0, y=0.0):
    ch = man("Kamadeva", x, y, dhoti=(0.05, 0.38, 0.12), hair="long01", tint=(1.0, 0.78, 0.5), tint_strength=0.2,
             age=0.28, muscle=0.7, weight=0.45, height=0.62, crown=True, garland=True, uttariya=(0.9, 0.35, 0.5))
    ch["props"]["bow"] = flower_bow("Kama_Bow")
    ch["props"]["arrow"] = flower_arrow("Kama_Arrow")
    return ch


def rati(x=0.0, y=0.0):
    return woman("Rati", x, y, saree=(0.55, 0.08, 0.25), blouse=(0.08, 0.35, 0.12), tint=(1.0, 0.75, 0.55))


def sage(x=0.0, y=0.0, name="Bhagiratha"):
    ch = man(name, x, y, dhoti=(0.85, 0.35, 0.04), skin="old_asian_male", hair="long01", age=0.85, muscle=0.35,
             weight=0.3, height=0.5, hair_color=(0.55, 0.53, 0.5), brows="eyebrow003")
    _necklace(ch, name + "_rud", (0.11,), flowers=False, m=C.mat("Rudraksha", (0.28, 0.1, 0.04), 0.55))
    return ch


def deva(i, x=0.0, y=0.0):
    return man(f"Deva{i}", x, y, dhoti=(0.95, 0.82, 0.4), tint=(1.0, 0.8, 0.45), tint_strength=0.25,
               hair="short03", crown=True, uttariya=(0.95, 0.5, 0.1), subdiv=0, muscle=0.5 + 0.1 * i)


def asura(i, x=0.0, y=0.0):
    return man(f"Asura{i}", x, y, dhoti=(0.35, 0.02, 0.02), skin="young_african_male", hair="ponytail01",
               tint=(0.35, 0.3, 0.3), tint_strength=0.35, subdiv=0, muscle=0.9, weight=0.7, height=0.75)


# ---------------------------------------------------------------- props
def flower_bow(name, length=1.3):
    """Sugarcane bow with a string of humming bees (dark beads); built along +Z, grip at 0.65."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("NURBS"); sp.points.add(4)
    for i, (x, z) in enumerate([(0.0, 0.0), (0.12, 0.3), (0.16, 0.65), (0.12, 1.0), (0.0, 1.3)]):
        sp.points[i].co = (x, 0, z * length / 1.3, 1)
    sp.use_endpoint_u = True; sp.order_u = 4
    cu.bevel_depth = 0.014; cu.bevel_resolution = 3
    bow = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(bow)
    bow.data.materials.append(C.mat("Sugarcane", (0.18, 0.4, 0.06), 0.45, coat=0.5))
    st = C.prim("cyl", name + "_string", vertices=6, radius=0.002, depth=length, location=(0, 0, length / 2))
    st.data.materials.append(C.mat("BeeString", (0.03, 0.025, 0.01), 0.6))
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = bow; bow.select_set(True)
    bpy.ops.object.convert(target="MESH")
    return C.join([bow, st], name)


def flower_arrow(name, length=0.8):
    sh = C.prim("cyl", name + "_shaft", vertices=8, radius=0.005, depth=length, location=(0, 0, length / 2))
    sh.data.materials.append(C.mat("ArrowWood", (0.55, 0.42, 0.2), 0.5))
    tip = C.prim("sphere", name + "_lotus", segments=12, ring_count=8, radius=0.025, location=(0, 0, length))
    tip.scale = (1, 1, 1.4)
    tip.data.materials.append(C.mat("LotusPink", (0.95, 0.35, 0.5), 0.4, sss=0.3, emit=(1, 0.4, 0.6), emit_str=0.6))
    return C.join([sh, tip], name)


def thali(name="Thali"):
    """Gold puja plate with a lit diya and flowers; origin at the plate centre."""
    gold = C.mat_gold()
    p = C.prim("cyl", name + "_plate", vertices=32, radius=0.14, depth=0.012); p.data.materials.append(gold)
    d = C.prim("sphere", name + "_diya", segments=12, ring_count=6, radius=0.03, location=(0, 0, 0.02))
    d.scale = (1, 1, 0.45); d.data.materials.append(C.mat("Clay", (0.5, 0.2, 0.08), 0.8))
    fl = C.prim("sphere", name + "_flame", segments=8, ring_count=6, radius=0.009, location=(0, 0, 0.045))
    fl.scale = (1, 1, 2.0); fl.data.materials.append(C.mat("DiyaFlame", (1, 0.6, 0.2), 0.5, emit=(1, 0.55, 0.15), emit_str=60))
    fls = []
    for k in range(10):
        a = k / 10 * 6.283
        f = C.prim("sphere", name + f"_fl{k}", segments=8, ring_count=6, radius=0.018,
                   location=(0.095 * math.cos(a), 0.095 * math.sin(a), 0.016))
        f.scale = (1, 1, 0.6)
        f.data.materials.append(C.mat("Marigold", (1.0, 0.45, 0.02), 0.6, sss=0.2) if k % 2 else
                                C.mat("RosePetal", (0.8, 0.03, 0.1), 0.5, sss=0.2))
        fls.append(f)
    return C.join([p, d, fl] + fls, name)


def bowl(name="Kapala", r=0.07):
    b = C.prim("sphere", name, segments=24, ring_count=12, radius=r)
    b.scale = (1, 1, 0.55)
    import bmesh
    m = bmesh.new(); m.from_mesh(b.data)
    bmesh.ops.delete(m, geom=[v for v in m.verts if v.co.z > 0.0], context="VERTS")
    m.to_mesh(b.data); m.free()
    sol = b.modifiers.new("sol", "SOLIDIFY"); sol.thickness = 0.006
    b.data.materials.append(C.mat_gold())
    return b
