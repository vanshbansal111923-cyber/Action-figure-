"""
25-Shot Director, Camera Choreographer & Character Animator.
- Syncs every cut to shots_config.json (1,778 frames @ 24 fps, 720x1280)
- Zero on-screen text or captions
- Switches active environment collection per shot for fast rendering
- Drives push-ins, whip-pans, crash-zooms, Perlin camera shake, poses & VFX
"""
import math
import random
import bpy
from lighting_vfx import keyframe_mood


def _set_vis_tree(obj, visible, frame):
    obj.hide_render = not visible
    obj.hide_viewport = not visible
    obj.keyframe_insert("hide_render", frame=frame)
    for ch in obj.children:
        _set_vis_tree(ch, visible, frame)


def _set_collection_vis(col, visible, frame):
    for obj in col.objects:
        obj.hide_render = not visible
        obj.hide_viewport = not visible
        obj.keyframe_insert("hide_render", frame=frame)


def _setup_camera(scene):
    cam_data = bpy.data.cameras.new("MainCam")
    cam_data.lens = 32.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 150.0
    cam_obj = bpy.data.objects.new("MainCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    target = bpy.data.objects.new("CamTarget", None)
    target.location = (0, 0, 1.55)
    scene.collection.objects.link(target)

    c = cam_obj.constraints.new(type="TRACK_TO")
    c.target = target
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    return cam_obj, target


def _camera_move(cam, target, move_type, f0, f1, shake_amt):
    # Base start/end positions for 9:16 vertical framing
    presets = {
        "low_push_in":   ((0.0, -5.8, 0.9),  (0.0, -3.9, 1.25), (0, 0, 1.55), (0, 0, 1.65), 30.0),
        "orbit_pan":     ((-2.4, -4.8, 1.8), (2.2, -4.6, 1.7),  (0, 0, 1.50), (0, 0, 1.50), 32.0),
        "hero_tilt_up":  ((0.0, -4.6, 0.6),  (0.0, -4.0, 2.2),  (0, 0, 1.10), (0, 0, 1.80), 28.0),
        "whip_pan":      ((-4.5, -5.0, 2.2), (4.5, -4.5, 2.8),  (-1, 2, 2.0), (1, 2, 2.6),  26.0),
        "track_dolly":   ((-1.5, -5.4, 1.6), (1.5, -5.2, 1.8),  (0, 0, 1.55), (0, 0, 1.60), 32.0),
        "crash_zoom":    ((0.0, -6.2, 1.6),  (0.0, -2.7, 1.65), (0, 0, 1.60), (0, 0, 1.68), 35.0),
        "wide_pullback": ((0.0, -4.5, 1.8),  (0.0, -7.8, 2.6),  (0, 1, 1.60), (0, 1, 1.80), 26.0),
        "crane_out":     ((0.0, -4.0, 2.2),  (0.0, -8.5, 4.8),  (0, 3, 2.50), (0, 3, 3.20), 26.0),
        "dolly_in":      ((0.0, -6.0, 1.8),  (0.0, -3.4, 1.75), (0, 1.6, 1.6),(0, 1.6, 1.7),34.0),
        "gentle_drift":  ((-1.2, -5.6, 1.9), (1.2, -5.4, 1.85), (0, 1.5, 1.5),(0, 1.5, 1.5),32.0),
        "slow_push":     ((0.0, -4.8, 1.65), (0.0, -3.5, 1.68), (0, 0, 1.58), (0, 0, 1.62), 36.0),
        "macro_board":   ((-0.5, -0.6, 2.1), (0.4, -0.35, 2.1), (-0.2, 2.2, 2.1), (0.2, 2.2, 2.1), 45.0),
        "dutch_push":    ((1.2, -5.0, 1.3),  (0.4, -3.0, 1.7),  (0, 0.2, 1.5),(0, 0.2, 1.6),28.0),
        "explosion_cam": ((0.0, -4.2, 1.4),  (0.0, -6.8, 2.2),  (0, 0.5, 1.6),(0, 0.5, 1.8),24.0),
        "track_arc":     ((-3.2, -4.8, 1.6), (3.2, -4.8, 1.9),  (0, 0.5, 1.5),(0, 0.5, 1.5),28.0),
        "low_dolly":     ((0.0, -5.8, 0.7),  (0.0, -3.2, 1.4),  (0, 0.5, 1.5),(0, 0.5, 1.8),28.0),
        "snap_impact":   ((0.0, -5.4, 1.7),  (0.0, -2.8, 1.85), (0, 0.8, 1.7),(0, 0.8, 1.85),32.0),
        "shatter_orbit": ((-2.2, -2.4, 1.9), (2.2, -2.4, 1.8),  (0, 0.0, 1.8),(0, 0.0, 1.8),38.0),
        "tilt_up_sky":   ((0.0, -5.5, 0.9),  (0.0, -5.2, 1.8),  (0, 4.0, 1.0),(0, 7.5, 6.2),26.0),
        "push_steve":    ((0.0, -4.6, 1.6),  (0.0, -2.5, 1.72), (0, 0.0, 1.6),(0, 0.0, 1.68),38.0),
        "high_pull_up":  ((0.0, -3.5, 2.6),  (0.0, -6.5, 5.2),  (0, 0.5, 1.0),(0, 1.0, 1.2),30.0),
        "finale_push":   ((0.0, -6.2, 1.6),  (0.0, -3.4, 1.85), (0, 1.8, 1.6),(0, 2.2, 1.85),32.0),
    }
    p0, p1, t0, t1, lens = presets.get(move_type, presets["low_push_in"])

    cam.data.lens = lens
    cam.data.keyframe_insert("lens", frame=f0)

    cam.location = p0
    cam.keyframe_insert("location", frame=f0)
    cam.location = p1
    cam.keyframe_insert("location", frame=f1)

    target.location = t0
    target.keyframe_insert("location", frame=f0)
    target.location = t1
    target.keyframe_insert("location", frame=f1)

    # Procedural decaying impact camera shake
    if shake_amt > 0.01 and (f1 - f0) > 6:
        rng = random.Random(f0 * 13)
        for step in range(2, min(14, f1 - f0 - 1), 2):
            f = f0 + step
            frac = (f - f0) / max(1, (f1 - f0))
            decay = (1.0 - step / 14.0) * shake_amt * 0.35
            bx = p0[0] + (p1[0] - p0[0]) * frac + rng.uniform(-decay, decay)
            by = p0[1] + (p1[1] - p0[1]) * frac + rng.uniform(-decay, decay) * 0.5
            bz = p0[2] + (p1[2] - p0[2]) * frac + rng.uniform(-decay, decay)
            cam.location = (bx, by, bz)
            cam.keyframe_insert("location", frame=f)


def _pose_characters(chars, active_names, action, f0, f1):
    # Hide inactive characters cleanly at f0
    for cname, rig in chars.items():
        vis = cname in active_names
        _set_vis_tree(rig["root"], vis, f0)
        if not vis:
            continue

        root = rig["root"]
        arm_l = rig["arm_L"]
        arm_r = rig["arm_R"]
        head = rig["head"]

        # Default hero placement
        idx = active_names.index(cname)
        if len(active_names) == 1:
            x_pos, y_pos, z_pos = 0.0, 0.0, 0.0
        elif len(active_names) == 2:
            x_pos = -0.95 if idx == 0 else 0.95
            y_pos, z_pos = (0.0, 0.0)
        else:
            x_pos = (-1.6 + idx * 1.6)
            y_pos = 1.6 if idx > 0 else -0.4
            z_pos = 0.0

        if cname == "loki" and action in ("loki_watch_throne", "doom_rips_heart"):
            x_pos, y_pos, z_pos = (0.0, 1.8, 0.65)
        if cname == "doom" and action == "finale_throne":
            x_pos, y_pos, z_pos = (0.0, 2.3, 0.7)
        if cname == "sam" and action == "sam_hover_nod":
            z_pos = 0.85

        root.location = (x_pos, y_pos, z_pos)
        root.rotation_euler = (0, 0, 0)
        root.keyframe_insert("location", frame=f0)
        root.keyframe_insert("rotation_euler", frame=f0)

        # Action-specific arm/head animation beats
        arm_l.rotation_euler = (0, 0, 0)
        arm_r.rotation_euler = (0, 0, 0)
        head.rotation_euler = (0, 0, 0)
        arm_l.keyframe_insert("rotation_euler", frame=f0)
        arm_r.keyframe_insert("rotation_euler", frame=f0)
        head.keyframe_insert("rotation_euler", frame=f0)

        mid = (f0 + f1) // 2
        if action in ("steve_raise_shield", "steve_quantum_hold") and cname == "steve":
            arm_l.rotation_euler = (math.radians(-78), 0, math.radians(-18))
            arm_l.keyframe_insert("rotation_euler", frame=mid)
        elif action == "doom_wipes_kangs" and cname == "doom":
            arm_l.rotation_euler = (math.radians(-92), 0, math.radians(-15))
            arm_r.rotation_euler = (math.radians(-92), 0, math.radians(15))
            arm_l.keyframe_insert("rotation_euler", frame=mid)
            arm_r.keyframe_insert("rotation_euler", frame=mid)
        elif action == "doom_wipes_steve" and cname == "doom":
            arm_r.rotation_euler = (math.radians(-88), 0, 0)
            arm_r.keyframe_insert("rotation_euler", frame=mid)
        elif action == "steve_kneels" and cname == "steve":
            root.location = (x_pos, y_pos, -0.42)
            head.rotation_euler = (math.radians(28), 0, 0)
            root.keyframe_insert("location", frame=mid)
            head.keyframe_insert("rotation_euler", frame=mid)
        else:
            # Subtle alive breathing / hover motion
            root.location = (x_pos, y_pos, z_pos + 0.10)
            head.rotation_euler = (0, 0, math.radians(8 if idx % 2 == 0 else -8))
            root.keyframe_insert("location", frame=mid)
            head.keyframe_insert("rotation_euler", frame=mid)


def _animate_vfx(vfx, action, f0, f1):
    show_green = action in ("doom_wrong_cut", "doom_slam_console", "doom_wipes_kangs", "city_rifts_open", "doom_wipes_steve")
    show_shock = action in ("reactor_explode", "doom_rips_heart", "battleworld_rise")
    show_barrier = action == "walker_blocked"
    show_heart = action == "doom_rips_heart"
    show_card = action == "tva_card_shatter"

    _set_vis_tree(vfx["green_lightning"], show_green, f0)
    _set_vis_tree(vfx["shockwave"], show_shock, f0)
    _set_vis_tree(vfx["red_barrier"], show_barrier, f0)
    _set_vis_tree(vfx["world_heart"], show_heart, f0)
    _set_vis_tree(vfx["tva_card"], show_card, f0)

    if show_shock:
        ring = vfx["shockwave"]
        ring.scale = (0.2, 0.2, 0.2)
        ring.keyframe_insert("scale", frame=f0)
        ring.scale = (4.8, 4.8, 1.4)
        ring.keyframe_insert("scale", frame=f1)

    if show_card:
        rng = random.Random(909)
        for ch in vfx["tva_card"].children:
            orig = tuple(ch.location)
            ch.keyframe_insert("location", frame=f0)
            ch.location = (orig[0] + rng.uniform(-1.8, 1.8), orig[1] + rng.uniform(-1.2, 1.2), orig[2] + rng.uniform(-1.2, 1.5))
            ch.keyframe_insert("location", frame=f1)


def direct_all_shots(scene, cfg, envs, chars, lights, vfx):
    fps = cfg["fps"]
    scene.render.fps = fps
    scene.frame_start = 1
    scene.frame_end = cfg["total_frames"]

    cam, target = _setup_camera(scene)

    for shot in cfg["shots"]:
        f0 = max(1, int(round(shot["start_s"] * fps)) + 1)
        f1 = min(cfg["total_frames"], max(f0 + 2, int(round(shot["end_s"] * fps))))

        # Toggle active environment collection only
        for env_name, col in envs.items():
            _set_collection_vis(col, env_name == shot["env"], f0)

        keyframe_mood(lights, f0, shot["mood"])
        _camera_move(cam, target, shot["camera"], f0, f1, shot["shake"])
        _pose_characters(chars, shot["chars"], shot["action"], f0, f1)
        _animate_vfx(vfx, shot["action"], f0, f1)

    # Make all visibility & cut keyframes CONSTANT where appropriate (avoid drifting between shots)
    print(f"[DIRECTOR] Choreographed {len(cfg['shots'])} shots across {cfg['total_frames']} frames (ZERO captions/text).")
