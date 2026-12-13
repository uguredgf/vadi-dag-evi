#!/usr/bin/env python3
"""
Vadi Dag Evi - video -> frame sequence builder.

Chains the generated clips into ONE continuous frame sequence:
  1. lodge   : dis cekim, ahsap ev -> teras gundogumu
  2. forest  : teras -> orman patikasi   (hibrit: ilk yarisi 'misty_forest',
                                          son yarisi 'forest_mist')
  3. meadow  : orman -> altin saat cayir
  4. night   : cayir -> yildizli gece

Seams are hidden with a short cross-dissolve (and a warm haze bump when the
two frames do not match exactly).  Output: frames/hd/NNNN.webp (1440x810),
frames/sd/NNNN.webp (960x540), frames/poster.jpg, frames/manifest.json

Usage:  python3 build_frames.py <videos_dir> <out_dir>
Needs:  ffmpeg, numpy, Pillow (with WebP)
"""
import json, os, subprocess, sys, glob
import numpy as np
from PIL import Image

FPS = 18                      # kare/sn (kaydirma icin yeterli, dosya boyutu makul)
CROP = "crop=1856:1044:32:26"  # 16:9, ust/alt siyah bantlari (<=22px) disarida birakir
HD = (1440, 810, 72)           # genislik, yukseklik, WebP kalite
SD = (960, 540, 70)
HAZE = np.array([255, 243, 224], np.float32)

SRC, OUT = sys.argv[1], sys.argv[2]


def find(key):
    m = sorted(glob.glob(os.path.join(SRC, f"*{key}*.mp4")))
    if not m:
        raise SystemExit(f"video bulunamadi: {key}")
    return m[0]


def decode(path, ss=0.0, t=None):
    """ffmpeg -> list of HD RGB uint8 frames at FPS."""
    w, h, _ = HD
    cmd = ["ffmpeg", "-v", "error"]
    if ss:
        cmd += ["-ss", f"{ss}"]
    cmd += ["-i", path]
    if t:
        cmd += ["-t", f"{t}"]
    cmd += ["-vf", f"{CROP},fps={FPS},scale={w}:{h}:flags=lanczos",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    n = len(raw) // (w * h * 3)
    return list(np.frombuffer(raw, np.uint8).reshape(n, h, w, 3))


def blend(a, b, w, haze=0.0):
    out = a.astype(np.float32) * (1 - w) + b.astype(np.float32) * w
    if haze:
        k = haze * np.sin(np.pi * w)
        out = out * (1 - k) + HAZE * k
    return np.clip(out, 0, 255).astype(np.uint8)


# (id, [(file key, start sec, duration sec|None)], overlap frames into the previous scene, haze)
CHAIN = [
    ("lodge",  [("f21bc9cc", 0.0, None)],                                  0, 0.0),
    ("forest", [("6ae5fff3", 0.0, 4.92),   # misty_forest: terastan ormana
                ("01ce8f86", 4.21, None)],            # forest_mist: ormanin sonu
               8, 0.0),
    ("meadow", [("b0bc7909", 0.0, None)],                                  8, 0.0),
    ("night",  [("4a96fcde", 0.0, None)],                                  8, 0.0),
]
INNER_XFADE = 10      # forest icindeki hibrit gecis (kare)
INNER_HAZE = 0.32

os.makedirs(os.path.join(OUT, "hd"), exist_ok=True)
os.makedirs(os.path.join(OUT, "sd"), exist_ok=True)
idx = 0


def write(frame):
    global idx
    idx += 1
    im = Image.fromarray(frame)
    im.save(os.path.join(OUT, "hd", f"{idx:04d}.webp"), "WEBP", quality=HD[2], method=4)
    im.resize(SD[:2], Image.LANCZOS).save(
        os.path.join(OUT, "sd", f"{idx:04d}.webp"), "WEBP", quality=SD[2], method=4)
    if idx == 1:
        im.resize((960, 540), Image.LANCZOS).save(os.path.join(OUT, "poster.jpg"), quality=80)


tail = []          # last K frames of the previous scene, not yet written
scenes = []
for sid, parts, k, haze in CHAIN:
    frames = []
    for key, ss, dur in parts:
        p = find(key)
        seg = decode(p, ss, dur)
        if frames:   # hibrit: iki parcayi birlestir
            X = INNER_XFADE
            head = frames[:-X]
            mix = [blend(frames[-X + i], seg[i], (i + 1) / (X + 1), INNER_HAZE) for i in range(X)]
            frames = head + mix + seg[X:]
        else:
            frames = seg
    start = idx + (0 if not tail else 0)
    # seam with previous scene
    if tail:
        for i in range(k):
            write(blend(tail[i], frames[i], (i + 1) / (k + 1), haze))
        body = frames[k:]
    else:
        body = frames
    keep = 8 if sid != "night" else 0
    for f in (body[:-keep] if keep else body):
        write(f)
    tail = body[-keep:] if keep else []
    scenes.append({"id": sid, "start": None, "end": idx})
    print(sid, "frames so far:", idx, flush=True)

# scene start = previous end (the dissolve belongs to the incoming scene's first frames)
prev = 0
for s in scenes:
    s["start"] = prev
    prev = s["end"]
scenes[-1]["end"] = idx
manifest = {
    "count": idx, "fps": FPS,
    "sets": {"hd": {"w": HD[0], "h": HD[1]}, "sd": {"w": SD[0], "h": SD[1]}},
    "scenes": scenes,
}
json.dump(manifest, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
print("TOPLAM", idx, "kare")
