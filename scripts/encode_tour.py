"""Turn the frames from scripts/record_tour.js into the two H.264 renditions and the poster.

Usage: python3 scripts/encode_tour.py <capture dir> static/videos/portfolio/<name>.mp4

Writes <name>.mp4 (1728 px wide, H.264 High profile level 4.1, which every
phone decodes in hardware), <name>-hd.mp4 (3840 px wide, for large sharp
screens; see static/js/main.js for how one is chosen) and <name>-poster.webp
(1920 px wide, the first frame). Set TOUR_WIDTHS="1728,3840" or
TOUR_CRF="22,23" (one value per width) to change the sizes or quality.

Needs ffmpeg with libx264: the FFMPEG environment variable, ffmpeg on the PATH,
or the imageio-ffmpeg package. Pillow writes the poster.
"""
import json, os, pathlib, re, shutil, subprocess, sys


def find_ffmpeg():
    if os.environ.get("FFMPEG"):
        return os.environ["FFMPEG"]
    if shutil.which("ffmpeg"):
        return shutil.which("ffmpeg")
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        sys.exit("ffmpeg not found: set FFMPEG, install ffmpeg, or pip install imageio-ffmpeg")


FF = find_ffmpeg()
d = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2])
widths = [int(w) for w in os.environ.get("TOUR_WIDTHS", "1728,3840").split(",")]
# One CRF per width. Screen recordings stay crisp at these values, and the
# scrolling sections, which are expensive for H.264, keep to a sensible size.
crfs = os.environ.get("TOUR_CRF", "22,23").split(",")
crfs = (crfs * len(widths))[: len(widths)] if len(crfs) < len(widths) else crfs
meta = json.loads((d / "frames.json").read_text())
frames = meta["frames"]
speed = float(meta.get("speed", 1) or 1)  # frames captured in slow motion are played back faster

lines = ["ffconcat version 1.0"]
for i, f in enumerate(frames):
    dur = (frames[i + 1]["t"] - f["t"]) / speed if i + 1 < len(frames) else 1.2
    lines += [f"file 'frames/{f['file']}'", f"duration {max(dur, 0.001):.4f}"]
lines.append(f"file 'frames/{frames[-1]['file']}'")
(d / "concat.txt").write_text("\n".join(lines) + "\n")


def encode(width, target, crf):
    # Standard definition keeps to level 4.1 so phones decode it in hardware;
    # the HD rendition lets x264 pick the level (5.2 for 3840x2400 at 30 fps).
    # The rate cap only trims bursts while a long table scrolls past.
    level = ["-level", "4.1"] if width <= 1920 else []
    cap = ["-maxrate", "3M", "-bufsize", "6M"] if width <= 1920 else ["-maxrate", "7M", "-bufsize", "14M"]
    cmd = [FF, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(d / "concat.txt"),
           "-vf", f"scale={width}:-2:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p",
           "-r", "30", "-fps_mode", "cfr",
           "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), *cap, "-tune", "animation", "-profile:v", "high", *level,
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
           "-movflags", "+faststart", "-an", str(target)]
    subprocess.run(cmd, check=True)
    info = subprocess.run([FF, "-hide_banner", "-i", str(target)], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+:\d+:\d+\.\d+).*?\n.*?Video: (.*?)\n", info, re.S)
    print(f"{target.name}: {target.stat().st_size/1e6:.2f} MB, duration {m.group(1) if m else '?'}, "
          f"{m.group(2).strip()[:120] if m else ''}")


for i, width in enumerate(widths):
    encode(width, out if width == widths[0] else out.with_name(f"{out.stem}-hd{out.suffix}"), crfs[i])

try:
    from PIL import Image
    with Image.open(d / "frames" / frames[0]["file"]) as image:
        image = image.convert("RGB")
        poster_width = min(1920, image.width)
        poster = image.resize((poster_width, round(image.height * poster_width / image.width)), Image.LANCZOS)
        target = out.with_name(out.stem + "-poster.webp")
        poster.save(target, "WEBP", quality=82, method=6)
        print(f"{target.name}: {target.stat().st_size/1e3:.0f} KB, {poster.width}x{poster.height}")
except ImportError:
    print("Pillow missing: no poster written")
print(f"frames in: {len(frames)}, source {meta.get('viewport')} x{meta.get('scale', 1)}, speed {speed}")
