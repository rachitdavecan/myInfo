"""Effects for the Shiva stories: halo, petals, ocean, poison cloud, Ganga water, beam, fire, ash."""
import bpy, math, random
from mathutils import Vector, Matrix
import characters as C


def _link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def _key_socket(sock, pairs):
    for f, v in pairs:
        sock.default_value = v
        sock.keyframe_insert("default_value", frame=f)


def _linear(idb):
    ad = idb.animation_data
    if ad and ad.action:
        for fc in _fcurves(ad.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def _fcurves(action):
    if hasattr(action, "fcurves") and len(action.fcurves):
        return list(action.fcurves)
    out = []
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out


def emission_mat(name, color, strength, alpha_grad=None):
    """Emission material; alpha_grad='radial' makes a soft disc, 'ring' a soft ring."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    em = n.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    if alpha_grad:
        tc = n.new("ShaderNodeTexCoord")
        gr = n.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
        mp = n.new("ShaderNodeMapping")
        l.new(tc.outputs["Generated"], mp.inputs["Vector"])
        # generated (0..1) -> (-1..1) in the disc plane, flattened in depth
        mp.inputs["Location"].default_value = (-1, -1, 0)
        mp.inputs["Scale"].default_value = (2, 2, 0)
        l.new(mp.outputs["Vector"], gr.inputs["Vector"])
        rp = n.new("ShaderNodeValToRGB")
        if alpha_grad == "ring":
            rp.color_ramp.elements[0].position = 0.0; rp.color_ramp.elements[0].color = (0, 0, 0, 1)
            e = rp.color_ramp.elements.new(0.12); e.color = (1, 1, 1, 1)
            e2 = rp.color_ramp.elements.new(0.3); e2.color = (0, 0, 0, 1)
            rp.color_ramp.elements[-1].color = (0, 0, 0, 1)
        else:
            rp.color_ramp.interpolation = "EASE"
            rp.color_ramp.elements[0].color = (0, 0, 0, 1)
            e = rp.color_ramp.elements.new(0.08); e.color = (0.85, 0.85, 0.85, 1)
            e2 = rp.color_ramp.elements.new(0.2); e2.color = (0.25, 0.25, 0.25, 1)
            rp.color_ramp.elements[-1].position = 1.0; rp.color_ramp.elements[-1].color = (0.55, 0.55, 0.55, 1)
        l.new(gr.outputs["Fac"], rp.inputs["Fac"])
        tr = n.new("ShaderNodeBsdfTransparent")
        mx = n.new("ShaderNodeMixShader")
        geo = n.new("ShaderNodeNewGeometry")
        front = n.new("ShaderNodeMath"); front.operation = "SUBTRACT"; front.inputs[0].default_value = 1.0
        l.new(geo.outputs["Backfacing"], front.inputs[1])
        bw = n.new("ShaderNodeRGBToBW"); l.new(rp.outputs["Color"], bw.inputs[0])
        fac = n.new("ShaderNodeMath"); fac.operation = "MULTIPLY"
        l.new(bw.outputs[0], fac.inputs[0]); l.new(front.outputs[0], fac.inputs[1])
        l.new(fac.outputs[0], mx.inputs["Fac"])
        l.new(tr.outputs[0], mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2])
        l.new(mx.outputs[0], out.inputs["Surface"])
    else:
        l.new(em.outputs[0], out.inputs["Surface"])
    m["em"] = em.name
    return m


# ---------------------------------------------------------------- halo / aura
def halo(ch, name, color=(1.0, 0.7, 0.3), radius=0.42, back=0.16, frames=((1, 3.0),)):
    """Prabhamandala: glowing disc + ring behind the head, parented to the head bone."""
    rig = ch["rig"]
    h = rig.matrix_world @ rig.data.bones["head"].head_local
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=radius, fill_type="NGON",
                                      location=(h.x, h.y + back, h.z + 0.1), rotation=(math.pi / 2, 0, 0))
    disc = bpy.context.active_object; disc.name = name
    m = emission_mat(name + "_m", color, 1.0, alpha_grad="radial")
    disc.data.materials.append(m)
    disc.visible_shadow = False
    for attr in ("visible_diffuse", "visible_glossy"):
        setattr(disc, attr, False)
    _key_socket(m.node_tree.nodes[m["em"]].inputs["Strength"], frames)
    bpy.context.view_layer.update(); C.parent_keep(disc, rig, "spine_03")
    ch["parts"].append(disc)
    return disc


# ---------------------------------------------------------------- petals
def petals(name, center=(0, 0, 6), area=(4, 4), frames=(1, 720), count=600, gravity=0.12, seed=2):
    em = C.prim("cube", name + "_emit", size=1, location=center)
    em.scale = (area[0], area[1], 0.01)
    ps = em.modifiers.new(name, "PARTICLE_SYSTEM").particle_system
    s = ps.settings
    s.count = count; s.frame_start, s.frame_end = frames; s.lifetime = 400
    s.emit_from = "FACE"; s.normal_factor = 0.0; s.factor_random = 0.25
    s.effector_weights.gravity = gravity
    s.use_rotations = True; s.rotation_mode = "NOR"; s.phase_factor_random = 2.0
    s.use_dynamic_rotation = True; s.angular_velocity_mode = "RAND"; s.angular_velocity_factor = 4.0
    s.brownian_factor = 0.35; s.drag_factor = 0.4
    s.render_type = "COLLECTION"
    col = bpy.data.collections.new(name + "_shapes")
    bpy.context.scene.collection.children.link(col)
    for k, (c, ss) in enumerate((((1.0, 0.42, 0.02), 0.6), ((0.85, 0.05, 0.12), 0.5), ((1.0, 0.75, 0.1), 0.4))):
        p = C.prim("sphere", f"{name}_petal{k}", segments=8, ring_count=4, radius=0.03, location=(0, 0, -50))
        p.scale = (1, 0.55, 0.12)
        p.data.materials.append(C.mat(f"{name}_pm{k}", c, 0.5, sss=ss * 0.4))
        for c0 in p.users_collection:
            c0.objects.unlink(p)
        col.objects.link(p)
    col.hide_render = False
    s.instance_collection = col
    s.particle_size = 1.0; s.size_random = 0.4
    s.use_collection_pick_random = True
    em.show_instancer_for_render = False; em.show_instancer_for_viewport = False
    ps.seed = seed
    # keep the template petals out of frame
    lc = bpy.context.view_layer.layer_collection.children.get(col.name)
    if lc:
        lc.exclude = True
    return em


# ---------------------------------------------------------------- ocean
def ocean(name="Ocean", size=200, res=12, scale=2.5, frames=(1, 720), wave=1.0, choppy=1.2, color=(0.01, 0.04, 0.05)):
    bpy.ops.mesh.primitive_plane_add(size=2)
    o = bpy.context.active_object; o.name = name
    md = o.modifiers.new("Ocean", "OCEAN")
    md.geometry_mode = "GENERATE"; md.size = scale; md.spatial_size = int(size / scale)
    md.resolution = res; md.wave_scale = wave; md.choppiness = choppy; md.wind_velocity = 18
    md.repeat_x = md.repeat_y = 1; md.use_foam = True; md.foam_layer_name = "foam"; md.foam_coverage = 0.25
    md.time = 0; md.keyframe_insert("time", frame=frames[0])
    md.time = (frames[1] - frames[0]) / 24.0; md.keyframe_insert("time", frame=frames[1])
    _linear(o)
    m = bpy.data.materials.new(name + "_m"); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links
    p = n["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = 0.06
    p.inputs["IOR"].default_value = 1.33
    p.inputs["Subsurface Weight"].default_value = 0.0
    at = n.new("ShaderNodeAttribute"); at.attribute_name = "foam"
    rp = n.new("ShaderNodeMapRange"); rp.inputs["From Min"].default_value = 0.35
    l.new(at.outputs["Fac"], rp.inputs["Value"])
    mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs[6].default_value = (*color, 1); mx.inputs[7].default_value = (0.8, 0.85, 0.85, 1)
    l.new(rp.outputs["Result"], mx.inputs[0])
    l.new(mx.outputs[2], p.inputs["Base Color"])
    o.data.materials.append(m)
    o.location.z = 0
    return o, m


# ---------------------------------------------------------------- poison cloud (Halahala)
def poison(name, loc, radius=6, frames=((1, 0.0), (100, 1.0)), color=(0.15, 1.0, 0.25), density=0.6):
    """Emissive green volumetric cloud whose density follows `frames` [(f, k)]; scale grows with it."""
    o = C.prim("ico", name, subdivisions=3, radius=radius, location=loc)
    o.scale = (1.8, 1.8, 0.75)
    m = bpy.data.materials.new(name + "_m"); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links
    n.remove(n["Principled BSDF"])
    out = n["Material Output"]
    vol = n.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.03, 0.12, 0.03, 1)
    vol.inputs["Emission Color"].default_value = (*color, 1)
    tc = n.new("ShaderNodeTexCoord")
    nz = n.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = 0.9; nz.inputs["Detail"].default_value = 8; nz.inputs["Roughness"].default_value = 0.65
    nz.inputs["Distortion"].default_value = 0.8
    l.new(tc.outputs["Object"], nz.inputs["Vector"])
    gr = n.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    gm = n.new("ShaderNodeMapping")
    gm.inputs["Location"].default_value = (-1, -1, -1); gm.inputs["Scale"].default_value = (2, 2, 2)
    l.new(tc.outputs["Generated"], gm.inputs["Vector"]); l.new(gm.outputs["Vector"], gr.inputs["Vector"])
    # billow: noise pushed down toward the edge of the ellipsoid, then thresholded
    mul = n.new("ShaderNodeMath"); mul.operation = "MULTIPLY_ADD"
    mul.inputs[1].default_value = 0.7; mul.inputs[2].default_value = -0.7
    l.new(gr.outputs["Fac"], mul.inputs[0])
    add = n.new("ShaderNodeMath"); add.operation = "ADD"
    l.new(nz.outputs["Fac"], add.inputs[0]); l.new(mul.outputs[0], add.inputs[1])
    mul = add
    rp = n.new("ShaderNodeMapRange"); rp.inputs["From Min"].default_value = 0.12; rp.inputs["From Max"].default_value = 0.32
    l.new(mul.outputs[0], rp.inputs["Value"])
    k = n.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.name = "k"
    l.new(rp.outputs["Result"], k.inputs[0])
    l.new(k.outputs[0], vol.inputs["Density"])
    em = n.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = 0.7
    l.new(k.outputs[0], em.inputs[0]); l.new(em.outputs[0], vol.inputs["Emission Strength"])
    l.new(vol.outputs[0], out.inputs["Volume"])
    _key_socket(k.inputs[1], [(f, v * density) for f, v in frames])
    _key_socket(nz.inputs["W"], [(frames[0][0], 0.0), (frames[-1][0], (frames[-1][0] - frames[0][0]) / 60)])
    o.data.materials.append(m)
    o.visible_shadow = False
    return o, m


# ---------------------------------------------------------------- Ganga
def water_mat(name, flow=0.0, frames=(1, 720), emit=0.6, stretch=(2.5, 2.5, 0.6), alpha_streaks=False,
              coords="Object"):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links
    p = n["Principled BSDF"]
    p.inputs["Base Color"].default_value = (0.75, 0.9, 1.0, 1)
    p.inputs["Roughness"].default_value = 0.08
    p.inputs["Transmission Weight"].default_value = 0.6
    p.inputs["Emission Color"].default_value = (0.75, 0.88, 1.0, 1)
    tc = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping")
    l.new(tc.outputs[coords], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = stretch
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 8
    l.new(mp.outputs["Vector"], nz.inputs["Vector"])
    rp = n.new("ShaderNodeMapRange"); rp.inputs["From Min"].default_value = 0.45; rp.inputs["From Max"].default_value = 0.75
    rp.inputs["To Max"].default_value = emit
    l.new(nz.outputs["Fac"], rp.inputs["Value"])
    l.new(rp.outputs["Result"], p.inputs["Emission Strength"])
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.4
    l.new(nz.outputs["Fac"], bump.inputs["Height"]); l.new(bump.outputs[0], p.inputs["Normal"])
    if alpha_streaks:
        ar = n.new("ShaderNodeMapRange"); ar.inputs["From Min"].default_value = 0.3; ar.inputs["From Max"].default_value = 0.6
        ar.inputs["To Min"].default_value = 0.25
        l.new(nz.outputs["Fac"], ar.inputs["Value"]); l.new(ar.outputs["Result"], p.inputs["Alpha"])
    loc = mp.inputs["Location"]
    ax = 0 if coords == "UV" else 2
    for f, z in ((frames[0], 0.0), (frames[1], flow * (frames[1] - frames[0]) / 24)):
        v = [0, 0, 0]; v[ax] = z
        loc.default_value = v; loc.keyframe_insert("default_value", frame=f)
    _linear(m.node_tree)
    m["bsdf"] = p.name
    return m


def ganga_fall(name, top, bottom, radius=0.9, frames=(1, 200), end_radius=0.35):
    """Torrent descending from `top` to `bottom`; reveal animated via bevel factor over `frames`."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(2)
    a, b = Vector(top), Vector(bottom)
    mid = a.lerp(b, 0.55) + Vector((1.5, 0, 0))
    sp.bezier_points.add(1)
    inside = b + (b - mid).normalized() * 0.25
    for p, co in zip(sp.bezier_points, (a, mid, b, inside)):
        p.co = co; p.handle_left_type = p.handle_right_type = "AUTO"
    r = sp.bezier_points
    r[0].radius = radius / end_radius; r[1].radius = 1.6; r[2].radius = 1.0; r[3].radius = 0.2
    cu.bevel_depth = end_radius; cu.bevel_resolution = 6; cu.resolution_u = 32
    cu.use_fill_caps = False
    o = _link(bpy.data.objects.new(name, cu))
    o.data.materials.append(water_mat(name + "_m", flow=-6.0, frames=(1, 720), emit=0.35,
                                      stretch=(1.2, 1.2, 0.08), alpha_streaks=True))
    cu.bevel_factor_end = 0.0; cu.keyframe_insert("bevel_factor_end", frame=frames[0])
    cu.bevel_factor_end = 1.0; cu.keyframe_insert("bevel_factor_end", frame=frames[1])
    return o


def river(name, pts, width=3.0, frames=(1, 720), reveal=None, ground=None):
    """Flat water ribbon through `pts` (follows `ground(x, y)` heights if given).
    reveal=[(frame, 0..1)] grows the river along its length."""
    from mathutils.geometry import interpolate_bezier
    P = [Vector(p) for p in pts]
    dense = []
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        t0 = (P[i + 1] - P[i - 1]) * 0.25 if i > 0 else (b - a) * 0.3
        t1 = (P[i + 2] - P[i]) * 0.25 if i + 2 < len(P) else (b - a) * 0.3
        seg = interpolate_bezier(a, a + t0, b - t1, b, 16)
        dense.extend(seg[:-1] if i < len(P) - 2 else seg)
    verts, faces, uvs = [], [], []
    L = [0.0]
    for i in range(1, len(dense)):
        L.append(L[-1] + (dense[i] - dense[i - 1]).length)
    for i, c in enumerate(dense):
        d = (dense[min(i + 1, len(dense) - 1)] - dense[max(i - 1, 0)]); d.z = 0; d.normalize()
        side = Vector((-d.y, d.x, 0)) * (width / 2) * (0.35 if i == 0 else 1.0)
        for sgn in (-1, 1):
            q = c + side * sgn
            if ground and i > 2:
                q.z = ground(q.x, q.y) + 0.05
            verts.append(q)
    for i in range(len(dense) - 1):
        faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            uv.data[li].uv = (L[vi // 2] / L[-1], vi % 2)
    o = _link(bpy.data.objects.new(name, me))
    for poly in me.polygons:
        poly.use_smooth = True
    m = water_mat(name + "_m", flow=-0.25, frames=frames, emit=0.05, stretch=(60, 4, 4), coords="UV")
    bs = m.node_tree.nodes[m["bsdf"]]
    bs.inputs["Base Color"].default_value = (0.05, 0.16, 0.2, 1)
    bs.inputs["Roughness"].default_value = 0.18
    bs.inputs["Transmission Weight"].default_value = 0.0
    o.data.materials.append(m)
    if reveal:
        nt = m.node_tree; n = nt.nodes; l = nt.links
        tcu = n.new("ShaderNodeTexCoord"); sep = n.new("ShaderNodeSeparateXYZ")
        l.new(tcu.outputs["UV"], sep.inputs[0])
        cmp_ = n.new("ShaderNodeMath"); cmp_.operation = "LESS_THAN"
        l.new(sep.outputs["X"], cmp_.inputs[0])
        _key_socket(cmp_.inputs[1], reveal)
        out = [x for x in n if x.type == "OUTPUT_MATERIAL"][0]
        bs = n[m["bsdf"]]
        tr = n.new("ShaderNodeBsdfTransparent"); mx = n.new("ShaderNodeMixShader")
        l.new(cmp_.outputs[0], mx.inputs["Fac"]); l.new(tr.outputs[0], mx.inputs[1]); l.new(bs.outputs[0], mx.inputs[2])
        l.new(mx.outputs[0], out.inputs["Surface"])
    return o


def river_curve(name, pts, width=3.0, frames=(1, 720)):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
    for p, co in zip(sp.bezier_points, pts):
        p.co = co; p.handle_left_type = p.handle_right_type = "AUTO"
    cu.extrude = width / 2; cu.resolution_u = 24; cu.twist_mode = "Z_UP"
    o = _link(bpy.data.objects.new(name, cu))
    o.data.materials.append(water_mat(name + "_m", flow=1.5, frames=frames, emit=0.25))
    return o


def spray(name, loc, frames=(1, 720), count=3000, speed=3.0, size=0.03):
    em = C.prim("ico", name + "_emit", subdivisions=2, radius=0.4, location=loc)
    ps = em.modifiers.new(name, "PARTICLE_SYSTEM").particle_system
    s = ps.settings
    s.count = count; s.frame_start, s.frame_end = frames; s.lifetime = 30; s.lifetime_random = 0.5
    s.normal_factor = speed; s.factor_random = 1.5
    s.render_type = "OBJECT"
    d = C.prim("ico", name + "_drop", subdivisions=1, radius=size, location=(0, 0, -60))
    d.data.materials.append(C.mat(name + "_dm", (0.85, 0.93, 1.0), 0.1, emit=(0.8, 0.9, 1.0), emit_str=1.5))
    s.instance_object = d; s.particle_size = 1.0; s.size_random = 0.7
    em.show_instancer_for_render = False
    return em


# ---------------------------------------------------------------- beam, fire, ash
def beam(name, start, end, frames, color=(1.0, 0.35, 0.05), radius=0.05, strength=80):
    """Third-eye fire beam from start to end; frames=[(f, scale 0..1)]."""
    a, b = Vector(start), Vector(end)
    d = b - a
    o = C.prim("cyl", name, vertices=16, radius=radius, depth=1.0, location=(0, 0, 0.5))
    bpy.ops.object.transform_apply(location=True)
    o.location = a
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    m = emission_mat(name + "_m", color, strength)
    o.data.materials.append(m)
    o.visible_shadow = False
    for f, s in frames:
        o.scale = (max(s, 1e-3), max(s, 1e-3), d.length * min(1.0, s * 4) + 1e-3)
        o.keyframe_insert("scale", frame=f)
    l = bpy.data.objects.new(name + "_l", bpy.data.lights.new(name + "_l", "POINT")); _link(l)
    l.location = a.lerp(b, 0.5); l.data.color = color; l.data.shadow_soft_size = 0.4
    for f, s in frames:
        l.data.energy = 700 * s; l.data.keyframe_insert("energy", frame=f)
    return o


def fire_mat(name, strength=12.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links; n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    em = n.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = strength
    bb = n.new("ShaderNodeBlackbody"); bb.inputs[0].default_value = 1500
    l.new(bb.outputs[0], em.inputs["Color"])
    l.new(em.outputs[0], out.inputs["Surface"])
    return m


def burn(ch, f0, f1, count=6000):
    """Character bursts into flame f0..f1: embers stream off the body, skin chars, then the body vanishes."""
    body = ch["body"]
    ps = body.modifiers.new("Burn", "PARTICLE_SYSTEM").particle_system
    s = ps.settings
    s.count = count; s.frame_start, s.frame_end = f0, f1; s.lifetime = 22; s.lifetime_random = 0.6
    s.emit_from = "FACE"; s.use_modifier_stack = True
    s.normal_factor = 0.35; s.factor_random = 0.4
    s.effector_weights.gravity = -0.35
    s.brownian_factor = 0.6
    s.render_type = "OBJECT"
    e = C.prim("ico", ch["name"] + "_ember", subdivisions=1, radius=0.018, location=(0, 0, -60))
    e.data.materials.append(fire_mat(ch["name"] + "_fire", 25))
    s.instance_object = e; s.particle_size = 1.0; s.size_random = 0.8
    body.show_instancer_for_render = True
    # char: drive skin tint to black
    for m in body.data.materials:
        if not m or not m.node_tree:
            continue
        for nd in m.node_tree.nodes:
            if nd.type == "GROUP" and "colorMixIn" in nd.inputs:
                _key_socket(nd.inputs["colorMixIn"], [(f0, (1, 0.5, 0.2, 1)), (f1, (0.02, 0.015, 0.01, 1))])
                _key_socket(nd.inputs["colorMixInStrength"], [(f0, 0.0), ((f0 + f1) // 2, 0.7), (f1, 1.0)])
    l = bpy.data.objects.new(ch["name"] + "_firelight", bpy.data.lights.new(ch["name"] + "_firelight", "POINT"))
    _link(l); l.data.color = (1.0, 0.45, 0.1); l.data.shadow_soft_size = 0.5
    l.parent = ch["rig"]; l.parent_type = "BONE"; l.parent_bone = "spine_02"
    rnd = random.Random(3)
    for f in range(f0 - 1, f1 + 12, 2):
        l.data.energy = 0 if f < f0 or f > f1 + 8 else 2500 * (0.6 + 0.4 * rnd.random())
        l.data.keyframe_insert("energy", frame=f)
    return ps


def ash_pile(name, loc, f_show):
    a = C.prim("sphere", name, segments=24, ring_count=12, radius=0.45, location=loc)
    a.scale = (1.0, 0.7, 0.18)
    a.data.materials.append(C.mat(name + "_m", (0.08, 0.075, 0.07), 0.95))
    d = a.modifiers.new("d", "DISPLACE"); t = bpy.data.textures.new(name + "_t", "CLOUDS"); t.noise_scale = 0.15
    d.texture = t; d.strength = 0.08
    for f, v in ((1, True), (f_show, False)):
        a.hide_render = v; a.keyframe_insert("hide_render", frame=f)
    return a


def fire_ring(name, center, radius=2.2, flames=56, frames=(1, 720), axis="Y", strength=10.0):
    """Prabhamandala ring of fire (vertical, facing -Y): torus + flame tongues, flickering via moving noise."""
    m = fire_mat(name + "_m", strength)
    n = m.node_tree.nodes; l = m.node_tree.links
    em = [x for x in n if x.type == "EMISSION"][0]
    tc = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping")
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6; nz.noise_dimensions = "4D"
    l.new(tc.outputs["Object"], mp.inputs["Vector"]); l.new(mp.outputs["Vector"], nz.inputs["Vector"])
    rp = n.new("ShaderNodeMapRange"); rp.inputs["From Min"].default_value = 0.35; rp.inputs["From Max"].default_value = 0.7
    rp.inputs["To Max"].default_value = strength * 1.5
    l.new(nz.outputs["Fac"], rp.inputs["Value"]); l.new(rp.outputs["Result"], em.inputs["Strength"])
    tr = n.new("ShaderNodeBsdfTransparent"); mx = n.new("ShaderNodeMixShader")
    out = [x for x in n if x.type == "OUTPUT_MATERIAL"][0]
    rp2 = n.new("ShaderNodeMapRange"); rp2.inputs["From Min"].default_value = 0.38; rp2.inputs["From Max"].default_value = 0.5
    l.new(nz.outputs["Fac"], rp2.inputs["Value"])
    l.new(rp2.outputs["Result"], mx.inputs["Fac"]); l.new(tr.outputs[0], mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs["Surface"])
    _key_socket(nz.inputs["W"], [(frames[0], 0.0), (frames[1], (frames[1] - frames[0]) / 12)])
    _key_socket(mp.inputs["Location"], [(frames[0], (0, 0, 0)), (frames[1], (0, 0, -(frames[1] - frames[0]) / 10))])
    _linear(m.node_tree)
    objs = []
    t = C.prim("torus", name + "_torus", major_radius=radius, minor_radius=0.12, major_segments=96, minor_segments=12,
               location=center, rotation=(math.pi / 2, 0, 0))
    objs.append(t)
    for k in range(flames):
        a = k / flames * 2 * math.pi
        c = C.prim("cone", f"{name}_f{k}", vertices=10, radius1=0.16, radius2=0.0, depth=0.7 + 0.25 * ((k * 7) % 3),
                   location=(center[0] + (radius + 0.3) * math.cos(a), center[1], center[2] + (radius + 0.3) * math.sin(a)))
        c.rotation_euler = (0, -(a - math.pi / 2), 0)
        objs.append(c)
    o = C.join(objs, name)
    o.data.materials.clear(); o.data.materials.append(m)
    o.visible_shadow = False
    sd = o.modifiers.new("s", "SUBSURF"); sd.levels = 1; sd.render_levels = 2
    return o


def bake_particles():
    """Bake every particle cache so frames can be rendered out of order (distributed workers)."""
    sc = bpy.context.scene
    for o in sc.objects:
        for ps in getattr(o, "particle_systems", []):
            pc = ps.point_cache
            pc.frame_start = sc.frame_start; pc.frame_end = sc.frame_end
    with bpy.context.temp_override(scene=sc):
        bpy.ops.ptcache.bake_all(bake=True)


def skin_glow(ch, name, bones, color, keys, push=0.0025, thresh=0.4):
    """Emissive shell over the body region weighted to `bones` (e.g. Neelkantha's throat)."""
    m = C.mat(name + "_m", (0.0, 0.03, 0.2), 0.35, emit=color, emit_str=0.0)
    def keep(co, g):
        return sum(g.get(b, 0) for b in bones) > thresh
    o = C._copy_region(ch, name, keep, push=push, solidify=0.0, mat_=m)
    _key_socket(m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"], keys)
    return o
