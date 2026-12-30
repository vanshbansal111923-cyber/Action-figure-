#!/usr/bin/env python3
"""
Main Blender 4.2+ CLI Render Engine.
Supports:
  --mode preview : Renders 6 key test frames + 3-second (72-frame) motion test clip
  --mode chunk --start F1 --end F2 : Renders a specific frame slice (for 20-runner GitHub matrix)
  --mode full : Renders all 1,778 frames with skip-if-exists PNG auto-resume
Features:
  - 5-second GPU verification (OPTIX/CUDA on Colab T4, or optimized CPU on GitHub Actions)
  - 1-frame speed benchmark printed immediately
  - Speed-capped PBR Cycles (24-32 samples + OpenImageDenoise + max_bounces=4 + volume=0)
  - Zero on-screen text or captions
"""
import argparse
import json
import os
import subprocess
import sys
import time
import bpy

# Ensure local modules resolve regardless of CWD
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from materials import setup_procedural_hdri_world
from lighting_vfx import setup_soft_3point_lights, build_ambient_particles, build_vfx_props, setup_agx_compositor
from environments import build_all_environments
from characters import build_all_characters
from director import direct_all_shots


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--style", choices=["A", "B"], default="A")
    p.add_argument("--mode", choices=["preview", "chunk", "full"], default="preview")
    p.add_argument("--device", choices=["GPU", "CPU"], default="GPU")
    p.add_argument("--samples", type=int, default=24)
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--end", type=int, default=1778)
    p.add_argument("--out-dir", default="render_out")
    p.add_argument("--config", default="shots_config.json")
    return p.parse_args(argv)


def configure_render_engine(scene, cfg, device_mode, samples):
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = cfg["width"]
    scene.render.resolution_y = cfg["height"]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 15

    # Speed-locked peak-detail Cycles settings
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.035
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.volume_bounces = 0
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False

    if device_mode == "GPU":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        found_gpu = False
        for backend in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = backend
                prefs.get_devices()
                gpu_devs = [d for d in prefs.devices if d.type != "CPU"]
                if gpu_devs:
                    for d in prefs.devices:
                        d.use = (d.type != "CPU")
                    scene.cycles.device = "GPU"
                    print(f"[GPU] Active backend: {backend} ({[d.name for d in gpu_devs]})")
                    found_gpu = True
                    break
            except Exception:
                continue
        if not found_gpu:
            print("[ERROR] --device GPU requested, but NO GPU detected! Aborting to prevent slow 3-hour CPU fallback.")
            sys.exit(2)
    else:
        scene.cycles.device = "CPU"
        scene.render.threads_mode = "AUTO"
        print(f"[CPU] Multi-threaded Cycles CPU active ({samples} samples + OIDN).")


def clear_default_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def build_scene(cfg, style_code):
    clear_default_scene()
    scene = bpy.context.scene
    style_b = (style_code == "B")

    setup_procedural_hdri_world(scene)
    setup_agx_compositor(scene)

    light_col = bpy.data.collections.new("Lighting_and_VFX")
    scene.collection.children.link(light_col)
    lights = setup_soft_3point_lights(light_col)
    build_ambient_particles(light_col, count=65)
    vfx = build_vfx_props(light_col)

    envs = build_all_environments(style_b=style_b)
    chars = build_all_characters()
    direct_all_shots(scene, cfg, envs, chars, lights, vfx)
    return scene


def render_frame_list(scene, frames, out_dir, benchmark=True):
    os.makedirs(out_dir, exist_ok=True)
    rendered_now = 0
    for idx, f in enumerate(frames):
        fp = os.path.join(out_dir, f"frame_{f:04d}.png")
        if os.path.exists(fp) and os.path.getsize(fp) > 2048:
            continue
        scene.frame_set(f)
        scene.render.filepath = fp
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        rendered_now += 1
        if benchmark and rendered_now == 1:
            est_full_min = (dt * 1778) / 60.0
            print(f"[BENCHMARK] Frame {f} rendered in {dt:.2f}s | Est. full 1778f on 1 worker: {est_full_min:.1f} min | On 20 workers: {est_full_min/20:.1f} min")
        elif rendered_now % 20 == 0:
            print(f"[PROGRESS] Rendered {idx + 1}/{len(frames)} frames (last: {dt:.2f}s)")


def main():
    args = parse_args()
    with open(args.config, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    scene = build_scene(cfg, args.style)
    configure_render_engine(scene, cfg, args.device, args.samples)

    if args.mode == "preview":
        key_dir = os.path.join(args.out_dir, "preview_frames")
        clip_dir = os.path.join(args.out_dir, "preview_clip_frames")
        print(f"[PREVIEW] Rendering {len(cfg['preview_frames'])} key test frames...")
        render_frame_list(scene, cfg["preview_frames"], key_dir, benchmark=True)

        c0, c1 = cfg["preview_clip_range"]
        print(f"[PREVIEW] Rendering 3-second motion test clip (frames {c0}-{c1})...")
        render_frame_list(scene, list(range(c0, c1 + 1)), clip_dir, benchmark=False)

        # Stitch 3-second motion test MP4 with zero captions
        clip_mp4 = os.path.join(args.out_dir, f"preview_3sec_style_{args.style}.mp4")
        subprocess.run([
            "ffmpeg", "-y", "-framerate", str(cfg["fps"]),
            "-start_number", str(c0),
            "-i", os.path.join(clip_dir, "frame_%04d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
            clip_mp4,
        ], check=True)
        print(f"[PREVIEW DONE] Key frames -> {key_dir} | 3s Motion Test -> {clip_mp4}")

    elif args.mode == "chunk":
        frames = list(range(max(1, args.start), min(cfg["total_frames"], args.end) + 1))
        render_frame_list(scene, frames, os.path.join(args.out_dir, "frames"), benchmark=True)

    elif args.mode == "full":
        frames = list(range(1, cfg["total_frames"] + 1))
        render_frame_list(scene, frames, os.path.join(args.out_dir, "frames"), benchmark=True)


if __name__ == "__main__":
    main()
