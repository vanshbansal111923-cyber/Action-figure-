"""
Peak-Detailing Lighting, 3-Layer Particle Systems, VFX & AgX Compositor.
- Soft Area Light 3-point + high-intensity colored Rim Light rig
- Fast ambient stardust + action sparks + explosion/shatter debris (no slow raymarched volumes)
- Blender 4.2+ AgX Color Management + Fog Glow Bloom + subtle Vignette
"""
import math
import random
import bpy
from materials import make_emissive


MOOD_PRESETS = {
    "heroic_cyan":    {"key": (0.85, 0.94, 1.0),  "rim": (0.15, 0.85, 1.0),  "fill": (0.25, 0.35, 0.55), "energy": 650, "rim_e": 1400},
    "amber_cyan":     {"key": (1.0, 0.72, 0.42),  "rim": (0.15, 0.88, 1.0),  "fill": (0.25, 0.30, 0.45), "energy": 600, "rim_e": 1350},
    "heroic_gold":    {"key": (1.0, 0.90, 0.72),  "rim": (1.0, 0.78, 0.25),  "fill": (0.35, 0.45, 0.65), "energy": 780, "rim_e": 1500},
    "gold_cosmic":    {"key": (1.0, 0.85, 0.45),  "rim": (0.95, 0.70, 0.18), "fill": (0.22, 0.18, 0.45), "energy": 550, "rim_e": 1500},
    "bright_sky":     {"key": (1.0, 0.96, 0.90),  "rim": (0.40, 0.75, 1.0),  "fill": (0.55, 0.68, 0.85), "energy": 900, "rim_e": 1100},
    "crimson_alert":  {"key": (1.0, 0.32, 0.25),  "rim": (1.0, 0.10, 0.12),  "fill": (0.20, 0.10, 0.18), "energy": 650, "rim_e": 1600},
    "emerald_cosmic": {"key": (0.45, 1.0, 0.65),  "rim": (0.10, 1.0, 0.45),  "fill": (0.18, 0.20, 0.45), "energy": 620, "rim_e": 1650},
    "golden_hour":    {"key": (1.0, 0.78, 0.48),  "rim": (1.0, 0.62, 0.28),  "fill": (0.45, 0.55, 0.75), "energy": 820, "rim_e": 1150},
    "warm_lab":       {"key": (1.0, 0.88, 0.72),  "rim": (0.45, 0.80, 1.0),  "fill": (0.35, 0.38, 0.48), "energy": 680, "rim_e": 950},
    "doom_emerald":   {"key": (0.55, 1.0, 0.62),  "rim": (0.08, 1.0, 0.32),  "fill": (0.12, 0.18, 0.25), "energy": 650, "rim_e": 1900},
    "doom_crimson":   {"key": (1.0, 0.45, 0.40),  "rim": (0.10, 1.0, 0.38),  "fill": (0.14, 0.16, 0.22), "energy": 620, "rim_e": 1500},
    "fire_blast":     {"key": (1.0, 0.52, 0.12),  "rim": (1.0, 0.85, 0.25),  "fill": (0.85, 0.25, 0.08), "energy": 1400,"rim_e": 2200},
    "doom_blue":      {"key": (0.35, 0.75, 1.0),  "rim": (0.12, 1.0, 0.38),  "fill": (0.14, 0.22, 0.38), "energy": 700, "rim_e": 1700},
    "purple_cosmic":  {"key": (0.72, 0.48, 1.0),  "rim": (0.15, 1.0, 0.48),  "fill": (0.20, 0.12, 0.35), "energy": 600, "rim_e": 1650},
    "doom_gold":      {"key": (1.0, 0.82, 0.35),  "rim": (0.12, 1.0, 0.42),  "fill": (0.22, 0.20, 0.35), "energy": 850, "rim_e": 2000},
    "amber_void":     {"key": (1.0, 0.62, 0.18),  "rim": (1.0, 0.45, 0.10),  "fill": (0.10, 0.12, 0.20), "energy": 600, "rim_e": 1400},
    "battleworld":    {"key": (0.85, 0.95, 0.78), "rim": (0.15, 1.0, 0.38),  "fill": (0.22, 0.25, 0.35), "energy": 780, "rim_e": 1850},
    "cold_tragedy":   {"key": (0.55, 0.72, 0.95), "rim": (0.18, 0.92, 0.55), "fill": (0.15, 0.22, 0.35), "energy": 520, "rim_e": 1350},
}


def setup_soft_3point_lights(collection):
    """Creates soft-shadow Area Light rig (Key, Fill, High-Intensity Rim)."""
    def _make_area(name, loc, rot, size, energy, color):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.shape = "RECTANGLE"
        ldata.size = size
        ldata.size_y = size * 1.4
        ldata.energy = energy
        ldata.color = color
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        lobj.location = loc
        lobj.rotation_euler = rot
        collection.objects.link(lobj)
        return lobj

    key = _make_area("Light_Key", (4.5, -5.0, 5.8), (math.radians(52), 0, math.radians(38)), 3.2, 700, (1.0, 0.95, 0.9))
    fill = _make_area("Light_Fill", (-5.2, -3.5, 3.6), (math.radians(65), 0, math.radians(-52)), 4.5, 220, (0.3, 0.45, 0.7))
    rim = _make_area("Light_Rim", (0.0, 5.5, 4.8), (math.radians(122), 0, 0), 3.0, 1500, (0.15, 0.95, 0.5))
    return {"key": key, "fill": fill, "rim": rim}


def keyframe_mood(lights, frame, mood_name):
    p = MOOD_PRESETS.get(mood_name, MOOD_PRESETS["heroic_cyan"])
    for k, col_key, e_val in [
        ("key", "key", p["energy"]),
        ("fill", "fill", p["energy"] * 0.30),
        ("rim", "rim", p["rim_e"]),
    ]:
        ldata = lights[k].data
        ldata.color = p[col_key]
        ldata.energy = e_val
        ldata.keyframe_insert(data_path="color", frame=frame)
        ldata.keyframe_insert(data_path="energy", frame=frame)


def build_ambient_particles(collection, count=75):
    """Fast procedural floating cosmic dust / ember motes (mesh instances, zero volume slowdown)."""
    rng = random.Random(101)
    mat_cyan = make_emissive("Mat_ParticleCyan", (0.35, 0.95, 1.0), strength=5.0)
    mat_gold = make_emissive("Mat_ParticleGold", (1.0, 0.75, 0.25), strength=6.0)
    mat_green = make_emissive("Mat_ParticleGreen", (0.15, 1.0, 0.42), strength=6.5)
    mats = [mat_cyan, mat_gold, mat_green]

    parent = bpy.data.objects.new("VFX_AmbientParticles", None)
    collection.objects.link(parent)

    for i in range(count):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(0.02, 0.055))
        obj = bpy.context.active_object
        obj.name = f"Mote_{i:03d}"
        obj.data.materials.append(mats[i % 3])
        x = rng.uniform(-7.0, 7.0)
        y = rng.uniform(-4.0, 8.0)
        z = rng.uniform(0.3, 6.5)
        obj.location = (x, y, z)
        obj.parent = parent
        collection.objects.link(obj)
        bpy.context.scene.collection.objects.unlink(obj)

        # Gentle continuous float
        obj.keyframe_insert("location", frame=1)
        obj.location = (x + rng.uniform(-0.8, 0.8), y + rng.uniform(-0.5, 0.5), z + rng.uniform(0.6, 1.8))
        obj.keyframe_insert("location", frame=1778)
    return parent


def build_lightning_bolt(name, start_pt, end_pt, mat, collection, segments=8, jitter=0.35, radius=0.045, seed=7):
    rng = random.Random(seed)
    curve_data = bpy.data.curves.new(name=name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = 2
    spline = curve_data.splines.new("POLY")
    spline.points.add(segments)
    for i in range(segments + 1):
        t = i / segments
        px = start_pt[0] + (end_pt[0] - start_pt[0]) * t
        py = start_pt[1] + (end_pt[1] - start_pt[1]) * t
        pz = start_pt[2] + (end_pt[2] - start_pt[2]) * t
        if 0 < i < segments:
            px += rng.uniform(-jitter, jitter)
            py += rng.uniform(-jitter, jitter)
            pz += rng.uniform(-jitter, jitter)
        spline.points[i].co = (px, py, pz, 1.0)
    obj = bpy.data.objects.new(name, curve_data)
    obj.data.materials.append(mat)
    collection.objects.link(obj)
    return obj


def build_vfx_props(collection):
    """Builds reusable VFX props: Lightning arcs, Shockwave ring, World Heart, TVA Keycard shards."""
    mat_green = make_emissive("Mat_VFX_Green", (0.12, 1.0, 0.35), strength=11.0)
    mat_gold = make_emissive("Mat_VFX_Gold", (1.0, 0.78, 0.20), strength=12.0)
    mat_red = make_emissive("Mat_VFX_Red", (1.0, 0.14, 0.12), strength=10.0)
    mat_orange = make_emissive("Mat_VFX_Orange", (1.0, 0.48, 0.08), strength=11.0)

    vfx = {}

    # 1) Green lightning barrage (Shots 12, 14, 17, 21, 23)
    bolts_root = bpy.data.objects.new("VFX_GreenLightning", None)
    collection.objects.link(bolts_root)
    for i in range(5):
        b = build_lightning_bolt(
            f"Bolt_G_{i}",
            (0.0, -0.3, 1.7),
            (-2.8 + i * 1.4, 3.8, 0.8 + (i % 3) * 0.9),
            mat_green, collection, seed=30 + i,
        )
        b.parent = bolts_root
    vfx["green_lightning"] = bolts_root

    # 2) Shockwave / Blast Ring (Shots 15, 19, 22)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.2, minor_radius=0.14, major_segments=36, minor_segments=12)
    ring = bpy.context.active_object
    ring.name = "VFX_ShockwaveRing"
    ring.data.materials.append(mat_orange)
    ring.location = (0, 0, 1.2)
    collection.objects.link(ring)
    bpy.context.scene.collection.objects.unlink(ring)
    vfx["shockwave"] = ring

    # 3) Red Barrier X (Shot 6)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1.35, depth=0.06, location=(0, -0.8, 1.6), rotation=(math.radians(90), 0, 0))
    barrier = bpy.context.active_object
    barrier.name = "VFX_RedBarrier"
    barrier.data.materials.append(mat_red)
    collection.objects.link(barrier)
    bpy.context.scene.collection.objects.unlink(barrier)
    vfx["red_barrier"] = barrier

    # 4) World Heart Orb (Shot 19)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.38, location=(0, 0.2, 2.0))
    heart = bpy.context.active_object
    heart.name = "VFX_WorldHeart"
    heart.data.materials.append(mat_gold)
    collection.objects.link(heart)
    bpy.context.scene.collection.objects.unlink(heart)
    vfx["world_heart"] = heart

    # 5) TVA Keycard + Shatter Shards (Shot 20)
    card_root = bpy.data.objects.new("VFX_TVAKeycard", None)
    collection.objects.link(card_root)
    rng = random.Random(202)
    for i in range(18):
        bpy.ops.mesh.primitive_cube_add(size=0.18)
        sh = bpy.context.active_object
        sh.name = f"TVA_Shard_{i:02d}"
        sh.scale = (rng.uniform(0.4, 1.2), 0.12, rng.uniform(0.4, 1.3))
        sh.location = ((i % 6 - 2.5) * 0.16, 0.0, 1.8 + (i // 6 - 1.0) * 0.22)
        sh.data.materials.append(mat_orange)
        sh.parent = card_root
        collection.objects.link(sh)
        bpy.context.scene.collection.objects.unlink(sh)
    vfx["tva_card"] = card_root

    return vfx


def setup_agx_compositor(scene):
    """Configures AgX filmic view transform + Fog Glow bloom + subtle vignette."""
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.15

    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()

    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "MEDIUM"
    glare.threshold = 1.4
    glare.size = 7
    glare.mix = 0.0

    # Subtle cinematic vignette via Ellipse Mask + Multiply
    mask = nt.nodes.new("CompositorNodeEllipseMask")
    mask.width = 0.92
    mask.height = 0.92
    blur = nt.nodes.new("CompositorNodeBlur")
    blur.size_x = 180
    blur.size_y = 180
    mix_vig = nt.nodes.new("CompositorNodeMixRGB")
    mix_vig.blend_type = "MULTIPLY"
    mix_vig.inputs["Fac"].default_value = 0.22

    comp = nt.nodes.new("CompositorNodeComposite")

    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(mask.outputs["Mask"], blur.inputs["Image"])
    nt.links.new(glare.outputs["Image"], mix_vig.inputs[1])
    nt.links.new(blur.outputs["Image"], mix_vig.inputs[2])
    nt.links.new(mix_vig.outputs["Image"], comp.inputs["Image"])
