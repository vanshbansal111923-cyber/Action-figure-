"""
High-Detail Modular 3D Environments (5 Switchable Collections).
Each environment includes beveled architecture, planar-reflective floors,
depth framing props, and emissive accents—kept cleanly separated per collection
so only 1 environment evaluates per shot for maximum render speed.
"""
import math
import random
import bpy
from materials import (
    make_pbr_metal,
    make_pbr_cloth_or_skin,
    make_emissive,
    make_planar_reflective_floor,
    make_chalkboard_material,
    make_ink_outline_material,
)


def _link_only(obj, col):
    col.objects.link(obj)
    if obj.name in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.unlink(obj)


def _apply_bevel(obj, width=0.04, segments=2):
    mod = obj.modifiers.new(name="Bevel", type="BEVEL")
    mod.width = width
    mod.segments = segments


def _maybe_outline(obj, style_b=False, thickness=0.025):
    if not style_b:
        return
    ink = make_ink_outline_material()
    if len(obj.data.materials) == 0:
        return
    obj.data.materials.append(ink)
    sol = obj.modifiers.new(name="InkOutline", type="SOLIDIFY")
    sol.thickness = thickness
    sol.offset = 1.0
    sol.use_flip_normals = True
    sol.material_offset = len(obj.data.materials) - 1


def _new_collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def build_all_environments(style_b=False):
    envs = {}

    mat_steel = make_pbr_metal("Mat_EnvSteel", (0.28, 0.32, 0.38), roughness=0.22, metallic=0.92)
    mat_dark_stone = make_pbr_cloth_or_skin("Mat_DarkStone", (0.09, 0.10, 0.13), roughness=0.62, sss=0.0, bump_strength=0.25)
    mat_gold = make_pbr_metal("Mat_EnvGold", (0.88, 0.68, 0.18), roughness=0.18, metallic=0.98, clearcoat=0.4)
    mat_cyan = make_emissive("Mat_EnvCyan", (0.12, 0.88, 1.0), strength=7.5)
    mat_green = make_emissive("Mat_EnvGreen", (0.10, 1.0, 0.38), strength=8.5)
    mat_amber = make_emissive("Mat_EnvAmber", (1.0, 0.62, 0.14), strength=7.5)
    mat_planet = make_pbr_cloth_or_skin("Mat_Planet", (0.22, 0.38, 0.62), roughness=0.45, sss=0.05, bump_strength=0.18, scale=8.0)

    # 1. QUANTUM LAB & 2023 AVENGERS HQ (Shots 1-3, 5-7)
    col_q = _new_collection("Env_quantum_lab")
    bpy.ops.mesh.primitive_plane_add(size=28, location=(0, 2, 0))
    floor_q = bpy.context.active_object
    floor_q.name = "Q_PlanarFloor"
    floor_q.data.materials.append(make_planar_reflective_floor("Mat_LabFloor", (0.08, 0.10, 0.14), (0.02, 0.03, 0.05), 8.0, 0.07))
    _link_only(floor_q, col_q)

    # Concentric Quantum Pad rings
    for r, h, mat in [(2.6, 0.18, mat_steel), (2.25, 0.22, mat_cyan), (1.7, 0.24, mat_steel), (1.25, 0.26, mat_cyan)]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r, depth=h, location=(0, 0, h * 0.5))
        ring = bpy.context.active_object
        ring.data.materials.append(mat)
        _apply_bevel(ring, 0.02, 2)
        _link_only(ring, col_q)

    # Framing lab pillars + glowing strips
    for sx in (-4.2, 4.2):
        for sy in (2.5, 6.5):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, sy, 3.8))
            pil = bpy.context.active_object
            pil.scale = (0.55, 0.55, 3.8)
            pil.data.materials.append(mat_steel)
            _apply_bevel(pil, 0.04, 2)
            _maybe_outline(pil, style_b)
            _link_only(pil, col_q)

            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * 0.92, sy - 0.3, 3.8))
            strip = bpy.context.active_object
            strip.scale = (0.08, 0.08, 3.4)
            strip.data.materials.append(mat_cyan)
            _link_only(strip, col_q)
    envs["quantum_lab"] = col_q

    # 2. COSMIC YGGDRASIL & END OF TIME CITADEL (Shots 4, 8-9, 17-20)
    col_c = _new_collection("Env_cosmic_tree")
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=4.8, depth=0.4, location=(0, 1.5, -0.2))
    plat = bpy.context.active_object
    plat.data.materials.append(make_planar_reflective_floor("Mat_CosmicPlatform", (0.05, 0.06, 0.09), (0.08, 0.45, 0.25), 5.0, 0.08))
    _link_only(plat, col_c)

    # Floating obsidian stairs
    for i in range(8):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -3.5 + i * 0.75, -0.4 + i * 0.14))
        st = bpy.context.active_object
        st.scale = (1.6 - i * 0.05, 0.32, 0.08)
        st.data.materials.append(mat_dark_stone)
        _apply_bevel(st, 0.02, 1)
        _link_only(st, col_c)

    # Glowing Yggdrasil timeline branches (beveled curves)
    rng = random.Random(55)
    for b_idx in range(10):
        cd = bpy.data.curves.new(f"Branch_{b_idx}", type="CURVE")
        cd.dimensions = "3D"
        cd.bevel_depth = 0.075
        cd.bevel_resolution = 3
        sp = cd.splines.new("BEZIER")
        sp.bezier_points.add(3)
        ang = (b_idx / 10.0) * math.pi * 2.0
        for p_idx in range(4):
            t = p_idx / 3.0
            rad = 0.4 + t * 4.5
            pt = sp.bezier_points[p_idx]
            pt.co = (math.cos(ang) * rad * 0.9, 3.8 + math.sin(ang) * 1.2, 0.3 + t * 6.5)
            pt.handle_left_type = "AUTO"
            pt.handle_right_type = "AUTO"
        b_obj = bpy.data.objects.new(f"Ygg_Branch_{b_idx}", cd)
        b_obj.data.materials.append(mat_green if b_idx % 3 != 0 else mat_amber)
        col_c.objects.link(b_obj)

    # Loki's Golden Throne + distant planet
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 2.2, 1.3))
    throne = bpy.context.active_object
    throne.scale = (1.1, 0.85, 1.4)
    throne.data.materials.append(mat_gold)
    _apply_bevel(throne, 0.05, 2)
    _maybe_outline(throne, style_b)
    _link_only(throne, col_c)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=4.2, location=(-3.5, 14.0, 5.5))
    planet = bpy.context.active_object
    planet.data.materials.append(mat_planet)
    _link_only(planet, col_c)
    envs["cosmic_tree"] = col_c

    # 3. EARTH-828 SUNLIT STREET (Shot 10)
    col_e = _new_collection("Env_earth_828")
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 4, 0))
    grass = bpy.context.active_object
    grass.data.materials.append(make_pbr_cloth_or_skin("Mat_Grass828", (0.14, 0.42, 0.16), roughness=0.78, sss=0.1))
    _link_only(grass, col_e)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 4, 0.03))
    road = bpy.context.active_object
    road.scale = (2.2, 14.0, 0.03)
    road.data.materials.append(make_pbr_cloth_or_skin("Mat_Walk828", (0.45, 0.42, 0.38), roughness=0.72, sss=0.0))
    _link_only(road, col_e)

    mat_house = make_pbr_cloth_or_skin("Mat_House828", (0.78, 0.68, 0.56), roughness=0.65, sss=0.0)
    mat_roof = make_pbr_cloth_or_skin("Mat_Roof828", (0.42, 0.16, 0.14), roughness=0.6, sss=0.0)
    for sx in (-4.2, 4.2):
        for sy in (2.5, 7.5):
            bpy.ops.mesh.primitive_cube_add(size=2.4, location=(sx, sy, 1.2))
            h_obj = bpy.context.active_object
            h_obj.data.materials.append(mat_house)
            _apply_bevel(h_obj, 0.04, 2)
            _maybe_outline(h_obj, style_b)
            _link_only(h_obj, col_e)

            bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.0, depth=1.5, location=(sx, sy, 3.15), rotation=(0, 0, math.radians(45)))
            rf = bpy.context.active_object
            rf.data.materials.append(mat_roof)
            _maybe_outline(rf, style_b)
            _link_only(rf, col_e)
    envs["earth_828"] = col_e

    # 4. DOOM'S CASTLE LAB + 3D CHALKBOARD + REACTOR (Shots 11-16)
    col_d = _new_collection("Env_doom_lab")
    bpy.ops.mesh.primitive_plane_add(size=26, location=(0, 2, 0))
    d_floor = bpy.context.active_object
    d_floor.data.materials.append(make_planar_reflective_floor("Mat_DoomFloor", (0.04, 0.07, 0.06), (0.01, 0.02, 0.015), 6.0, 0.08))
    _link_only(d_floor, col_d)

    # 3D Chalkboard prop (Shot 13 macro target)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 2.2, 2.1), rotation=(math.radians(90), 0, 0))
    board = bpy.context.active_object
    board.name = "Prop_DoomChalkboard"
    board.scale = (3.4, 1.7, 1.0)
    board.data.materials.append(make_chalkboard_material())
    _link_only(board, col_d)

    # Reactor Core + Spinning Coils behind lab
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.95, depth=4.5, location=(0.0, 5.2, 2.25))
    core = bpy.context.active_object
    core.name = "Prop_ReactorCore"
    core.data.materials.append(mat_green)
    _link_only(core, col_d)

    for z_ring in (1.1, 2.2, 3.3):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.45, minor_radius=0.12, location=(0.0, 5.2, z_ring))
        coil = bpy.context.active_object
        coil.data.materials.append(mat_steel)
        _link_only(coil, col_d)
        coil.keyframe_insert("rotation_euler", frame=1)
        coil.rotation_euler = (math.radians(360), math.radians(180), 0)
        coil.keyframe_insert("rotation_euler", frame=1778)

    # Gothic columns + green braziers
    for sx in (-3.6, 3.6):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.45, depth=7.5, location=(sx, 3.5, 3.75))
        gcol = bpy.context.active_object
        gcol.data.materials.append(mat_dark_stone)
        _link_only(gcol, col_d)

        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.35, location=(sx * 0.72, 2.0, 1.45))
        flame = bpy.context.active_object
        flame.data.materials.append(mat_green)
        _link_only(flame, col_d)
    envs["doom_lab"] = col_d

    # 5. EARTH-616 WET CITY & BATTLEWORLD CITADEL (Shots 21-25)
    col_c616 = _new_collection("Env_city_616")
    bpy.ops.mesh.primitive_plane_add(size=32, location=(0, 5, 0))
    wet_st = bpy.context.active_object
    wet_st.data.materials.append(make_planar_reflective_floor("Mat_WetStreet", (0.03, 0.035, 0.05), (0.015, 0.02, 0.025), 10.0, 0.04))
    _link_only(wet_st, col_c616)

    for sx in (-4.8, 4.8):
        for sy in (1.5, 5.5, 9.5):
            h = 6.0 + (sy * 0.5)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, sy, h * 0.5))
            bldg = bpy.context.active_object
            bldg.scale = (2.2, 2.2, h * 0.5)
            bldg.data.materials.append(mat_dark_stone)
            _apply_bevel(bldg, 0.05, 1)
            _link_only(bldg, col_c616)

            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * 0.76, sy, h * 0.55))
            win = bpy.context.active_object
            win.scale = (0.06, 1.6, h * 0.35)
            win.data.materials.append(mat_amber)
            _link_only(win, col_c616)

    # Sky Rift Ring
    bpy.ops.mesh.primitive_torus_add(major_radius=3.8, minor_radius=0.22, location=(0, 9.0, 7.5), rotation=(math.radians(78), 0, 0))
    rift = bpy.context.active_object
    rift.data.materials.append(mat_green)
    _link_only(rift, col_c616)
    envs["city_616"] = col_c616

    # 6. BATTLEWORLD THRONE HALL (Shots 22-25)
    col_bw = _new_collection("Env_battleworld")
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 3, 0))
    bw_floor = bpy.context.active_object
    bw_floor.data.materials.append(make_planar_reflective_floor("Mat_BWFloor", (0.04, 0.09, 0.06), (0.06, 0.55, 0.25), 5.0, 0.06))
    _link_only(bw_floor, col_bw)

    # Emerald throne carpet
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.5, 0.02))
    carpet = bpy.context.active_object
    carpet.scale = (1.6, 8.0, 0.02)
    carpet.data.materials.append(make_pbr_cloth_or_skin("Mat_BWCarpet", (0.03, 0.34, 0.14), roughness=0.65, sss=0.05))
    _link_only(carpet, col_bw)

    # Battleworld Golden Sunburst Throne
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 2.8, 1.5))
    bw_throne = bpy.context.active_object
    bw_throne.scale = (1.2, 0.9, 1.6)
    bw_throne.data.materials.append(mat_dark_stone)
    _apply_bevel(bw_throne, 0.05, 2)
    _link_only(bw_throne, col_bw)

    for k in range(9):
        ang = math.radians(-64 + k * 16)
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.14, depth=2.6, location=(math.sin(ang) * 1.4, 3.3, 2.4 + math.cos(ang) * 1.1), rotation=(0, ang, 0))
        spike = bpy.context.active_object
        spike.data.materials.append(mat_gold)
        _link_only(spike, col_bw)

    # Giant Doom Citadel Pillars + Floating Planet
    for sx in (-3.8, 3.8):
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.55, depth=8.5, location=(sx, 4.5, 4.25))
        p = bpy.context.active_object
        p.data.materials.append(mat_steel)
        _link_only(p, col_bw)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=5.0, location=(3.0, 16.0, 6.2))
    bw_planet = bpy.context.active_object
    bw_planet.data.materials.append(mat_planet)
    _link_only(bw_planet, col_bw)
    envs["battleworld"] = col_bw

    return envs
