"""Realistic characters for the Shiva stories, built from MPFB (MakeHuman) humans.

Every character is a dict: {"name", "body", "rig", "parts": [...], "props": {...}}.
Rig = MPFB 'game_engine' skeleton (pelvis, spine_01..03, neck_01, head, clavicle/upperarm/
lowerarm/hand _l/_r, thigh/calf/foot/ball _l/_r, fingers), so lib/retarget.py can drive it.
"""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix, Euler
import addon_utils

addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
addon_utils.enable("io_anim_bvh", default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.locationservice import LocationService

D = LocationService.get_user_data()


# ---------------------------------------------------------------- materials
def mat(name, base=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, emit=None, emit_str=0.0, sss=0.0, sheen=0.0,
        coat=0.0, alpha=1.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*base, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Subsurface Weight"].default_value = sss
    p.inputs["Sheen Weight"].default_value = sheen
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Alpha"].default_value = alpha
    if emit:
        p.inputs["Emission Color"].default_value = (*emit, 1)
        p.inputs["Emission Strength"].default_value = emit_str
    return m


def _nodes(m):
    return m.node_tree.nodes, m.node_tree.links


def mat_gold(name="Gold"):
    m = mat(name, (1.0, 0.72, 0.30), rough=0.22, metal=1.0)
    return m


def mat_tiger(name="TigerSkin"):
    """Tiger pelt: orange fur with wavy black stripes and pale underside, fuzzy sheen."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = mat(name, rough=0.85, sheen=0.6)
    n, l = _nodes(m)
    p = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (9, 9, 22)
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    wv = n.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Z"
    wv.inputs["Scale"].default_value = 1.0; wv.inputs["Distortion"].default_value = 9.0
    wv.inputs["Detail"].default_value = 4; wv.inputs["Detail Scale"].default_value = 1.6
    l.new(mp.outputs["Vector"], wv.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.02, 0.012, 0.008, 1)
    cr.elements[1].position = 0.18; cr.elements[1].color = (0.55, 0.20, 0.03, 1)
    e = cr.elements.new(0.75); e.color = (0.75, 0.33, 0.06, 1)
    e = cr.elements.new(0.95); e.color = (0.9, 0.78, 0.6, 1)
    l.new(wv.outputs["Fac"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], p.inputs["Base Color"])
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 900
    l.new(nz.outputs["Fac"], bump.inputs["Height"])
    l.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


def mat_silk(name, color, border=(1.0, 0.72, 0.25), border_z=None, rough=0.35):
    """Silk with sheen; optional gold zari border band near object-space height border_z (list)."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = mat(name, color, rough=rough, sheen=0.9, coat=0.15)
    n, l = _nodes(m)
    p = n["Principled BSDF"]
    if border_z:
        tc = n.new("ShaderNodeTexCoord")
        sep = n.new("ShaderNodeSeparateXYZ")
        l.new(tc.outputs["Object"], sep.inputs["Vector"])
        acc = None
        for z0, z1 in border_z:
            a = n.new("ShaderNodeMath"); a.operation = "GREATER_THAN"; a.inputs[1].default_value = z0
            b = n.new("ShaderNodeMath"); b.operation = "LESS_THAN"; b.inputs[1].default_value = z1
            l.new(sep.outputs["Z"], a.inputs[0]); l.new(sep.outputs["Z"], b.inputs[0])
            mm = n.new("ShaderNodeMath"); mm.operation = "MULTIPLY"
            l.new(a.outputs[0], mm.inputs[0]); l.new(b.outputs[0], mm.inputs[1])
            if acc is None:
                acc = mm
            else:
                mx = n.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
                l.new(acc.outputs[0], mx.inputs[0]); l.new(mm.outputs[0], mx.inputs[1]); acc = mx
        mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (*color, 1); mix.inputs["B"].default_value = (*border, 1)
        l.new(acc.outputs[0], mix.inputs["Factor"])
        l.new(mix.outputs["Result"], p.inputs["Base Color"])
        met = n.new("ShaderNodeMath"); met.operation = "MULTIPLY"; met.inputs[1].default_value = 0.9
        l.new(acc.outputs[0], met.inputs[0]); l.new(met.outputs[0], p.inputs["Metallic"])
    return m


def mat_hair(name, color=(0.012, 0.009, 0.007), rough=0.38):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = _nodes(m)
    p = n["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Coat Weight"].default_value = 0.3
    return m


def mat_hair_card(name, png, color=(0.012, 0.009, 0.007), rough=0.42):
    """Alpha-card hair: strand texture drives alpha and a subtle brown lift for strand detail."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = _nodes(m)
    p = n["Principled BSDF"]
    tx = n.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(png, check_existing=True)
    tx.image.alpha_mode = "STRAIGHT"
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*color, 1)
    ramp.color_ramp.elements[1].color = (color[0] * 4 + 0.03, color[1] * 4 + 0.02, color[2] * 4 + 0.012, 1)
    bw = n.new("ShaderNodeRGBToBW")
    l.new(tx.outputs["Color"], bw.inputs[0]); l.new(bw.outputs[0], ramp.inputs[0])
    l.new(ramp.outputs["Color"], p.inputs["Base Color"])
    l.new(tx.outputs["Alpha"], p.inputs["Alpha"])
    p.inputs["Roughness"].default_value = rough
    p.inputs["Coat Weight"].default_value = 0.15
    p.inputs["Sheen Weight"].default_value = 0.3
    m.blend_method = "HASHED" if hasattr(m, "blend_method") else None
    return m


# ---------------------------------------------------------------- humans
def _rename(objs, prefix):
    for o in objs:
        o.name = prefix + "." + o.name.split(".", 1)[-1] if "." in o.name else prefix + "." + o.name


def human(name, macro, skin="young_asian_male", hair=None, brows="eyebrow001", lashes="eyelashes01",
          eyes="brown", tint=None, tint_strength=0.0, subdiv=1, hair_color=(0.012, 0.009, 0.007)):
    before = set(bpy.data.objects)
    full = {"gender": 0.5, "age": 0.5, "muscle": 0.5, "weight": 0.5, "proportions": 0.5, "height": 0.5,
            "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.33, "caucasian": 0.33, "african": 0.33}}
    full.update(macro)
    body = HumanService.create_human(macro_detail_dict=full, scale=0.1)
    rig = HumanService.add_builtin_rig(body, "game_engine", import_weights=True)
    HumanService.set_character_skin(f"{D}/skins/{skin}/{skin}.mhmat", body, skin_type="ENHANCED_SSS")
    assets = [("Eyes", "eyes/high-poly/high-poly.mhclo")]
    if brows:
        assets.append(("Eyebrows", f"eyebrows/{brows}/{brows}.mhclo"))
    if lashes:
        assets.append(("Eyelashes", f"eyelashes/{lashes}/{lashes}.mhclo"))
    if hair:
        assets.append(("Hair", f"hair/{hair}/{hair}.mhclo"))
    for kind, f in assets:
        try:
            HumanService.add_mhclo_asset(f"{D}/{f}", body, asset_type=kind, subdiv_levels=subdiv)
        except Exception as e:
            print("ASSET FAIL", name, f, e)
    new = [o for o in bpy.data.objects if o not in before]
    parts = [o for o in new if o.type == "MESH" and o is not body]
    # bake MPFB's shape-key targets into the mesh so vertex positions are the real body
    for o in [body] + parts:
        if o.data.shape_keys:
            bpy.ops.object.select_all(action="DESELECT")
            bpy.context.view_layer.objects.active = o; o.select_set(True)
            bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    # skin tint (e.g. Shiva's blue)
    if tint:
        for m in body.data.materials:
            for nd in m.node_tree.nodes:
                if nd.type == "GROUP" and "colorMixIn" in nd.inputs:
                    nd.inputs["colorMixIn"].default_value = (*tint, 1)
                    nd.inputs["colorMixInStrength"].default_value = tint_strength
    # hair colour
    import os, glob as _g
    import bl_ext.user_default.mpfb as _mpfb
    ext = os.path.dirname(_mpfb.__file__)
    roots = [os.path.join(ext, "data"),
             os.path.join(os.path.dirname(os.path.dirname(ext)), ".user", "user_default", "mpfb", "data")]
    for o in parts:
        for kind, asset in (("hair", hair), ("eyebrows", brows)):
            if asset and asset in o.name:
                pngs = sorted(p for r in roots for p in (_g.glob(os.path.join(r, kind, asset, "*diffuse*.png")) or
                                                         _g.glob(os.path.join(r, kind, asset, "*.png"))))
                hm = (mat_hair_card(f"{name}_{kind}", pngs[0], hair_color) if pngs
                      else mat_hair(f"{name}_{kind}", hair_color))
                o.data.materials.clear(); o.data.materials.append(hm)
    body.name = name; rig.name = name + "_rig"
    for o in parts:
        o.name = name + "_" + o.name.split(".")[-1]
    # subdivision on the body for smooth close-ups
    if subdiv:
        sd = body.modifiers.new("Subsurf", "SUBSURF"); sd.levels = 0; sd.render_levels = subdiv
    return {"name": name, "body": body, "rig": rig, "parts": parts, "props": {}}


def _copy_region(ch, name, keep, push=0.004, solidify=0.0, mat_=None, smooth=True):
    """Copy of the body mesh keeping only vertices for which keep(v, groups)->True; armature kept,
    pushed outward along normals. keep receives (vertex world co, {group_name: weight})."""
    body = ch["body"]
    me = body.data.copy()
    ob = bpy.data.objects.new(ch["name"] + "_" + name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.matrix_world = body.matrix_world.copy()
    names = {g.index: g.name for g in body.vertex_groups}
    for g in body.vertex_groups:
        ob.vertex_groups.new(name=g.name)
    bm = bmesh.new(); bm.from_mesh(me)
    dl = bm.verts.layers.deform.active
    kill = []
    for v in bm.verts:
        gw = {names[i]: w for i, w in v[dl].items()} if dl else {}
        if not keep(v.co, gw):
            kill.append(v)
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * push
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    arm = ob.modifiers.new("Armature", "ARMATURE"); arm.object = ch["rig"]
    ob.parent = ch["rig"]; ob.matrix_parent_inverse = ch["rig"].matrix_world.inverted()
    if solidify:
        so = ob.modifiers.new("Solidify", "SOLIDIFY"); so.thickness = solidify; so.offset = 1
    sd = ob.modifiers.new("Subsurf", "SUBSURF"); sd.levels = 0; sd.render_levels = 1
    me.materials.clear()
    if mat_:
        me.materials.append(mat_)
    ch["parts"].append(ob)
    return ob


def helper_garment(ch, helper, name, mat_, push=0.006, solidify=0.004):
    """Extract MakeHuman's built-in helper-skirt / helper-tights surfaces as a garment."""
    return _copy_region(ch, name, lambda co, g: g.get(helper, 0) > 0.5, push, solidify, mat_)


def wrap(ch, name, bones, mat_, push=0.006, solidify=0.003, zmin=None, zmax=None, thresh=0.35):
    """Tight garment on the body skin for the given bones (sum of weights >= thresh)."""
    def keep(co, g):
        if g.get("body", 0) < 0.5:
            return False
        if zmin is not None and co.z < zmin:
            return False
        if zmax is not None and co.z > zmax:
            return False
        return sum(g.get(b, 0) for b in bones) >= thresh
    return _copy_region(ch, name, keep, push, solidify, mat_)


def attach(ch, ob, bone, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """Parent `ob` to a rig bone; loc/rot are in the bone's space (Y along the bone)."""
    rig = ch["rig"]
    ob.parent = rig; ob.parent_type = "BONE"; ob.parent_bone = bone
    ob.matrix_parent_inverse = Matrix.Identity(4)
    # bone-parented objects sit at the bone tail; shift back to head
    bl = rig.data.bones[bone].length
    ob.location = Vector(loc) + Vector((0, -bl, 0))
    ob.rotation_euler = Euler(rot)
    ob.scale = (scale, scale, scale)
    ch["parts"].append(ob)
    return ob


def bone_head_world(ch, bone):
    rig = ch["rig"]
    return rig.matrix_world @ rig.data.bones[bone].head_local


def hide_head(ch, keep_neck=True):
    """Mask the human head (for Ganesha's elephant head)."""
    body = ch["body"]
    vg = body.vertex_groups.get("_nohead") or body.vertex_groups.new(name="_nohead")
    head = body.vertex_groups["head"].index
    idx = []
    for v in body.data.vertices:
        w = 0.0
        for g in v.groups:
            if g.group == head:
                w = g.weight
        if w < 0.5:
            idx.append(v.index)
    vg.add(idx, 1.0, "REPLACE")
    m = body.modifiers.new("NoHead", "MASK"); m.vertex_group = "_nohead"
    # mask modifier must come after armature? Mask is fine anywhere; put first
    for o in ch["parts"]:
        if any(k in o.name for k in ("high-poly", "eyebrow", "eyelash", "long01", "short", "bob", "braid",
                                       "ponytail", "afro")):
            o.hide_render = True


# ---------------------------------------------------------------- props
def _obj(name, me):
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def prim(kind, name, **kw):
    fn = {"sphere": bpy.ops.mesh.primitive_uv_sphere_add, "cyl": bpy.ops.mesh.primitive_cylinder_add,
          "cone": bpy.ops.mesh.primitive_cone_add, "torus": bpy.ops.mesh.primitive_torus_add,
          "cube": bpy.ops.mesh.primitive_cube_add, "ico": bpy.ops.mesh.primitive_ico_sphere_add}[kind]
    fn(**kw)
    ob = bpy.context.active_object
    ob.name = name
    return ob


def smooth(ob, subd=1):
    for p in ob.data.polygons:
        p.use_smooth = True
    if subd:
        m = ob.modifiers.new("S", "SUBSURF"); m.levels = subd; m.render_levels = subd
    return ob


def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    return o


def trishul(name="Trishul", length=1.9):
    """Shiva's trident: long staff, three curved prongs, damaru tied below the head."""
    gold, steel, wood = mat_gold(), mat("Steel", (0.78, 0.8, 0.84), 0.18, 1.0), mat("DarkWood", (0.09, 0.05, 0.03), 0.5)
    parts = []
    s = prim("cyl", name + "_staff", vertices=16, radius=0.014, depth=length, location=(0, 0, length / 2))
    s.data.materials.append(wood); parts.append(s)
    for z in (0.15, length * 0.5, length - 0.32):
        r = prim("torus", name + "_band", major_radius=0.018, minor_radius=0.006, location=(0, 0, z))
        r.data.materials.append(gold); parts.append(r)
    base = length - 0.3
    c = prim("cyl", name + "_cross", vertices=12, radius=0.012, depth=0.26, location=(0, 0, base + 0.03),
             rotation=(0, math.pi / 2, 0)); c.data.materials.append(steel); parts.append(c)
    # middle prong (blade)
    mid = prim("cone", name + "_mid", vertices=4, radius1=0.035, radius2=0.0, depth=0.42,
               location=(0, 0, base + 0.25)); mid.scale = (1, 0.25, 1); mid.data.materials.append(steel)
    parts.append(mid)
    for sgn in (-1, 1):
        # side prongs: curve up from the crossbar ends
        cu = bpy.data.curves.new(name + "_side", "CURVE"); cu.dimensions = "3D"
        sp = cu.splines.new("BEZIER"); sp.bezier_points.add(1)
        p0, p1 = sp.bezier_points
        p0.co = (sgn * 0.13, 0, base + 0.03); p0.handle_left = p0.co; p0.handle_right = (sgn * 0.17, 0, base + 0.12)
        p1.co = (sgn * 0.10, 0, base + 0.36); p1.handle_left = (sgn * 0.15, 0, base + 0.25); p1.handle_right = p1.co
        cu.bevel_depth = 0.012; cu.bevel_resolution = 3
        tp = bpy.data.curves.new(name + "_taper", "CURVE"); tsp = tp.splines.new("POLY"); tsp.points.add(1)
        tsp.points[0].co = (0, 1, 0, 1); tsp.points[1].co = (1, 0.15, 0, 1)
        cu.taper_object = _obj(name + "_taperobj", tp)
        cu.taper_object.hide_render = True; cu.taper_object.hide_viewport = True
        ob = _obj(name + "_sidep", cu); ob.data.materials.append(steel)
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.convert(target="MESH")
        parts.append(bpy.context.active_object)
    # damaru (two cones point to point) tied below head
    for sgn in (-1, 1):
        d = prim("cone", name + "_dam", vertices=20, radius1=0.055, radius2=0.012, depth=0.07,
                 location=(0.07, 0, base - 0.12 + sgn * 0.035), rotation=(0 if sgn > 0 else math.pi, 0, 0))
        d.data.materials.append(mat("DamaruSkin", (0.75, 0.62, 0.42), 0.6)); parts.append(d)
    t = join(parts, name)
    smooth(t, 0)
    return t


def staff(name="Staff", length=1.5, color=(0.25, 0.12, 0.05)):
    s = prim("cyl", name, vertices=12, radius=0.016, depth=length, location=(0, 0, length / 2))
    s.data.materials.append(mat(name + "_m", color, 0.45))
    g1 = prim("cyl", name + "_cap1", vertices=12, radius=0.02, depth=0.08, location=(0, 0, length - 0.04))
    g2 = prim("cyl", name + "_cap2", vertices=12, radius=0.02, depth=0.08, location=(0, 0, 0.04))
    for g in (g1, g2):
        g.data.materials.append(mat_gold())
    return smooth(join([s, g1, g2], name), 0)


def rudraksha_mala(name, radius=0.13, beads=54, bead_r=0.0085, color=(0.28, 0.1, 0.04)):
    m = mat(name + "_m", color, 0.55)
    objs = []
    for i in range(beads):
        a = 2 * math.pi * i / beads
        # drop the front lower so it hangs like a necklace
        x, y = radius * math.cos(a), radius * math.sin(a) * 0.9
        z = -0.06 * max(0.0, -math.sin(a)) ** 2
        b = prim("ico", name + "_b", subdivisions=2, radius=bead_r, location=(x, y, z))
        b.data.materials.append(m); objs.append(b)
    o = join(objs, name)
    return smooth(o, 0)


def crescent(name="Chandra"):
    """Crescent moon ornament (emissive silver), for Shiva's jata."""
    a = prim("cyl", name, vertices=48, radius=0.045, depth=0.006, rotation=(math.pi / 2, 0, 0))
    b = prim("cyl", name + "_cut", vertices=48, radius=0.04, depth=0.02, location=(0.018, 0, 0.012),
             rotation=(math.pi / 2, 0, 0))
    md = a.modifiers.new("B", "BOOLEAN"); md.object = b; md.operation = "DIFFERENCE"
    bpy.context.view_layer.objects.active = a
    bpy.ops.object.modifier_apply(modifier="B")
    bpy.data.objects.remove(b)
    a.data.materials.append(mat("MoonGlow", (0.9, 0.95, 1.0), 0.2, 0.6, emit=(0.8, 0.9, 1.0), emit_str=4.0))
    return a


def snake(name="Vasuki", turns=1.25, radius=0.12, thick=0.016, head_lift=0.12):
    """Cobra coiled around the neck with raised hood."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("NURBS")
    pts = []
    n = 26
    for i in range(n):
        t = i / (n - 1)
        a = -math.pi / 2 + t * turns * 2 * math.pi
        r = radius * (1.0 - 0.15 * t)
        z = -0.02 + 0.03 * math.sin(t * 6) + (head_lift * max(0, t - 0.82) / 0.18)
        pts.append((r * math.cos(a), r * math.sin(a), z))
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    sp.use_endpoint_u = True; sp.order_u = 4
    cu.bevel_depth = thick; cu.bevel_resolution = 4
    tp = bpy.data.curves.new(name + "_t", "CURVE"); tsp = tp.splines.new("POLY"); tsp.points.add(3)
    for i, (x, y) in enumerate([(0, 0.25), (0.2, 1.0), (0.85, 0.9), (1, 1.6)]):
        tsp.points[i].co = (x, y, 0, 1)
    to = _obj(name + "_taperobj", tp); to.hide_render = True; to.hide_viewport = True
    cu.taper_object = to
    ob = _obj(name, cu)
    sm = bpy.data.materials.get("SnakeSkin") or mat("SnakeSkin", (0.08, 0.14, 0.07), 0.3, coat=0.6)
    if not sm.node_tree.nodes.get("Voronoi Texture"):
        n_, l_ = _nodes(sm)
        vo = n_.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 260
        bp = n_.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.4
        l_.new(vo.outputs["Distance"], bp.inputs["Height"]); l_.new(bp.outputs["Normal"], n_["Principled BSDF"].inputs["Normal"])
    ob.data.materials.append(sm)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    ob = bpy.context.active_object
    # hood
    h = prim("sphere", name + "_hood", segments=16, ring_count=8, radius=0.04, location=pts[-1])
    h.scale = (1.0, 0.25, 1.3); h.data.materials.append(sm)
    return smooth(join([ob, h], name), 1)


def jata(ch, name, color=(0.012, 0.009, 0.007), bun_z=0.10, height=0.11, locks=18):
    """Matted-hair bun (jata) on top of the head: twisted rope coils, parented to head bone."""
    hm = mat_hair(ch["name"] + "_Jata", color, 0.55)
    objs = []
    for i in range(locks):
        a = 2 * math.pi * i / locks
        cu = bpy.data.curves.new("lock", "CURVE"); cu.dimensions = "3D"
        sp = cu.splines.new("NURBS"); sp.points.add(5)
        for k in range(6):
            t = k / 5
            r = 0.055 * (1 - 0.65 * t)
            aa = a + t * 2.6
            sp.points[k].co = (r * math.cos(aa), r * math.sin(aa), t * height, 1)
        sp.use_endpoint_u = True; sp.order_u = 4
        cu.bevel_depth = 0.014; cu.bevel_resolution = 2
        ob = _obj("lock", cu); ob.data.materials.append(hm)
        objs.append(ob)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target="MESH")
    j = join(objs, name)
    nz = j.modifiers.new("D", "DISPLACE")
    tx = bpy.data.textures.new(name + "_tx", "CLOUDS"); tx.noise_scale = 0.01
    nz.texture = tx; nz.strength = 0.004
    return smooth(j, 1)


def parent_keep(ob, rig, bone):
    """Parent ob to a bone keeping its current world transform (rig must be in rest pose)."""
    pb = rig.pose.bones[bone]
    bl = rig.data.bones[bone].length
    world = ob.matrix_world.copy()
    ob.parent = rig; ob.parent_type = "BONE"; ob.parent_bone = bone
    ob.matrix_parent_inverse = (rig.matrix_world @ pb.matrix @ Matrix.Translation((0, bl, 0))).inverted()
    ob.matrix_basis = world
    return ob


def helper_garment_z(ch, helper, name, mat_, zmin=None, zmax=None, push=0.006, solidify=0.004):
    def keep(co, g):
        if g.get(helper, 0) <= 0.5:
            return False
        z = (ch["body"].matrix_world @ co).z
        return (zmin is None or z >= zmin) and (zmax is None or z <= zmax)
    return _copy_region(ch, name, keep, push, solidify, mat_)


def mat_elephant(name="ElephantSkin"):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = mat(name, (0.36, 0.30, 0.28), rough=0.75, sss=0.05)
    n, l = _nodes(m)
    p = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord")
    # pinkish mottling
    mot = n.new("ShaderNodeTexNoise"); mot.inputs["Scale"].default_value = 14; mot.inputs["Detail"].default_value = 6
    l.new(tc.outputs["Object"], mot.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[0].color = (0.30, 0.25, 0.23, 1)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (0.62, 0.42, 0.38, 1)
    l.new(mot.outputs["Fac"], ramp.inputs["Fac"]); l.new(ramp.outputs["Color"], p.inputs["Base Color"])
    # wrinkles: stretched voronoi + fine noise
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (60, 60, 180)
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    vo = n.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 1.0
    l.new(mp.outputs["Vector"], vo.inputs["Vector"])
    fn = n.new("ShaderNodeTexNoise"); fn.inputs["Scale"].default_value = 400
    l.new(tc.outputs["Object"], fn.inputs["Vector"])
    add = n.new("ShaderNodeMath"); add.operation = "ADD"
    l.new(vo.outputs["Distance"], add.inputs[0]); l.new(fn.outputs["Fac"], add.inputs[1])
    bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.002
    l.new(add.outputs[0], bp.inputs["Height"]); l.new(bp.outputs["Normal"], p.inputs["Normal"])
    return m


def elephant_head(ch, name="GaneshaHead", scale=1.0):
    """Ganesha's elephant head built at the character's head (front = -Y), parented to the head bone."""
    rig = ch["rig"]
    H = rig.matrix_world @ rig.data.bones["head"].head_local
    s = scale
    skin, ivory, gold = mat_elephant(), mat("Ivory", (0.92, 0.88, 0.76), 0.3, coat=0.4), mat_gold()
    red = mat("Ruby", (0.6, 0.0, 0.02), 0.05, coat=1.0)
    P = lambda x, y, z: (H.x + x * s, H.y + y * s, H.z + z * s)
    objs = []
    cr = prim("sphere", "cran", segments=32, ring_count=16, radius=0.135 * s, location=P(0, 0.0, 0.14))
    cr.scale = (1.0, 1.05, 1.08); objs.append(cr)
    for sx in (-1, 1):
        d = prim("sphere", "dome", segments=24, ring_count=12, radius=0.075 * s, location=P(sx * 0.052, 0.0, 0.235))
        objs.append(d)
    fa = prim("sphere", "face", segments=24, ring_count=12, radius=0.105 * s, location=P(0, -0.075, 0.10))
    fa.scale = (0.95, 1.0, 1.1); objs.append(fa)
    for ob in objs:
        ob.data.materials.append(skin)
    # trunk: curve, thick at root, curling to Ganesha's left (+X in world when facing -Y)
    cu = bpy.data.curves.new("trunk", "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("NURBS")
    pts = [(0, -0.15, 0.10), (0, -0.20, 0.02), (0, -0.23, -0.08), (0.01, -0.23, -0.18), (0.04, -0.21, -0.27),
           (0.09, -0.20, -0.31), (0.13, -0.21, -0.28), (0.14, -0.24, -0.22), (0.12, -0.27, -0.19)]
    sp.points.add(len(pts) - 1)
    for p_, c in zip(sp.points, pts):
        p_.co = (*P(*c), 1)
    sp.use_endpoint_u = True; sp.order_u = 4
    cu.bevel_depth = 0.06 * s; cu.bevel_resolution = 6
    tp = bpy.data.curves.new("trunk_t", "CURVE"); tsp = tp.splines.new("POLY"); tsp.points.add(2)
    for i, (x, y) in enumerate([(0, 1.0), (0.6, 0.55), (1, 0.28)]):
        tsp.points[i].co = (x, y, 0, 1)
    to = _obj("trunk_taper", tp); to.hide_render = True; to.hide_viewport = True
    cu.taper_object = to
    tr = _obj("trunk", cu); tr.data.materials.append(skin)
    bpy.context.view_layer.objects.active = tr; bpy.ops.object.select_all(action="DESELECT"); tr.select_set(True)
    bpy.ops.object.convert(target="MESH"); tr = bpy.context.active_object
    objs.append(tr)
    # ears: big thin fans, slightly cupped, swept back
    for sx in (-1, 1):
        e = prim("sphere", "ear", segments=32, ring_count=16, radius=1.0, location=P(sx * 0.15, 0.03, 0.11))
        e.scale = (0.016 * s, 0.115 * s, 0.145 * s)
        e.rotation_euler = (0.0, sx * 0.25, sx * 0.55)
        e.data.materials.append(skin)
        sb = e.modifiers.new("B", "SIMPLE_DEFORM"); sb.deform_method = "BEND"; sb.angle = -sx * 0.6; sb.deform_axis = "Z"
        objs.append(e)
    # tusks: right one broken (Ekadanta)
    for sx, ln in ((-1, 0.17), (1, 0.06)):
        t = prim("cone", "tusk", vertices=16, radius1=0.022 * s, radius2=0.004 * s, depth=ln * s,
                 location=P(sx * 0.055, -0.19, 0.0 - ln * 0.35))
        t.rotation_euler = (math.radians(200), 0, sx * 0.25)
        t.data.materials.append(ivory); objs.append(t)
    # eyes
    for sx in (-1, 1):
        ey = prim("sphere", "eye", segments=16, ring_count=8, radius=0.013 * s, location=P(sx * 0.072, -0.135, 0.165))
        ey.data.materials.append(mat("ElephantEye", (0.02, 0.012, 0.008), 0.05, coat=1.0)); objs.append(ey)
    # tilak: red U on forehead
    tk = prim("sphere", "tilak", segments=12, ring_count=6, radius=0.012 * s, location=P(0, -0.165, 0.205))
    tk.scale = (1, 0.4, 1.8); tk.data.materials.append(mat("Kumkum", (0.7, 0.02, 0.01), 0.6)); objs.append(tk)
    # crown (mukut): tiered gold cone with ruby
    cr1 = prim("cyl", "mukut0", vertices=32, radius=0.10 * s, depth=0.05 * s, location=P(0, 0.0, 0.29))
    cr2 = prim("cone", "mukut1", vertices=32, radius1=0.095 * s, radius2=0.035 * s, depth=0.16 * s, location=P(0, 0.0, 0.39))
    cr3 = prim("sphere", "mukut2", segments=16, ring_count=8, radius=0.03 * s, location=P(0, 0.0, 0.48))
    for c in (cr1, cr2, cr3):
        c.data.materials.append(gold); objs.append(c)
    gem = prim("sphere", "gem", segments=12, ring_count=6, radius=0.02 * s, location=P(0, -0.1, 0.3))
    gem.data.materials.append(red); objs.append(gem)
    for ob in objs:
        bpy.context.view_layer.objects.active = ob
        for md in list(ob.modifiers):
            ob.select_set(True)
            bpy.ops.object.modifier_apply(modifier=md.name)
    head = join(objs, name)
    for p_ in head.data.polygons:
        p_.use_smooth = True
    sd = head.modifiers.new("S", "SUBSURF"); sd.levels = 1; sd.render_levels = 2
    parent_keep(head, rig, "head")
    ch["parts"].append(head)
    return head
