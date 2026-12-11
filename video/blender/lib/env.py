"""Environments: HDRI skies, Poly Haven PBR materials, snowy Kailash terrain, palace gate, snowfall,
lightning, render + compositor setup shared by all stories."""
import bpy, math, os, random
from mathutils import Vector

ASSETS = os.environ.get("ASSETS", os.path.expanduser("~/blender_work/assets"))
PH = os.path.join(ASSETS, "ph")


def render_setup(fps=24, res=(1280, 720), samples=32, frame_start=1, frame_end=720, mist=(8, 120)):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4
    sc.cycles.volume_bounces = 0
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 1.0
    sc.render.fps = fps
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.frame_start, sc.frame_end = frame_start, frame_end
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.4
    sc.render.film_transparent = False
    vl = sc.view_layers[0]
    vl.use_pass_mist = True
    w = sc.world or bpy.data.worlds.new("World")
    sc.world = w
    w.mist_settings.start, w.mist_settings.depth = mist
    w.mist_settings.falloff = "QUADRATIC"
    _compositor(sc)
    return sc


def _compositor(sc, haze=(0.62, 0.68, 0.78), haze_amount=0.55):
    sc.use_nodes = True
    nt = sc.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    # depth haze from the mist pass
    mix = nt.nodes.new("CompositorNodeMixRGB"); mix.blend_type = "MIX"
    mix.inputs[2].default_value = (*haze, 1)
    mul = nt.nodes.new("CompositorNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = haze_amount
    nt.links.new(rl.outputs["Mist"], mul.inputs[0])
    nt.links.new(mul.outputs[0], mix.inputs[0])
    nt.links.new(rl.outputs["Image"], mix.inputs[1])
    gl = nt.nodes.new("CompositorNodeGlare"); gl.glare_type = "FOG_GLOW"; gl.quality = "MEDIUM"
    gl.mix = -0.75; gl.threshold = 1.2; gl.size = 8
    nt.links.new(mix.outputs[0], gl.inputs[0])
    lens = nt.nodes.new("CompositorNodeLensdist"); lens.inputs["Dispersion"].default_value = 0.012
    lens.inputs["Distortion"].default_value = -0.01
    nt.links.new(gl.outputs[0], lens.inputs[0])
    out = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(lens.outputs[0], out.inputs[0])
    sc["haze_mix"] = mix.name
    sc["haze_mul"] = mul.name


def set_haze(color, amount):
    sc = bpy.context.scene
    nt = sc.node_tree
    nt.nodes[sc["haze_mix"]].inputs[2].default_value = (*color, 1)
    nt.nodes[sc["haze_mul"]].inputs[1].default_value = amount


def hdri(name, strength=1.0, rot=0.0, sun_boost=None):
    sc = bpy.context.scene
    w = sc.world
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, rot)
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(PH, name + ".hdr"), check_existing=True)
    bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    w["bg"] = bg.name
    return bg


def pbr(name, tex, scale=1.0, tint=None, disp=0.0, rough_mul=1.0, coords="Object"):
    """Poly Haven texture set as a material (Diffuse/nor_gl/Rough/Displacement)."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; n, l = nt.nodes, nt.links
    p = n["Principled BSDF"]
    d = os.path.join(PH, tex)
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    l.new(tc.outputs[coords], mp.inputs["Vector"])

    def img(fn, non_color=False):
        f = os.path.join(d, fn)
        if not os.path.exists(f):
            return None
        t = n.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(f, check_existing=True)
        t.projection = "BOX"; t.projection_blend = 0.3
        if non_color:
            t.image.colorspace_settings.name = "Non-Color"
        l.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t
    di = img("Diffuse.jpg")
    if di:
        if tint:
            mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
            mx.inputs["Factor"].default_value = 1.0; mx.inputs["B"].default_value = (*tint, 1)
            l.new(di.outputs["Color"], mx.inputs["A"]); l.new(mx.outputs["Result"], p.inputs["Base Color"])
        else:
            l.new(di.outputs["Color"], p.inputs["Base Color"])
    ro = img("Rough.jpg", True)
    if ro:
        mm = n.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = rough_mul
        l.new(ro.outputs["Color"], mm.inputs[0]); l.new(mm.outputs[0], p.inputs["Roughness"])
    nr = img("nor_gl.jpg", True)
    if nr:
        nm = n.new("ShaderNodeNormalMap"); l.new(nr.outputs["Color"], nm.inputs["Color"])
        l.new(nm.outputs["Normal"], p.inputs["Normal"])
    if disp:
        dp = img("Displacement.jpg", True)
        if dp:
            dn = n.new("ShaderNodeDisplacement"); dn.inputs["Scale"].default_value = disp
            l.new(dp.outputs["Color"], dn.inputs["Height"])
            l.new(dn.outputs["Displacement"], n["Material Output"].inputs["Displacement"])
            m.displacement_method = "BOTH"
    return m


def snow_rock(name="SnowRock", snow="snow_02", rock="rock_face_03", scale=0.35, slope=0.72):
    """Snow on flat ground, rock on steep faces (by geometry normal)."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    s = pbr(name + "_snow", snow, scale, tint=(1.35, 1.38, 1.45))
    r = pbr(name + "_rock", rock, scale * 0.6, tint=(0.75, 0.75, 0.8))
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; n, l = nt.nodes, nt.links
    n.remove(n["Principled BSDF"])
    # copy node trees by grouping each material's tree
    gs = _as_group(s); gr = _as_group(r)
    a = n.new("ShaderNodeGroup"); a.node_tree = gs
    b = n.new("ShaderNodeGroup"); b.node_tree = gr
    geo = n.new("ShaderNodeNewGeometry")
    sep = n.new("ShaderNodeSeparateXYZ"); l.new(geo.outputs["Normal"], sep.inputs["Vector"])
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6
    ad = n.new("ShaderNodeMath"); ad.operation = "ADD"
    l.new(sep.outputs["Z"], ad.inputs[0])
    sc_ = n.new("ShaderNodeMath"); sc_.operation = "MULTIPLY"; sc_.inputs[1].default_value = 0.18
    l.new(nz.outputs["Fac"], sc_.inputs[0]); l.new(sc_.outputs[0], ad.inputs[1])
    ramp = n.new("ShaderNodeMapRange"); ramp.inputs["From Min"].default_value = slope - 0.06
    ramp.inputs["From Max"].default_value = slope + 0.06
    l.new(ad.outputs[0], ramp.inputs["Value"])
    mix = n.new("ShaderNodeMixShader")
    l.new(ramp.outputs["Result"], mix.inputs["Fac"])
    l.new(b.outputs[0], mix.inputs[1]); l.new(a.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], n["Material Output"].inputs["Surface"])
    return m


def _as_group(m):
    """Wrap a material's node tree (minus output) as a shader node group with one Shader output."""
    g = bpy.data.node_groups.new(m.name + "_grp", "ShaderNodeTree")
    g.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    go = g.nodes.new("NodeGroupOutput")
    mapping = {}
    for nd in m.node_tree.nodes:
        if nd.type == "OUTPUT_MATERIAL":
            continue
        c = g.nodes.new(nd.bl_idname)
        for attr in ("projection", "projection_blend", "operation", "data_type", "blend_type"):
            if hasattr(nd, attr):
                try:
                    setattr(c, attr, getattr(nd, attr))
                except Exception:
                    pass
        if nd.type == "TEX_IMAGE":
            c.image = nd.image
        for i, inp in enumerate(nd.inputs):
            if hasattr(inp, "default_value"):
                try:
                    c.inputs[i].default_value = inp.default_value
                except Exception:
                    pass
        mapping[nd.name] = c
    for lk in m.node_tree.links:
        if lk.to_node.type == "OUTPUT_MATERIAL":
            if lk.to_socket.name == "Surface":
                g.links.new(mapping[lk.from_node.name].outputs[lk.from_socket.name], go.inputs[0])
            continue
        fs = mapping[lk.from_node.name].outputs[[o.identifier for o in lk.from_node.outputs].index(lk.from_socket.identifier)]
        ts = mapping[lk.to_node.name].inputs[[i.identifier for i in lk.to_node.inputs].index(lk.to_socket.identifier)]
        g.links.new(fs, ts)
    return g


def terrain(name="Terrain", size=400, res=200, height=6.0, noise_scale=0.012, flat_r=14.0, seed=1, mat=None,
            peaks=None):
    """Snowy ground: flat clearing of radius flat_r around origin, rising into hills; optional
    list of big peaks [(x, y, radius, height)]."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=res, y_subdivisions=res, size=size)
    t = bpy.context.active_object; t.name = name
    rnd = random.Random(seed)
    from mathutils import noise
    off = Vector((rnd.random() * 100, rnd.random() * 100, 0))
    for v in t.data.vertices:
        p = v.co
        r = math.hypot(p.x, p.y)
        k = max(0.0, min(1.0, (r - flat_r) / (flat_r * 2.5)))
        h = noise.fractal((p * noise_scale) + off, 0.6, 2.1, 6) * height * k * k
        h += k * k * height * 0.6
        if peaks:
            for (px, py, pr, ph) in peaks:
                d = math.hypot(p.x - px, p.y - py)
                if d < pr:
                    f = 1 - d / pr
                    h += ph * (f ** 1.6) * (0.85 + 0.3 * noise.noise((p * 0.05) + off))
        p.z = h
    for pl in t.data.polygons:
        pl.use_smooth = True
    sd = t.modifiers.new("S", "SUBSURF"); sd.levels = 0; sd.render_levels = 1
    if mat:
        t.data.materials.append(mat)
    return t


def snowfall(name="Snow", count=6000, area=(60, 60), z=18, frames=(1, 720), wind=(1.5, 0.5), size=0.012, seed=3):
    """Falling snow as a particle system on a plane above the camera area."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, z))
    em = bpy.context.active_object; em.name = name + "_emit"
    em.scale = (area[0], area[1], 1)
    em.hide_render = False
    ps = em.modifiers.new(name, "PARTICLE_SYSTEM").particle_system
    st = ps.settings
    st.count = count; st.frame_start = frames[0] - 300; st.frame_end = frames[1]
    st.lifetime = 400; st.emit_from = "FACE"; st.use_rotations = True
    st.normal_factor = 0.0; st.factor_random = 0.2
    st.effector_weights.gravity = 0.04
    st.render_type = "OBJECT"
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=size, location=(0, 0, -50))
    flake = bpy.context.active_object; flake.name = name + "_flake"
    flake.data.materials.append(_mat_flake())
    st.instance_object = flake; st.particle_size = 1.0; st.size_random = 0.6
    em.show_instancer_for_render = False
    ps.seed = seed
    # wind
    bpy.ops.object.effector_add(type="WIND", location=(0, 0, z))
    wd = bpy.context.active_object; wd.name = name + "_wind"
    wd.rotation_euler = (math.pi / 2, 0, math.atan2(wind[1], wind[0]) + math.pi / 2)
    wd.field.strength = math.hypot(*wind) * 0.6; wd.field.noise = 1.5
    em.display_type = "WIRE"
    return em


def _mat_flake():
    m = bpy.data.materials.get("Flake")
    if m:
        return m
    m = bpy.data.materials.new("Flake"); m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (1, 1, 1, 1)
    p.inputs["Emission Color"].default_value = (0.9, 0.95, 1, 1)
    p.inputs["Emission Strength"].default_value = 0.6
    return m


def palace_gate(name="Gate", loc=(0, 6, 0), width=3.2, height=4.6, depth=0.8):
    """Stone gateway of Parvati's abode on Kailash: plinth, steps, carved pillars, lintel, wooden door."""
    stone = pbr("GateStone", "sandstone_blocks_08", 0.6, tint=(0.92, 0.9, 0.88))
    stone2 = pbr("GateStone2", "castle_brick_02_white", 0.5)
    wood = bpy.data.materials.get("DoorWood") or bpy.data.materials.new("DoorWood")
    wood.use_nodes = True
    pw = wood.node_tree.nodes["Principled BSDF"]
    pw.inputs["Base Color"].default_value = (0.16, 0.07, 0.03, 1); pw.inputs["Roughness"].default_value = 0.55
    gold = bpy.data.materials.get("Gold")
    objs = []
    x0, y0, z0 = loc

    def box(n, l, s, m):
        bpy.ops.mesh.primitive_cube_add(location=l)
        o = bpy.context.active_object; o.name = n; o.scale = s
        bev = o.modifiers.new("B", "BEVEL"); bev.width = 0.03; bev.segments = 2
        o.data.materials.append(m); objs.append(o)
        return o
    # the gate is cut into the living rock of Kailash: scanned cliffs either side and behind
    try:
        r1, m1 = model("namaqualand_cliff_01", (x0 - width / 2 - 6.0, y0 + 1.2, z0 - 0.4), (0, 0, 0.15), 1.7, snow=0.7)
        r2, m2 = model("namaqualand_cliff_01", (x0 + width / 2 + 6.0, y0 + 1.5, z0 - 0.4), (0, 0, math.pi - 0.1), 1.7, snow=0.7, inst=m1)
        r3, m3 = model("rock_face_01", (x0, y0 + 5.5, z0 - 0.8), (0, 0, 0), 3.2, snow=0.7)
        model("mountainside", (x0 - 30, y0 + 35, z0 - 2), (0, 0, 0.4), 6.0, snow=0.85, lod=1)
        model("mountainside", (x0 + 34, y0 + 40, z0 - 2), (0, 0, 2.6), 7.0, snow=0.85, lod=1)
        for b_ in range(5):
            model("boulder_01", (x0 + (-1) ** b_ * (width / 2 + 2 + b_ * 1.3), y0 - 2.5 - b_ * 0.9, z0 - 0.2),
                  (0, 0, b_ * 1.1), 0.5 + 0.15 * b_, snow=0.6)
    except Exception as ex:
        print("MODEL FAIL", ex)
        for sx in (-1, 1):
            box(name + "_wall", (x0 + sx * (width / 2 + 3.2), y0 + 0.2, z0 + 2.3), (3.0, depth, 2.3), stone2)
    # plinth + steps
    box(name + "_plinth", (x0, y0 - 0.6, z0 + 0.15), (width / 2 + 1.5, 1.6, 0.15), stone)
    for k in range(3):
        box(name + "_step", (x0, y0 - 2.1 - 0.35 * k, z0 + 0.1 - 0.05 * k), (width / 2 + 0.8 - 0.1 * k, 0.2, 0.1), stone)
    # pillars with base/capital rings
    for sx in (-1, 1):
        px = x0 + sx * (width / 2 + 0.3)
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.32, depth=height, location=(px, y0 - 0.5, z0 + 0.3 + height / 2))
        pl = bpy.context.active_object; pl.name = name + "_pillar"; pl.data.materials.append(stone); objs.append(pl)
        for zz in (0.45, 0.75, height - 0.2, height + 0.05):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.36, minor_radius=0.06, location=(px, y0 - 0.5, z0 + zz))
            r = bpy.context.active_object; r.data.materials.append(gold or stone); objs.append(r)
    # lintel + shikhara-like stepped crown
    box(name + "_lintel", (x0, y0 - 0.45, z0 + height + 0.55), (width / 2 + 0.9, 0.55, 0.32), stone)
    for k in range(4):
        box(name + "_crown", (x0, y0 - 0.2, z0 + height + 1.1 + 0.42 * k), (width / 2 + 0.6 - 0.45 * k, 0.45 - 0.05 * k, 0.21), stone)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.35, location=(x0, y0 - 0.2, z0 + height + 2.95))
    kal = bpy.context.active_object; kal.scale = (1, 1, 1.3); kal.data.materials.append(gold or stone); objs.append(kal)
    # door leaves
    door = []
    for sx in (-1, 1):
        d = box(name + "_door", (x0 + sx * width / 4, y0 + 0.05, z0 + 0.3 + (height - 0.3) / 2), (width / 4 - 0.02, 0.09, (height - 0.3) / 2), wood)
        door.append(d)
        for zz in (0.25, 0.5, 0.75):
            for xx in (0.25, 0.75):
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(x0 + sx * width / 2 * xx, y0 - 0.06, z0 + 0.3 + (height - 0.3) * zz))
                st = bpy.context.active_object; st.data.materials.append(gold or stone); objs.append(st)
    # torches (diyas) flanking the steps
    lights = []
    for sx in (-1, 1):
        bpy.ops.object.light_add(type="POINT", location=(x0 + sx * (width / 2 + 1.0), y0 - 1.6, z0 + 1.6))
        lt = bpy.context.active_object; lt.data.energy = 220; lt.data.color = (1.0, 0.55, 0.2); lt.data.shadow_soft_size = 0.15
        lights.append(lt)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.07, depth=1.5, location=(x0 + sx * (width / 2 + 1.0), y0 - 1.6, z0 + 0.75))
        po = bpy.context.active_object; po.data.materials.append(gold or stone); objs.append(po)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(x0 + sx * (width / 2 + 1.0), y0 - 1.6, z0 + 1.6))
        fl = bpy.context.active_object; fl.scale = (1, 1, 1.8)
        fm = bpy.data.materials.get("Flame") or bpy.data.materials.new("Flame"); fm.use_nodes = True
        fp = fm.node_tree.nodes["Principled BSDF"]
        fp.inputs["Emission Color"].default_value = (1.0, 0.5, 0.12, 1); fp.inputs["Emission Strength"].default_value = 25
        fl.data.materials.append(fm); objs.append(fl)
    return {"objs": objs, "door": door, "lights": lights}


def lightning(name, start, end, frame, dur=3, seed=0, strength=60.0, branches=3):
    """Jagged emissive bolt from start to end visible for `dur` frames at `frame`, with a flash light."""
    rnd = random.Random(seed)
    m = bpy.data.materials.get("Bolt") or bpy.data.materials.new("Bolt")
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (0.7, 0.8, 1, 1)
    p.inputs["Emission Color"].default_value = (0.65, 0.8, 1.0, 1)
    p.inputs["Emission Strength"].default_value = strength
    objs = []
    def bolt(a, b, segs, thick, depth):
        cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
        sp = cu.splines.new("POLY"); sp.points.add(segs)
        a, b = Vector(a), Vector(b)
        L = (b - a).length
        for i in range(segs + 1):
            t = i / segs
            q = a.lerp(b, t)
            if 0 < i < segs:
                q += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.3, 0.3))) * L * 0.06
            sp.points[i].co = (*q, 1)
        cu.bevel_depth = thick; cu.bevel_resolution = 1
        o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
        o.data.materials.append(m); objs.append(o)
        if depth > 0:
            for _ in range(branches):
                k = rnd.randint(2, segs - 2)
                pk = Vector(sp.points[k].co[:3])
                tip = pk + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 0.2))) * L * 0.3
                bolt(pk, tip, max(4, segs // 3), thick * 0.5, depth - 1)
    bolt(start, end, 18, 0.05, 1)
    for o in objs:
        for f, v in ((frame - 1, True), (frame, False), (frame + dur, True)):
            o.hide_render = v; o.keyframe_insert("hide_render", frame=f)
            o.hide_viewport = v; o.keyframe_insert("hide_viewport", frame=f)
    bpy.ops.object.light_add(type="POINT", location=Vector(end) + Vector((0, 0, 2)))
    fl = bpy.context.active_object; fl.name = name + "_flash"; fl.data.color = (0.7, 0.8, 1.0)
    fl.data.shadow_soft_size = 1.0
    for f, e in ((frame - 1, 0), (frame, 8e4), (frame + 1, 3e4), (frame + dur, 1.2e4), (frame + dur + 2, 0)):
        fl.data.energy = e; fl.data.keyframe_insert("energy", frame=f)
    return objs


def camera(name="Cam"):
    sc = bpy.context.scene
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.sensor_width = 36
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = 2.8
    tgt = bpy.data.objects.new(name + "_tgt", None); sc.collection.objects.link(tgt)
    c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    cam.data.dof.focus_object = tgt
    return cam, tgt


def shot(cam, tgt, f0, f1, loc0, aim0, loc1=None, aim1=None, lens=35, lens1=None, fstop=2.8, follow=None,
         follow_bone=None, follow_offset=(0, 0, 0)):
    """Camera move for frames f0..f1 (constant cut at f0). follow=(rig) aims at a bone each frame."""
    loc1 = loc1 or loc0; aim1 = aim1 or aim0; lens1 = lens1 or lens
    for f, L, A, ln in ((f0, loc0, aim0, lens), (f1, loc1, aim1, lens1)):
        cam.location = L; cam.keyframe_insert("location", frame=f)
        tgt.location = A; tgt.keyframe_insert("location", frame=f)
        cam.data.lens = ln; cam.data.keyframe_insert("lens", frame=f)
        cam.data.dof.aperture_fstop = fstop; cam.data.dof.keyframe_insert("aperture_fstop", frame=f)
    for ob in (cam, tgt):
        _interp(ob, f0, "BEZIER")
    _interp(cam.data, f0, "BEZIER")


def _interp(idb, f0, mode):
    ad = idb.animation_data
    if not ad or not ad.action:
        return
    for fc in _fcurves(ad.action):
        for kp in fc.keyframe_points:
            if abs(kp.co.x - f0) < 0.5:
                kp.interpolation = mode


def _fcurves(action):
    if hasattr(action, "fcurves") and len(action.fcurves):
        return action.fcurves
    out = []
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out


def finalize_cuts(cam, tgt, cut_frames):
    """Make camera jumps at cut frames instant: key the previous frame too (constant)."""
    for ob in (cam, tgt, cam.data):
        ad = ob.animation_data
        if not ad or not ad.action:
            continue
        for fc in _fcurves(ad.action):
            kps = sorted(fc.keyframe_points, key=lambda k: k.co.x)
            for i, kp in enumerate(kps):
                if int(round(kp.co.x)) in cut_frames and i > 0:
                    kps[i - 1].interpolation = "CONSTANT" if kps[i - 1].co.x < kp.co.x - 1.5 and False else kps[i - 1].interpolation


def model(name, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, snow=0.0, inst=None, lod=0):
    """Append a Poly Haven model (all its mesh objects) and place it; returns a parent empty.
    snow>0 adds snow on upward-facing surfaces. inst: reuse already-loaded mesh objects (linked dups)."""
    sc = bpy.context.scene
    path = os.path.join(PH, "models", name, name + ".blend")
    if inst is None:
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            names = list(src.objects)
            want = [n for n in names if n.endswith(f"_LOD{lod}")] or [n for n in names if "_LOD" not in n]
            dst.objects = want
        meshes = [o for o in dst.objects if o and o.type == "MESH"]
        if snow:
            for o in meshes:
                for m in o.data.materials:
                    snow_cover(m, snow)
    else:
        meshes = inst
    root = bpy.data.objects.new(name + "_root", None)
    sc.collection.objects.link(root)
    out = []
    for o in meshes:
        c = o if inst is None else o.copy()
        if c.name not in sc.collection.objects:
            sc.collection.objects.link(c)
        c.parent = root
        out.append(c)
    root.location = loc; root.rotation_euler = rot; root.scale = (scale, scale, scale)
    root["meshes"] = [o.name for o in out]
    return root, out


def snow_cover(m, amount=0.6, threshold=0.55):
    """Blend a bright snow BSDF on top of an existing material on up-facing surfaces."""
    if m.get("snowed"):
        return
    nt = m.node_tree; n, l = nt.nodes, nt.links
    out = [x for x in n if x.type == "OUTPUT_MATERIAL"][0]
    if not out.inputs["Surface"].links:
        return
    src = out.inputs["Surface"].links[0].from_socket
    sn = n.new("ShaderNodeBsdfPrincipled")
    sn.inputs["Base Color"].default_value = (0.9, 0.93, 0.98, 1)
    sn.inputs["Roughness"].default_value = 0.55
    sn.inputs["Subsurface Weight"].default_value = 0.2
    sn.inputs["Subsurface Radius"].default_value = (0.4, 0.5, 0.6)
    geo = n.new("ShaderNodeNewGeometry")
    sep = n.new("ShaderNodeSeparateXYZ"); l.new(geo.outputs["Normal"], sep.inputs["Vector"])
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0
    ad = n.new("ShaderNodeMath"); ad.operation = "ADD"
    l.new(sep.outputs["Z"], ad.inputs[0])
    mm = n.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = 0.35
    l.new(nz.outputs["Fac"], mm.inputs[0]); l.new(mm.outputs[0], ad.inputs[1])
    mr = n.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = threshold
    mr.inputs["From Max"].default_value = threshold + 0.15; mr.inputs["To Max"].default_value = amount
    l.new(ad.outputs[0], mr.inputs["Value"])
    mix = n.new("ShaderNodeMixShader")
    l.new(mr.outputs["Result"], mix.inputs["Fac"])
    l.new(src, mix.inputs[1]); l.new(sn.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs["Surface"])
    m["snowed"] = True


def hdri_mix(name_a, name_b, keys, strength=1.0, rot=0.0):
    """World that crossfades HDRI a -> b; keys=[(frame, fac 0..1)]. Returns (background, mix node)."""
    sc = bpy.context.scene
    w = sc.world; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, rot)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    envs = []
    for nm in (name_a, name_b):
        e = nt.nodes.new("ShaderNodeTexEnvironment")
        e.image = bpy.data.images.load(os.path.join(PH, nm + ".hdr"), check_existing=True)
        nt.links.new(mp.outputs["Vector"], e.inputs["Vector"]); envs.append(e)
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    nt.links.new(envs[0].outputs["Color"], mx.inputs[6]); nt.links.new(envs[1].outputs["Color"], mx.inputs[7])
    bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(mx.outputs[2], bg.inputs["Color"]); nt.links.new(bg.outputs[0], out.inputs["Surface"])
    for f, v in keys:
        mx.inputs[0].default_value = v; mx.inputs[0].keyframe_insert("default_value", frame=f)
    w["bg"] = bg.name
    return bg, mx
