"""
Style A: Stylized Action-Figure PBR Character Builder (~4.5 heads tall).
Multi-part articulated figures with beveled armor plates, pauldrons,
clearcoated helmets/masks, expressive cartoon eye-swap rig, capes, and iconic props.
"""
import math
import bpy
from materials import make_pbr_metal, make_pbr_cloth_or_skin, make_emissive


def _link_only(obj, col):
    col.objects.link(obj)
    if obj.name in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.unlink(obj)


def _part(name, prim, loc, scale, mat, parent, col, rot=(0, 0, 0), bevel=0.025, smooth=True):
    if prim == "cube":
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    elif prim == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.5, location=loc, rotation=rot)
    elif prim == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.5, depth=1.0, location=loc, rotation=rot)
    elif prim == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.5, depth=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    if bevel > 0 and prim in ("cube", "cyl"):
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    obj.parent = parent
    _link_only(obj, col)
    return obj


def _build_action_figure(name, palette, col, cape=False, hood=False, mask=False, shield=False, wings=False, horns=False, hologram=False):
    root = bpy.data.objects.new(f"Char_{name}", None)
    col.objects.link(root)

    if hologram:
        m_main = make_emissive(f"Mat_{name}_Holo", (0.15, 0.72, 1.0), strength=4.2)
        m_sec = m_main
        m_metal = m_main
        m_skin = m_main
        m_eye = make_emissive(f"Mat_{name}_Eye", (0.7, 0.96, 1.0), strength=8.0)
    else:
        m_main = make_pbr_cloth_or_skin(f"Mat_{name}_Main", palette["main"], roughness=0.42, sss=0.05)
        m_sec = make_pbr_metal(f"Mat_{name}_Sec", palette["sec"], roughness=0.22, metallic=0.88, clearcoat=0.35)
        m_metal = make_pbr_metal(f"Mat_{name}_Metal", palette["metal"], roughness=0.18, metallic=0.96, clearcoat=0.45)
        m_skin = make_pbr_cloth_or_skin(f"Mat_{name}_Skin", palette.get("skin", (0.85, 0.65, 0.52)), roughness=0.52, sss=0.22)
        m_eye = make_emissive(f"Mat_{name}_Eye", palette.get("eye", (0.95, 0.98, 1.0)), strength=5.5)

    # Legs + Armored Boots
    for side, sx in (("L", -0.22), ("R", 0.22)):
        _part(f"{name}_Leg_{side}", "cyl", (sx, 0, 0.45), (0.24, 0.24, 0.75), m_main, root, col, bevel=0.02)
        _part(f"{name}_Boot_{side}", "cube", (sx, -0.05, 0.14), (0.26, 0.36, 0.28), m_metal, root, col, bevel=0.04)

    # Torso + Belt + Chest Armor Grid
    _part(f"{name}_Pelvis", "cube", (0, 0, 0.88), (0.62, 0.36, 0.24), m_metal, root, col, bevel=0.03)
    _part(f"{name}_Torso", "cube", (0, 0, 1.32), (0.76, 0.44, 0.72), m_main, root, col, bevel=0.05)
    _part(f"{name}_ChestPlate", "cube", (0, -0.21, 1.38), (0.62, 0.12, 0.48), m_sec, root, col, bevel=0.03)

    # Articulated Arms + Pauldrons + Gauntlets
    arms = {}
    for side, sx in (("L", -0.52), ("R", 0.52)):
        arm_pivot = bpy.data.objects.new(f"{name}_ArmPivot_{side}", None)
        arm_pivot.location = (sx, 0, 1.58)
        arm_pivot.parent = root
        col.objects.link(arm_pivot)
        _part(f"{name}_Pauldron_{side}", "sphere", (0, 0, 0.04), (0.34, 0.34, 0.28), m_metal, arm_pivot, col, bevel=0)
        _part(f"{name}_Arm_{side}", "cyl", (0, 0, -0.34), (0.20, 0.20, 0.62), m_main, arm_pivot, col, bevel=0.02)
        _part(f"{name}_Gauntlet_{side}", "cyl", (0, 0, -0.62), (0.24, 0.24, 0.28), m_metal, arm_pivot, col, bevel=0.02)
        arms[side] = arm_pivot

    # Head + Eyes + Mask/Hood/Horns
    head_pivot = bpy.data.objects.new(f"{name}_HeadPivot", None)
    head_pivot.location = (0, 0, 1.92)
    head_pivot.parent = root
    col.objects.link(head_pivot)

    _part(f"{name}_Head", "sphere", (0, 0, 0), (0.50, 0.48, 0.54), m_metal if mask else m_skin, head_pivot, col, bevel=0)
    for side, ex in (("L", -0.10), ("R", 0.10)):
        _part(f"{name}_Eye_{side}", "sphere", (ex, -0.22, 0.04), (0.11, 0.06, 0.08), m_eye, head_pivot, col, bevel=0)

    if hood:
        _part(f"{name}_Hood", "sphere", (0, 0.04, 0.04), (0.64, 0.62, 0.66), m_main, head_pivot, col, bevel=0)
    if horns:
        for sx, rz in ((-0.22, 0.35), (0.22, -0.35)):
            _part(f"{name}_Horn_{sx}", "cone", (sx, -0.08, 0.42), (0.12, 0.12, 0.65), m_metal, head_pivot, col, rot=(-0.25, rz, 0), bevel=0)
    if cape:
        _part(f"{name}_Cape", "cube", (0, 0.30, 1.05), (0.95, 0.08, 1.48), m_main, root, col, rot=(0.14, 0, 0), bevel=0.03)
    if shield:
        m_red = make_pbr_metal("Mat_ShieldRed", (0.78, 0.08, 0.09), roughness=0.16, metallic=0.95, clearcoat=0.6)
        m_sil = make_pbr_metal("Mat_ShieldSilver", (0.88, 0.90, 0.94), roughness=0.14, metallic=0.98, clearcoat=0.6)
        m_blu = make_pbr_metal("Mat_ShieldBlue", (0.06, 0.18, 0.62), roughness=0.18, metallic=0.92, clearcoat=0.6)
        sh_root = bpy.data.objects.new(f"{name}_Shield", None)
        sh_root.location = (-0.16, -0.18, -0.58)
        sh_root.parent = arms["L"]
        col.objects.link(sh_root)
        _part(f"{name}_ShOuter", "cyl", (0, 0, 0), (0.82, 0.82, 0.06), m_red, sh_root, col, rot=(math.radians(90), 0, 0), bevel=0.015)
        _part(f"{name}_ShMid", "cyl", (0, -0.02, 0), (0.62, 0.62, 0.06), m_sil, sh_root, col, rot=(math.radians(90), 0, 0), bevel=0.01)
        _part(f"{name}_ShCore", "cyl", (0, -0.04, 0), (0.36, 0.36, 0.06), m_blu, sh_root, col, rot=(math.radians(90), 0, 0), bevel=0.01)
    if wings:
        for side, sx, rz in (("L", -0.85, -0.25), ("R", 0.85, 0.25)):
            _part(f"{name}_Wing_{side}", "cube", (sx, 0.28, 1.45), (1.35, 0.06, 0.55), m_sec, root, col, rot=(0.15, rz, 0), bevel=0.02)

    return {"root": root, "head": head_pivot, "arm_L": arms["L"], "arm_R": arms["R"]}


def build_all_characters():
    col = bpy.data.collections.new("Characters_StyleA")
    bpy.context.scene.collection.children.link(col)
    chars = {}

    chars["steve"] = _build_action_figure(
        "Steve", {"main": (0.06, 0.16, 0.48), "sec": (0.72, 0.12, 0.14), "metal": (0.78, 0.80, 0.85), "eye": (0.95, 0.98, 1.0)},
        col, shield=True,
    )
    chars["sam"] = _build_action_figure(
        "Sam", {"main": (0.18, 0.20, 0.25), "sec": (0.76, 0.12, 0.14), "metal": (0.82, 0.84, 0.88), "skin": (0.32, 0.20, 0.14), "eye": (1.0, 0.35, 0.20)},
        col, wings=True,
    )
    chars["walker"] = _build_action_figure(
        "Walker", {"main": (0.08, 0.10, 0.22), "sec": (0.55, 0.10, 0.12), "metal": (0.52, 0.55, 0.60), "eye": (1.0, 0.95, 0.85)},
        col,
    )
    chars["loki"] = _build_action_figure(
        "Loki", {"main": (0.04, 0.28, 0.14), "sec": (0.85, 0.68, 0.18), "metal": (0.92, 0.74, 0.20), "eye": (0.20, 1.0, 0.45)},
        col, cape=True, horns=True,
    )
    chars["victor"] = _build_action_figure(
        "Victor", {"main": (0.08, 0.26, 0.14), "sec": (0.68, 0.70, 0.75), "metal": (0.76, 0.78, 0.82), "eye": (0.95, 0.95, 1.0)},
        col, cape=True,
    )
    chars["doom"] = _build_action_figure(
        "Doom", {"main": (0.03, 0.32, 0.12), "sec": (0.74, 0.78, 0.82), "metal": (0.82, 0.85, 0.88), "eye": (0.25, 1.0, 0.45)},
        col, cape=True, hood=True, mask=True,
    )
    chars["reed_holo"] = _build_action_figure(
        "ReedHolo", {"main": (0.1, 0.5, 1.0), "sec": (0.1, 0.5, 1.0), "metal": (0.1, 0.5, 1.0)},
        col, hologram=True,
    )
    chars["kang_1"] = _build_action_figure(
        "Kang1", {"main": (0.18, 0.08, 0.42), "sec": (0.08, 0.48, 0.26), "metal": (0.16, 0.55, 0.95), "eye": (0.35, 0.92, 1.0)},
        col, mask=True,
    )
    chars["kang_2"] = _build_action_figure(
        "Kang2", {"main": (0.18, 0.08, 0.42), "sec": (0.08, 0.48, 0.26), "metal": (0.16, 0.55, 0.95), "eye": (0.35, 0.92, 1.0)},
        col, mask=True,
    )
    return chars
