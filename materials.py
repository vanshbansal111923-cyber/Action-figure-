"""
High-Detail Procedural PBR Material Library (Blender 4.2+ LTS Compatible).
Includes:
- Micro-detail Noise/Voronoi Bump + Roughness maps
- AO Edge-Wear metallic masks + Clearcoat on armor/helmets
- Subsurface Scattering on skin/cloth
- Planar-reflective tiled floors & wet city streets
- Procedural Cosmic Nebula + Starfield HDRI World shader
- Inverted-hull black ink outline material (for Style B Chibi-Toon)
- Diegetic 3D chalkboard texture (2.0024 vs 2.0023)
"""
import os
import bpy
from PIL import Image, ImageDraw, ImageFont


def _set_input(node, names, value):
    if isinstance(names, str):
        names = [names]
    for name in names:
        if name in node.inputs:
            node.inputs[name].default_value = value
            return


def make_pbr_metal(name, base_color, roughness=0.22, metallic=0.92, clearcoat=0.35, wear=0.18):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_input(bsdf, "Metallic", metallic)
    _set_input(bsdf, ["Coat Weight", "Clearcoat"], clearcoat)
    _set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.12)

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 42.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.35
    ao.inputs["Color"].default_value = (*base_color, 1.0)

    mix_wear = nt.nodes.new("ShaderNodeMix")
    mix_wear.data_type = "RGBA"
    mix_wear.blend_type = "MIX"
    mix_wear.inputs["Factor"].default_value = wear
    dark_col = (base_color[0] * 0.45, base_color[1] * 0.45, base_color[2] * 0.45, 1.0)
    mix_wear.inputs["A"].default_value = dark_col
    mix_wear.inputs["B"].default_value = (*base_color, 1.0)

    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.inputs["From Min"].default_value = 0.25
    rough_map.inputs["From Max"].default_value = 0.75
    rough_map.inputs["To Min"].default_value = max(0.05, roughness - 0.08)
    rough_map.inputs["To Max"].default_value = min(0.85, roughness + 0.12)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.015

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(ao.outputs["AO"], mix_wear.inputs["Factor"])
    nt.links.new(mix_wear.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], rough_map.inputs["Value"])
    nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_pbr_cloth_or_skin(name, base_color, roughness=0.58, sss=0.15, bump_strength=0.10, scale=28.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_input(bsdf, "Base Color", (*base_color, 1.0))
    _set_input(bsdf, "Roughness", roughness)
    _set_input(bsdf, ["Subsurface Weight", "Subsurface"], sss)
    _set_input(bsdf, ["Subsurface Scale"], 0.04)

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 6.0

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.01

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_emissive(name, color, strength=6.0, fresnel_boost=True):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength

    if fresnel_boost:
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.35
        mult = nt.nodes.new("ShaderNodeMath")
        mult.operation = "MULTIPLY"
        add = nt.nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        add.inputs[1].default_value = 0.55
        nt.links.new(lw.outputs["Facing"], add.inputs[0])
        nt.links.new(add.outputs["Value"], mult.inputs[0])
        mult.inputs[1].default_value = strength
        nt.links.new(mult.outputs["Value"], em.inputs["Strength"])

    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_planar_reflective_floor(name, base_color=(0.06, 0.08, 0.11), grout_color=(0.015, 0.02, 0.03), tile_scale=6.0, roughness=0.09):
    """Glossy planar-reflective tiled floor with subtle smudge & tile-grout roughness."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_input(bsdf, "Metallic", 0.25)
    _set_input(bsdf, ["Coat Weight", "Clearcoat"], 0.85)
    _set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], roughness)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = tile_scale
    brick.inputs["Mortar Size"].default_value = 0.018
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Color1"].default_value = (*base_color, 1.0)
    brick.inputs["Color2"].default_value = (base_color[0] * 1.2, base_color[1] * 1.2, base_color[2] * 1.2, 1.0)
    brick.inputs["Mortar"].default_value = (*grout_color, 1.0)

    smudge = nt.nodes.new("ShaderNodeTexNoise")
    smudge.inputs["Scale"].default_value = 3.5
    smudge.inputs["Detail"].default_value = 6.0

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = roughness
    rmap.inputs["To Max"].default_value = roughness + 0.14

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.02

    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], smudge.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(smudge.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_ink_outline_material(name="Mat_InkOutline"):
    """Pure black backface-culled ink outline material for Style B (Chibi-Toon)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.008, 0.008, 0.012, 1.0)
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_chalkboard_material(out_dir="build_textures"):
    """Generates a crisp 3D prop texture showing Doom's 2.0024 vs 2.0023 equation."""
    os.makedirs(out_dir, exist_ok=True)
    tex_path = os.path.abspath(os.path.join(out_dir, "doom_chalkboard.png"))
    img = Image.new("RGB", (1024, 512), (16, 28, 22))
    draw = ImageDraw.Draw(img)

    # Subtle chalk dust streaks
    for i in range(0, 1024, 16):
        draw.line([(i, 0), (i + 40, 512)], fill=(22, 36, 29), width=2)
    draw.rectangle([14, 14, 1010, 498], outline=(90, 105, 95), width=6)

    try:
        font_lg = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 78)
        font_md = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 38)
    except Exception:
        font_lg = ImageFont.load_default()
        font_md = ImageFont.load_default()

    draw.text((70, 55), "DIMENSIONAL FLUX CONSTANT:", fill=(210, 230, 220), font=font_md)
    draw.text((70, 145), "2.0024", fill=(255, 70, 70), font=font_lg)
    draw.line([(65, 195), (390, 195)], fill=(255, 70, 70), width=8)
    draw.text((430, 160), "!=  2.0023", fill=(110, 255, 165), font=font_lg)
    draw.text((70, 300), "ERROR DELTA: +0.0001  ->  CORE OVERLOAD", fill=(255, 175, 95), font=font_md)
    draw.text((70, 380), "E = mc^2 * (Omega / 2.0024)", fill=(180, 210, 195), font=font_md)
    img.save(tex_path)

    mat = bpy.data.materials.new("Mat_Chalkboard")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_input(bsdf, "Roughness", 0.85)
    _set_input(bsdf, ["Emission Strength"], 1.4)

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(tex_path)

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def setup_procedural_hdri_world(scene):
    """Creates a rich procedural cosmic nebula + starfield HDRI world shader."""
    world = bpy.data.worlds.new("World_CosmicHDRI")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.55

    tc = nt.nodes.new("ShaderNodeTexCoord")
    nebula = nt.nodes.new("ShaderNodeTexNoise")
    nebula.inputs["Scale"].default_value = 2.8
    nebula.inputs["Detail"].default_value = 8.0
    nebula.inputs["Roughness"].default_value = 0.65

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = (0.012, 0.015, 0.045, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.58)
    e_mid.color = (0.09, 0.03, 0.22, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.04, 0.28, 0.36, 1.0)

    stars = nt.nodes.new("ShaderNodeTexVoronoi")
    stars.inputs["Scale"].default_value = 140.0
    star_ramp = nt.nodes.new("ShaderNodeValToRGB")
    star_ramp.color_ramp.elements[0].position = 0.0
    star_ramp.color_ramp.elements[0].color = (1.0, 0.98, 0.95, 1.0)
    star_ramp.color_ramp.elements[1].position = 0.07
    star_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)

    add_col = nt.nodes.new("ShaderNodeMix")
    add_col.data_type = "RGBA"
    add_col.blend_type = "ADD"
    add_col.inputs["Factor"].default_value = 0.9

    nt.links.new(tc.outputs["Generated"], nebula.inputs["Vector"])
    nt.links.new(tc.outputs["Generated"], stars.inputs["Vector"])
    nt.links.new(nebula.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(stars.outputs["Distance"], star_ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], add_col.inputs["A"])
    nt.links.new(star_ramp.outputs["Color"], add_col.inputs["B"])
    nt.links.new(add_col.outputs["Result"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return bg
