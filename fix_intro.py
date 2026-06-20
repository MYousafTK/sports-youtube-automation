"""
Fixes for FanOrbit-Intro.mp4:
  1. Remove "KlingAI 3.0 Omni" watermark via delogo inpainting
  2. Fix "FANORIT" -> "FANORBIT" via delogo (erase text) + drawtext (correct text)
  3. Generate Shorts version 1080x1920 with blur background

Outputs:
  assets/FanOrbit-Intro-fixed.mp4        (1920x1080 landscape)
  assets/FanOrbit-Intro-Shorts.mp4       (1080x1920 vertical)

NOTE on centering: animation sweeps left->center by design. Cannot fix cleanly
without black bars. Regenerate in Kling if critical:
  "FanOrbit football channel intro, football with neon green orbit rings,
   logo CENTERED throughout, zooms from small to large in CENTER of frame,
   dark stadium background, cinematic, NO watermarks, 5 seconds, 16:9"
"""

import subprocess
import os

FFMPEG = r"D:\New folder (3)\My Projects\football_automation\.venv\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe"
INPUT  = r"D:\New folder (3)\My Projects\football_automation\assets\FanOrbit-Intro.mp4"
OUTPUT_LANDSCAPE = r"D:\New folder (3)\My Projects\football_automation\assets\FanOrbit-Intro-fixed.mp4"
OUTPUT_SHORTS    = r"D:\New folder (3)\My Projects\football_automation\assets\FanOrbit-Intro-Shorts.mp4"

FONT = "assets/impact.ttf"  # copied here to avoid Windows drive-letter colon in FFmpeg filter parser

# Measured pixel coords (1920x1080 source)
WM_X,   WM_Y,   WM_W,  WM_H  = 1585, 1000, 318, 56   # KlingAI watermark
TEXT_X, TEXT_Y, TEXT_W, TEXT_H = 0, 700, 1920, 340  # full-width strip y=700-1040, covers text regardless of animation position
TEXT_REVEAL_T = 3.8  # seconds when text animates in


def landscape_filter():
    """Watermark removal + FANORIT->FANORBIT fix."""
    # 1. Remove KlingAI watermark via delogo inpainting
    vf = f"delogo=x={WM_X}:y={WM_Y}:w={WM_W}:h={WM_H}:show=0"

    # 2. Cover FANORIT text with grass-colored box (delogo unreliable on animated text)
    #    Grass color sampled from surrounding area: ~#6AA647
    vf += (
        f",drawbox=x={TEXT_X}:y={TEXT_Y}:w={TEXT_W}:h={TEXT_H}"
        f":color=0x0A0A0A:t=fill"
        f":enable=gte(t\\,{TEXT_REVEAL_T})"
    )

    # 3. Draw correct "FANORBIT" text centered over the covered area
    #    Text center y=799, font size 118 → top ≈ y=755
    vf += (
        f",drawtext=fontfile={FONT}:text=FANORBIT"
        f":fontsize=118:fontcolor=0xC6FF00"
        f":x=(w-tw)/2:y=820"
        f":shadowcolor=0x00000099:shadowx=4:shadowy=4"
        f":enable=gte(t\\,{TEXT_REVEAL_T})"
    )
    return vf


def run_landscape():
    vf = landscape_filter()
    cmd = [
        FFMPEG, "-y", "-i", INPUT,
        "-vf", vf,
        "-c:v", "libx264", "-preset", "slow", "-crf", "18",
        "-c:a", "copy",
        OUTPUT_LANDSCAPE,
    ]
    print(f"[landscape] filter: {vf[:120]}...")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode == 0 and os.path.exists(OUTPUT_LANDSCAPE):
        print(f"[landscape] OK  {os.path.getsize(OUTPUT_LANDSCAPE)//1024} KB  ->  {OUTPUT_LANDSCAPE}")
        return True
    print("[landscape] FAILED:", r.stderr[-1500:])
    return False


def run_shorts():
    """Convert fixed landscape intro to 1080x1920 Shorts format.
    Technique: blurred stretched background + 1080x608 foreground centered.
    """
    # Apply all landscape fixes first, then convert to vertical
    lf = landscape_filter()
    shorts_vf = (
        f"{lf},"
        # Split into bg + fg
        "split=2[bg][fg];"
        # bg: stretch to fill 1080x1920, blur heavily (distortion hidden by blur)
        "[bg]scale=1080:1920,boxblur=30:5[blurred];"
        # fg: scale to fit width, preserve AR (1080x608)
        "[fg]scale=1080:-2[main];"
        # Overlay fg centered vertically on blurred bg
        "[blurred][main]overlay=(W-w)/2:(H-h)/2"
    )
    cmd = [
        FFMPEG, "-y", "-i", INPUT,
        "-filter_complex", shorts_vf,
        "-c:v", "libx264", "-preset", "slow", "-crf", "18",
        "-c:a", "copy",
        OUTPUT_SHORTS,
    ]
    print(f"[shorts] converting to 1080x1920...")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode == 0 and os.path.exists(OUTPUT_SHORTS):
        print(f"[shorts] OK  {os.path.getsize(OUTPUT_SHORTS)//1024} KB  ->  {OUTPUT_SHORTS}")
        return True
    print("[shorts] FAILED:", r.stderr[-1500:])
    return False


if __name__ == "__main__":
    ok = run_landscape()
    if ok:
        run_shorts()
