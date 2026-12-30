#!/usr/bin/env python3
"""
Procedural Cinematic SFX Synthesizer & VO Mixer (Pure NumPy + Wave + FFmpeg).
Generates 44.1 kHz stereo SFX synced to every shot in shots_config.json,
with a hard silence drop before Shot 12 and clean ducking under the VO.
"""
import json
import math
import os
import subprocess
import sys
import wave
import numpy as np

SR = 44100


def env_ad(n, attack_s=0.02, decay_pow=2.0):
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)
    a = max(1, int(attack_s * SR))
    env = np.ones(n, dtype=np.float32)
    if a < n:
        env[:a] = np.linspace(0.0, 1.0, a, dtype=np.float32)
        env[a:] = np.linspace(1.0, 0.0, n - a, dtype=np.float32) ** decay_pow
    return env


def synth_sine_sweep(dur, f0, f1, amp=0.5, exp=True):
    n = max(1, int(dur * SR))
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    if exp and f0 > 0 and f1 > 0:
        phase = 2.0 * np.pi * f0 * dur / math.log(f1 / f0) * ((f1 / f0) ** (t / dur) - 1.0)
    else:
        phase = 2.0 * np.pi * (f0 * t + 0.5 * (f1 - f0) * t * t / max(dur, 1e-5))
    return (np.sin(phase) * amp).astype(np.float32)


def synth_noise(dur, amp=0.3, lp_passes=2, seed=42):
    rng = np.random.default_rng(seed)
    n = max(1, int(dur * SR))
    x = rng.uniform(-1.0, 1.0, n).astype(np.float32)
    kernel = np.ones(5, dtype=np.float32) / 5.0
    for _ in range(lp_passes):
        x = np.convolve(x, kernel, mode="same")
    return x * amp


def synth_chord(dur, freqs, amp=0.25):
    n = max(1, int(dur * SR))
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    out = np.zeros(n, dtype=np.float32)
    for i, f in enumerate(freqs):
        out += np.sin(2.0 * np.pi * f * t) * (1.0 / (1.0 + 0.25 * i))
        out += 0.3 * np.sin(2.0 * np.pi * (f * 2.0) * t)
    return out * (amp / max(len(freqs), 1))


def make_cue(cue_name, dur, seed=0):
    n = max(1, int(dur * SR))
    mono = np.zeros(n, dtype=np.float32)

    if cue_name == "riser_chime":
        riser = synth_sine_sweep(dur, 48.0, 220.0, 0.35) * np.linspace(0.1, 1.0, n)
        chime = synth_chord(min(1.2, dur), [523.25, 659.25, 783.99, 1046.5], 0.35) * env_ad(min(n, int(1.2 * SR)), 0.01, 2.5)
        mono += riser
        mono[: len(chime)] += chime
    elif cue_name == "portal_fade":
        mono += synth_chord(dur, [110.0, 165.0, 220.0], 0.28) * np.linspace(1.0, 0.05, n)
        mono += synth_noise(dur, 0.14, 4, seed) * np.linspace(0.8, 0.0, n)
    elif cue_name == "shield_impact":
        sub = synth_sine_sweep(min(1.4, dur), 130.0, 32.0, 0.85) * env_ad(min(n, int(1.4 * SR)), 0.005, 2.2)
        ring = synth_chord(min(1.8, dur), [880.0, 1318.5, 1760.0, 2637.0], 0.4) * env_ad(min(n, int(1.8 * SR)), 0.003, 3.0)
        mono[: len(sub)] += sub
        mono[: len(ring)] += ring
    elif cue_name == "timeline_snap":
        whoosh = synth_noise(dur, 0.35, 3, seed) * env_ad(n, 0.25, 2.0)
        snap = synth_sine_sweep(min(0.4, dur), 900.0, 80.0, 0.65) * env_ad(min(n, int(0.4 * SR)), 0.003, 3.0)
        mono += whoosh
        mono[: len(snap)] += snap
    elif cue_name == "wing_jet":
        mono += synth_noise(dur, 0.25, 3, seed) * env_ad(n, 0.15, 1.4)
        mono += synth_sine_sweep(dur, 140.0, 240.0, 0.2) * env_ad(n, 0.1, 1.8)
    elif cue_name == "barrier_reject":
        thud = synth_sine_sweep(min(0.6, dur), 150.0, 38.0, 0.8) * env_ad(min(n, int(0.6 * SR)), 0.005, 2.5)
        buzz = np.tanh(synth_chord(min(0.7, dur), [95.0, 102.0, 145.0], 0.6) * 2.5) * 0.35 * env_ad(min(n, int(0.7 * SR)), 0.01, 2.0)
        mono[: len(thud)] += thud
        mono[: len(buzz)] += buzz
    elif cue_name == "warm_swell":
        mono += synth_chord(dur, [130.81, 164.81, 196.0, 261.63], 0.35) * np.sin(np.linspace(0, np.pi, n))
    elif cue_name == "shimmer_pad":
        mono += synth_chord(dur, [261.63, 329.63, 392.0, 523.25, 783.99], 0.26) * np.sin(np.linspace(0, np.pi, n))
    elif cue_name == "loki_drone":
        mono += synth_chord(dur, [65.41, 98.0, 155.56], 0.32) * np.sin(np.linspace(0, np.pi, n))
    elif cue_name == "calm_wind":
        mono += synth_noise(dur, 0.12, 8, seed) * np.sin(np.linspace(0, np.pi, n))
        mono += synth_chord(dur, [196.0, 246.94, 293.66], 0.18) * np.sin(np.linspace(0, np.pi, n))
    elif cue_name == "warm_to_silence":
        cut = max(1, int(max(0.2, dur - 0.35) * SR))
        pad = synth_chord(cut / SR, [146.83, 185.0, 220.0], 0.28) * np.linspace(0.6, 1.0, cut)
        mono[:cut] += pad
    elif cue_name == "bass_slam_crack":
        slam = synth_sine_sweep(min(1.6, dur), 160.0, 28.0, 0.95) * env_ad(min(n, int(1.6 * SR)), 0.004, 2.0)
        crack = synth_noise(min(0.45, dur), 0.55, 1, seed) * env_ad(min(n, int(0.45 * SR)), 0.002, 4.0)
        mono[: len(slam)] += slam
        mono[: len(crack)] += crack
    elif cue_name == "clock_glitch":
        for k in range(int(dur * 2)):
            idx = int(k * 0.5 * SR)
            tk = synth_sine_sweep(0.05, 1800.0, 900.0, 0.35) * env_ad(int(0.05 * SR), 0.002, 3.0)
            end = min(n, idx + len(tk))
            mono[idx:end] += tk[: end - idx]
        mono += synth_noise(dur, 0.15, 1, seed) * (np.sin(np.linspace(0, 22 * np.pi, n)) > 0.85)
    elif cue_name == "reactor_surge":
        mono += synth_sine_sweep(dur, 55.0, 420.0, 0.45) * np.linspace(0.2, 1.0, n)
        mono += synth_noise(dur, 0.25, 2, seed) * np.linspace(0.1, 1.0, n)
    elif cue_name == "massive_boom":
        boom = synth_sine_sweep(dur, 120.0, 22.0, 0.98) * env_ad(n, 0.008, 1.6)
        roar = synth_noise(dur, 0.65, 4, seed) * env_ad(n, 0.02, 1.8)
        mono += np.tanh((boom + roar) * 1.4) * 0.8
    elif cue_name == "mask_clank_drone":
        clank = synth_chord(min(0.5, dur), [420.0, 610.0, 980.0], 0.45) * env_ad(min(n, int(0.5 * SR)), 0.003, 3.5)
        mono[: len(clank)] += clank
        mono += synth_chord(dur, [55.0, 82.41, 110.0], 0.32) * env_ad(n, 0.2, 1.2)
    elif cue_name == "lightning_barrage":
        for k in range(4):
            idx = int(k * (dur / 4.2) * SR)
            bolt = synth_noise(0.35, 0.55, 1, seed + k) * env_ad(int(0.35 * SR), 0.003, 3.0)
            zap = synth_sine_sweep(0.35, 700.0, 65.0, 0.45) * env_ad(int(0.35 * SR), 0.003, 2.5)
            end = min(n, idx + len(bolt))
            mono[idx:end] += (bolt + zap)[: end - idx]
    elif cue_name == "heavy_steps_riser":
        for k in range(3):
            idx = int(k * 0.55 * SR)
            step = synth_sine_sweep(0.25, 95.0, 32.0, 0.65) * env_ad(int(0.25 * SR), 0.005, 2.5)
            end = min(n, idx + len(step))
            mono[idx:end] += step[: end - idx]
        mono += synth_sine_sweep(dur, 45.0, 180.0, 0.3) * np.linspace(0.1, 1.0, n)
    elif cue_name == "heart_rip_drop":
        drop = synth_sine_sweep(dur, 180.0, 26.0, 0.95) * env_ad(n, 0.005, 1.9)
        rip = synth_noise(min(0.6, dur), 0.55, 1, seed) * env_ad(min(n, int(0.6 * SR)), 0.01, 2.2)
        mono += drop
        mono[: len(rip)] += rip
    elif cue_name == "crystal_shatter":
        for k in range(10):
            idx = int(k * 0.09 * SR)
            f = 1400.0 + (k * 237.0) % 2400.0
            shard = synth_sine_sweep(0.35, f, f * 0.92, 0.25) * env_ad(int(0.35 * SR), 0.002, 3.8)
            end = min(n, idx + len(shard))
            mono[idx:end] += shard[: end - idx]
    elif cue_name == "rift_thunder":
        mono += synth_noise(dur, 0.45, 5, seed) * env_ad(n, 0.08, 1.6)
        mono += synth_chord(dur, [52.0, 78.0, 104.0], 0.35) * env_ad(n, 0.15, 1.4)
    elif cue_name == "tectonic_impact":
        mono += synth_sine_sweep(dur, 90.0, 24.0, 0.9) * env_ad(n, 0.01, 1.5)
        mono += synth_noise(dur, 0.5, 6, seed) * env_ad(n, 0.05, 1.7)
    elif cue_name == "mind_wipe":
        mono += synth_sine_sweep(dur, 2400.0, 620.0, 0.22) * env_ad(n, 0.1, 1.8)
        mono += synth_noise(dur, 0.3, 3, seed) * env_ad(n, 0.15, 2.0)
    elif cue_name == "shield_drop":
        clatter = synth_chord(min(0.8, dur), [740.0, 1180.0, 1920.0], 0.38) * env_ad(min(n, int(0.8 * SR)), 0.003, 3.2)
        thud = synth_sine_sweep(min(0.5, dur), 110.0, 36.0, 0.6) * env_ad(min(n, int(0.5 * SR)), 0.005, 2.5)
        mono[: len(clatter)] += clatter
        mono[: len(thud)] += thud
    elif cue_name == "final_braaam":
        braam = np.tanh(synth_chord(dur, [46.25, 69.3, 92.5, 138.59], 0.8) * 1.8) * 0.55
        mono += braam * env_ad(n, 0.06, 1.3)

    # Subtle stereo width via slight phase/delay offset
    delay = min(180, n // 4)
    left = mono
    right = np.roll(mono, delay) * 0.96
    return np.stack([left, right], axis=1)


def build_sfx_track(config_path, out_wav):
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    total_samples = int(math.ceil(cfg["duration_seconds"] * SR)) + SR
    mix = np.zeros((total_samples, 2), dtype=np.float32)

    # Subtle continuous dark-cinematic sub-pad (drops out during Shot 11 silence)
    t_all = np.linspace(0.0, total_samples / SR, total_samples, dtype=np.float32)
    bed = (
        0.045 * np.sin(2.0 * np.pi * 55.0 * t_all)
        + 0.03 * np.sin(2.0 * np.pi * 82.41 * t_all)
        + 0.02 * np.sin(2.0 * np.pi * 110.0 * t_all)
    )
    silence_start = int(32.85 * SR)
    silence_end = int(33.20 * SR)
    bed[silence_start:silence_end] = 0.0
    mix[:, 0] += bed
    mix[:, 1] += bed

    for shot in cfg["shots"]:
        s0 = int(shot["start_s"] * SR)
        dur = max(0.25, shot["end_s"] - shot["start_s"])
        cue = make_cue(shot["sfx"], dur, seed=shot["id"] * 17)
        s1 = min(total_samples, s0 + len(cue))
        mix[s0:s1] += cue[: s1 - s0] * 0.55

    peak = float(np.max(np.abs(mix))) + 1e-6
    mix = np.tanh(mix / max(peak, 1.0) * 1.1) * 0.85
    pcm = (np.clip(mix, -1.0, 1.0) * 32767.0).astype(np.int16)

    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"[SFX] Synthesized {out_wav} ({cfg['duration_seconds']:.2f}s)")


def mix_vo_and_sfx(vo_path, sfx_wav, out_m4a):
    if not os.path.exists(vo_path):
        print(f"[WARN] VO not found at {vo_path}; skipping mux.")
        return
    cmd = [
        "ffmpeg", "-y",
        "-i", vo_path,
        "-i", sfx_wav,
        "-filter_complex",
        "[0:a]aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo,volume=1.15[vo];"
        "[1:a]volume=0.42[sfx];"
        "[vo][sfx]amix=inputs=2:duration=first:dropout_transition=0.2,alimiter=limit=0.95[out]",
        "-map", "[out]",
        "-c:a", "aac", "-b:a", "192k",
        out_m4a,
    ]
    subprocess.run(cmd, check=True)
    print(f"[AUDIO] Mixed VO + Python SFX -> {out_m4a}")


if __name__ == "__main__":
    cfg_file = sys.argv[1] if len(sys.argv) > 1 else "shots_config.json"
    vo_file = sys.argv[2] if len(sys.argv) > 2 else "vo.mp3"
    os.makedirs("build_audio", exist_ok=True)
    sfx_wav = "build_audio/sfx_only.wav"
    out_m4a = "build_audio/final_mix.m4a"
    build_sfx_track(cfg_file, sfx_wav)
    mix_vo_and_sfx(vo_file, sfx_wav, out_m4a)
