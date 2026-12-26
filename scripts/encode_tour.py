"""Turn the frames from scripts/record_tour.js into an H.264 MP4 and its poster.

Usage: python3 scripts/encode_tour.py <capture dir> <out.mp4> [width=1280] [crf=23]

Needs ffmpeg with libx264: the FFMPEG environment variable, ffmpeg on the PATH,
or the imageio-ffmpeg package. Pillow writes the poster as WebP.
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
d = pathlib.Path(sys.argv[1]); out = pathlib.Path(sys.argv[2])
width = int(sys.argv[3]) if len(sys.argv) > 3 else 1280
crf = sys.argv[4] if len(sys.argv) > 4 else "23"
meta = json.loads((d / "frames.json").read_text()); frames = meta["frames"]
lines = ["ffconcat version 1.0"]
for i, f in enumerate(frames):
    dur = (frames[i + 1]["t"] - f["t"]) if i + 1 < len(frames) else 1.2
    lines += [f"file 'frames/{f['file']}'", f"duration {max(dur, 0.001):.4f}"]
lines.append(f"file 'frames/{frames[-1]['file']}'")
(d / "concat.txt").write_text("\n".join(lines) + "\n")
cmd = [FF, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(d / "concat.txt"),
       "-vf", f"scale={width}:-2:flags=lanczos,format=yuv420p", "-r", "30", "-fps_mode", "cfr",
       "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-tune", "animation", "-profile:v", "high", "-level", "4.0",
       "-movflags", "+faststart", "-an", str(out)]
subprocess.run(cmd, check=True)
poster_png = d / "poster.png"
subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-i", str(out), "-frames:v", "1", str(poster_png)], check=True)
try:
    from PIL import Image
    with Image.open(poster_png) as image:
        image.convert("RGB").save(out.with_name(out.stem + "-poster.webp"), "WEBP", quality=82, method=6)
except ImportError:
    print("Pillow missing: poster left as PNG at", poster_png)
info = subprocess.run([FF, "-hide_banner", "-i", str(out)], capture_output=True, text=True).stderr
m = re.search(r"Duration: (\d+:\d+:\d+\.\d+).*?\n.*?Video: (.*?)\n", info, re.S)
print(f"{out.name}: {out.stat().st_size/1e6:.2f} MB, duration {m.group(1) if m else '?'}, frames in: {len(frames)}, "
      f"{m.group(2).strip()[:110] if m else ''}")
