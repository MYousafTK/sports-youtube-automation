"""
MODULE 5: VIDEO ASSEMBLER
━━━━━━━━━━━━━━━━━━━━━━━━━
Produces broadcast-quality videos with:
  - Real Pexels video clips (or Ken Burns images as fallback)
  - Professional broadcast title card
  - Channel logo watermark (bottom-right, always)
  - Subscribe/notification bug (appears at 8s)
  - Lower-third story title cards (timed per story)
  - Proper vertical Shorts (blur background + text overlays)
"""

import os
import sys
import logging
import subprocess
import textwrap
from PIL import Image, ImageDraw, ImageFont
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from config import VIDEO_WIDTH, VIDEO_HEIGHT, VIDEO_FPS, OUTPUT_DIR, ASSETS_DIR, CHANNEL_NAME

logger = logging.getLogger(__name__)

TITLE_CARD_SEC = 3
CLIP_SEC       = 28   # each media item normalized to this length


def _get_ffmpeg():
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        # ffprobe lives next to ffmpeg in the same binary dir
        probe = os.path.join(os.path.dirname(exe),
                             os.path.basename(exe).replace("ffmpeg", "ffprobe"))
        if not os.path.exists(probe):
            probe = exe  # some builds bundle only ffmpeg
        return exe, probe
    except Exception:
        return "ffmpeg", "ffprobe"


def _find_font(size):
    for p in ["C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/calibri.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuSans.ttf"]:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


class VideoAssembler:

    def __init__(self):
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        os.makedirs(ASSETS_DIR, exist_ok=True)
        self._ensure_assets()

    # ─────────────────────────────────────────
    # Channel assets (created once)
    # ─────────────────────────────────────────
    def _ensure_assets(self):
        logo = os.path.join(ASSETS_DIR, "logo.png")
        sub  = os.path.join(ASSETS_DIR, "subscribe_bug.png")
        if not os.path.exists(logo):
            self._make_logo(logo)
        if not os.path.exists(sub):
            self._make_subscribe_bug(sub)

    def _make_logo(self, path):
        """FDN circular logo with transparent background."""
        size = 120
        img  = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.ellipse([0, 0, size-1, size-1], fill=(10, 20, 50, 230))
        draw.ellipse([0, 0, size-1, size-1], outline=(220, 40, 40), width=5)
        draw.text((size//2, size//2 - 8), "FDN",
                  font=_find_font(38), fill=(255,255,255), anchor="mm")
        draw.text((size//2, size//2 + 26), "NEWS",
                  font=_find_font(16), fill=(220, 40, 40), anchor="mm")
        img.save(path, "PNG")
        logger.info(f"  Created logo: {path}")

    def _make_subscribe_bug(self, path):
        """FanOrbit neon-green subscribe badge."""
        NEON = (0, 255, 87)
        w, h = 360, 80
        img  = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([0, 0, w-1, h-1], radius=14, fill=(0, 0, 0, 220))
        draw.rounded_rectangle([0, 0, w-1, h-1], radius=14, outline=NEON+(255,), width=3)
        draw.rounded_rectangle([0, 0, 72, h-1],  radius=14, fill=NEON+(230,))
        draw.text((36,  h//2), "▶",         font=_find_font(32), fill=(0, 0, 0), anchor="mm")
        draw.text((210, h//2-9), "SUBSCRIBE",  font=_find_font(26), fill=NEON, anchor="mm")
        draw.text((210, h//2+16), "FanOrbit", font=_find_font(14), fill=(180, 255, 180), anchor="mm")
        img.save(path, "PNG")
        logger.info(f"  Created subscribe bug: {path}")

    # ─────────────────────────────────────────
    # Broadcast title card image
    # ─────────────────────────────────────────
    def _make_title_card(self, title, stories, out_path):
        w, h = VIDEO_WIDTH, VIDEO_HEIGHT
        img  = Image.new("RGB", (w, h), (5, 10, 25))
        draw = ImageDraw.Draw(img)

        # Gradient
        for y in range(h):
            t = y / h
            draw.line([(0, y), (w, y)],
                      fill=(int(5+t*15), int(10+t*15), int(25+t*20)))

        # Subtle field circle
        cx, cy, cr = w//2, h//2, 280
        draw.ellipse([cx-cr, cy-cr, cx+cr, cy+cr], outline=(20, 60, 20), width=3)
        draw.line([(cx, cy-cr), (cx, cy+cr)], fill=(20, 60, 20), width=2)

        NEON = (0, 255, 87)

        # Top strip — FanOrbit brand
        draw.rectangle([0, 0, w, 90],  fill=(8, 8, 8))
        draw.rectangle([0, 90, w, 97], fill=NEON)

        # FanOrbit logo top-left
        logo_path = os.path.join(ASSETS_DIR, "FanOrbit-logo-transparent.png")
        if not os.path.exists(logo_path):
            logo_path = os.path.join(ASSETS_DIR, "logo.png")
        if os.path.exists(logo_path):
            logo = Image.open(logo_path).convert("RGBA")
            logo.thumbnail((180, 72), Image.LANCZOS)
            img_rgba = img.convert("RGBA")
            img_rgba.paste(logo, (18, 9), logo)
            img = img_rgba.convert("RGB")
            draw = ImageDraw.Draw(img)

        draw.text((w-30, 45), "⚽  WORLD CUP 2026  ⚽",
                  font=_find_font(22), fill=NEON, anchor="rm")

        # "TODAY'S TOP STORIES"
        draw.text((w//2, h//2-155), "TODAY'S TOP STORIES",
                  font=_find_font(30), fill=NEON, anchor="mm")

        # Main title
        y_start = h//2 - 80
        for line in textwrap.fill(title, width=32).split("\n")[:3]:
            draw.text((w//2, y_start), line,
                      font=_find_font(70), fill=(255,255,255), anchor="mm")
            y_start += 86

        # Story list
        y_list = y_start + 18
        for i, s in enumerate(stories[:3]):
            txt = s["title"][:52] + "..." if len(s["title"]) > 52 else s["title"]
            draw.text((w//2, y_list), f"{i+1}.  {txt}",
                      font=_find_font(28), fill=(200, 200, 220), anchor="mm")
            y_list += 42

        # Bottom ticker — neon green
        draw.rectangle([0, h-88, w, h],    fill=NEON)
        draw.rectangle([0, h-88, w, h-84], fill=(0, 180, 50))
        draw.text((w//2, h-44),
                  "FANORBIT  ⚽  WORLD CUP 2026  ⚽  BREAKING NEWS  ⚽  SUBSCRIBE NOW",
                  font=_find_font(30), fill=(5, 5, 5), anchor="mm")

        img.save(out_path, quality=95)

    # ─────────────────────────────────────────
    # Lower-third PNG for each story
    # ─────────────────────────────────────────
    def _make_lower_third(self, story_title, index, out_path):
        NEON = (0, 255, 87)
        w, h = VIDEO_WIDTH, 100
        img  = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, w, h],    fill=(5, 5, 8, 215))
        draw.rectangle([0, 0, 10, h],   fill=NEON+(255,))
        draw.rounded_rectangle([16, 12, 70, 88], radius=8, fill=NEON+(255,))
        draw.text((43, h//2), str(index+1), font=_find_font(36),
                  fill=(5, 5, 5), anchor="mm")
        short = story_title[:72] + "..." if len(story_title) > 72 else story_title
        draw.text((84, h//2), short, font=_find_font(36),
                  fill=(255,255,255), anchor="lm")
        img.save(out_path, "PNG")

    # ─────────────────────────────────────────
    # FFmpeg helpers
    # ─────────────────────────────────────────
    def _image_to_clip(self, img_path, out_path, duration=CLIP_SEC):
        """Still image → video clip (simple scale, no zoom for speed)."""
        ffmpeg, _ = _get_ffmpeg()
        cmd = [
            ffmpeg, "-y", "-loop", "1", "-i", img_path,
            "-t", str(duration),
            "-vf", (f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT}:"
                    f"force_original_aspect_ratio=increase,"
                    f"crop={VIDEO_WIDTH}:{VIDEO_HEIGHT},setsar=1"),
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26",
            "-an", "-r", str(VIDEO_FPS), out_path
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        return r.returncode == 0

    def _get_duration(self, path):
        import re
        ffmpeg, _ = _get_ffmpeg()
        try:
            r = subprocess.run([ffmpeg, "-i", path],
                               capture_output=True, text=True, timeout=15)
            m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", r.stderr)
            if m:
                h, mn, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
                return h * 3600 + mn * 60 + s
        except Exception:
            pass
        return float(CLIP_SEC)

    # ─────────────────────────────────────────
    # Overlay pass: logo + subscribe bug + lower thirds
    # ─────────────────────────────────────────
    def _add_overlays(self, raw_video, audio_path, stories,
                       story_start_times, output_path):
        ffmpeg, _ = _get_ffmpeg()
        logo_path = os.path.join(ASSETS_DIR, "FanOrbit-logo-transparent.png")
        if not os.path.exists(logo_path):
            logo_path = os.path.join(ASSETS_DIR, "logo.png")
        sub_path  = os.path.join(ASSETS_DIR, "subscribe_bug.png")

        # Create lower-third PNGs
        lt_paths = []
        for i, story in enumerate(stories):
            lt_path = os.path.join(OUTPUT_DIR, f"_lt_{i}.png")
            self._make_lower_third(story.get("title",""), i, lt_path)
            lt_paths.append(lt_path)

        # Build input list: [0]=video, [1]=audio, [2]=logo, [3]=sub, [4+]=lower-thirds
        cmd = [ffmpeg, "-y",
               "-i", raw_video,
               "-i", audio_path,
               "-i", logo_path,
               "-i", sub_path]
        for lt in lt_paths:
            cmd += ["-i", lt]

        # Build filter_complex
        # Scale logo to 130px wide, place bottom-right
        fc = "[2:v]scale=130:-1[logo_s];[0:v][logo_s]overlay=W-w-20:H-h-20:format=auto[vlogo];"
        # logo + sub bug (8s → 14s)
        fc += "[vlogo][3:v]overlay=20:H-h-110:enable='between(t,8,14)':format=auto[vsub];"
        # lower thirds
        prev = "vsub"
        for i, (start_t, lt) in enumerate(zip(story_start_times, lt_paths)):
            end_t  = start_t + 8
            inp    = 4 + i
            nxt    = f"vlt{i}"
            fc    += (f"[{prev}][{inp}:v]overlay=0:H-h:"
                      f"enable='between(t,{start_t:.1f},{end_t:.1f})':"
                      f"format=auto[{nxt}];")
            prev   = nxt
        fc += f"[{prev}]copy[vfinal]"

        cmd += [
            "-filter_complex", fc,
            "-map", "[vfinal]",
            "-map", "1:a",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26",
            "-maxrate", "4M", "-bufsize", "8M",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest", "-movflags", "+faststart",
            output_path
        ]

        logger.info("  Adding logo, subscribe bug, lower thirds...")
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)

        # Clean up lower-third temp files
        for lt in lt_paths:
            try:
                os.remove(lt)
            except Exception:
                pass

        if r.returncode == 0:
            mb = os.path.getsize(output_path) / (1024*1024)
            logger.info(f"  ✅ Branded video: {output_path} ({mb:.1f} MB)")
            return True
        logger.error(f"  ❌ Overlay error:\n{r.stderr[-400:]}")
        return False

    # ─────────────────────────────────────────
    # Proper vertical Shorts
    # ─────────────────────────────────────────
    def _create_shorts(self, main_video, audio_path, title, video_id):
        """
        Vertical 1080x1920 Shorts:
        - Blurred landscape clip as background
        - Original clip centered in the frame
        - Channel name + story title as PNG overlay at top
        - Subscribe CTA overlay at bottom
        """
        ffmpeg, _ = _get_ffmpeg()
        shorts_path = os.path.join(OUTPUT_DIR, f"{video_id}_shorts.mp4")

        # Create top-bar PNG overlay (channel + title)
        top_bar_path = os.path.join(OUTPUT_DIR, "_shorts_top.png")
        bot_bar_path = os.path.join(OUTPUT_DIR, "_shorts_bot.png")
        self._make_shorts_top_bar(title, top_bar_path)
        self._make_shorts_bot_bar(bot_bar_path)

        # filter: blur bg + center fg + overlays
        fc = (
            "[0:v]split=2[v1][v2];"
            "[v1]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,gblur=sigma=30[bg];"
            "[v2]scale=1080:-2[fg];"
            "[bg][fg]overlay=0:(H-h)/2[combined];"
            "[combined][2:v]overlay=0:0:format=auto[vtop];"
            "[vtop][3:v]overlay=0:H-h:format=auto[vfinal]"
        )

        cmd = [
            ffmpeg, "-y",
            "-i", main_video,
            "-i", audio_path,
            "-i", top_bar_path,
            "-i", bot_bar_path,
            "-filter_complex", fc,
            "-map", "[vfinal]",
            "-map", "1:a",
            "-t", "55",
            "-c:v", "libx264", "-preset", "fast", "-crf", "24",
            "-c:a", "aac", "-b:a", "128k",
            "-shortest",
            shorts_path
        ]

        logger.info("  Creating Shorts (1080x1920, blur background)...")
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
            ok = r.returncode == 0
            if not ok:
                logger.error(f"  ❌ Shorts error:\n{r.stderr[-300:]}")
        except subprocess.TimeoutExpired:
            logger.warning("  ⚠️ Shorts timed out — skipping")
            ok = False
        except Exception as e:
            logger.warning(f"  ⚠️ Shorts exception: {e}")
            ok = False

        for tmp in [top_bar_path, bot_bar_path]:
            try:
                os.remove(tmp)
            except Exception:
                pass

        if ok:
            logger.info(f"  ✅ Shorts: {shorts_path}")
            return shorts_path
        return None

    def _make_shorts_top_bar(self, title, out_path):
        NEON = (0, 255, 87)
        w, h = 1080, 200
        img  = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, w, h], fill=(5, 5, 8, 215))
        draw.rectangle([0, h-5, w, h], fill=NEON+(255,))

        # FanOrbit logo
        logo_path = os.path.join(ASSETS_DIR, "FanOrbit-logo-transparent.png")
        if not os.path.exists(logo_path):
            logo_path = os.path.join(ASSETS_DIR, "logo.png")
        if os.path.exists(logo_path):
            logo = Image.open(logo_path).convert("RGBA")
            logo.thumbnail((120, 70), Image.LANCZOS)
            img.paste(logo, (20, (h - 70 - 50) // 2 + 5), logo)

        short_title = title[:45] + "..." if len(title) > 45 else title
        draw.text((w//2, 135), short_title,
                  font=_find_font(34), fill=(220, 220, 220), anchor="mm")
        img.save(out_path, "PNG")

    def _make_shorts_bot_bar(self, out_path):
        NEON = (0, 255, 87)
        w, h = 1080, 140
        img  = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, w, h], fill=(5, 5, 8, 220))
        draw.rectangle([0, 0, w, 5], fill=NEON+(255,))
        draw.text((w//2, 55),  "👍  LIKE  •  🔔  SUBSCRIBE  •  💬  COMMENT",
                  font=_find_font(32), fill=NEON, anchor="mm")
        draw.text((w//2, 105), "FanOrbit — World Cup 2026 daily updates",
                  font=_find_font(26), fill=(180, 255, 180), anchor="mm")
        img.save(out_path, "PNG")

    # ─────────────────────────────────────────
    # Normalize clip for concat compatibility
    # ─────────────────────────────────────────
    def _normalize_for_concat(self, input_path, output_path):
        """Re-encode to 1920×1080@30fps h264+aac for reliable concat."""
        ffmpeg, _ = _get_ffmpeg()
        cmd = [
            ffmpeg, "-y", "-i", input_path,
            "-vf", (f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT}:"
                    f"force_original_aspect_ratio=increase,"
                    f"crop={VIDEO_WIDTH}:{VIDEO_HEIGHT},setsar=1"),
            "-c:v", "libx264", "-preset", "fast", "-crf", "24",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            "-r", str(VIDEO_FPS), output_path
        ]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            return r.returncode == 0 and os.path.exists(output_path)
        except Exception:
            return False

    # ─────────────────────────────────────────
    # FanOrbit outro frame + clip
    # ─────────────────────────────────────────
    def _make_fanorbit_outro_image(self, out_path):
        """Branded outro PNG: black bg, FanOrbit logo, neon-green CTA."""
        NEON = (0, 255, 87)
        SILVER = (192, 192, 192)
        w, h = VIDEO_WIDTH, VIDEO_HEIGHT
        img = Image.new("RGB", (w, h), (5, 5, 5))
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, w, 7], fill=NEON)
        draw.rectangle([0, h - 7, w, h], fill=NEON)

        logo_path = os.path.join(ASSETS_DIR, "FanOrbit-logo-transparent.png")
        if not os.path.exists(logo_path):
            logo_path = os.path.join(ASSETS_DIR, "FanOrbit.png")
        if os.path.exists(logo_path):
            try:
                logo = Image.open(logo_path).convert("RGBA")
                logo.thumbnail((360, 200), Image.LANCZOS)
                img.paste(logo, ((w - logo.width) // 2, h // 2 - logo.height - 40), logo)
            except Exception:
                draw.text((w // 2, h // 2 - 80), "FanOrbit",
                          font=_find_font(72), fill=NEON, anchor="mm")

        draw.text((w // 2, h // 2 + 40), "SUBSCRIBE FOR MORE FOOTBALL",
                  font=_find_font(52), fill=NEON, anchor="mm")
        draw.text((w // 2, h // 2 + 110), CHANNEL_NAME.upper(),
                  font=_find_font(34), fill=SILVER, anchor="mm")
        draw.text((w // 2, h // 2 + 160), "Like  •  Subscribe  •  Notify",
                  font=_find_font(28), fill=(140, 140, 140), anchor="mm")
        img.save(out_path, quality=95)

    def _make_fanorbit_outro(self, video_id):
        """Return path to 2-second FanOrbit outro clip."""
        ffmpeg, _ = _get_ffmpeg()
        # Prefer pre-made asset
        for name in ["FanOrbit-Outro.mp4"]:
            src = os.path.join(ASSETS_DIR, name)
            if os.path.exists(src):
                norm = os.path.join(OUTPUT_DIR, f"{video_id}_outro_norm.mp4")
                if self._normalize_for_concat(src, norm):
                    return norm

        # Generate from PIL image with silent audio
        outro_img = os.path.join(OUTPUT_DIR, f"{video_id}_outro.png")
        outro_clip = os.path.join(OUTPUT_DIR, f"{video_id}_outro.mp4")
        self._make_fanorbit_outro_image(outro_img)
        cmd = [
            ffmpeg, "-y",
            "-loop", "1", "-i", outro_img,
            "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
            "-t", "2",
            "-vf", (f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT}:"
                    f"force_original_aspect_ratio=increase,"
                    f"crop={VIDEO_WIDTH}:{VIDEO_HEIGHT},setsar=1"),
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24",
            "-c:a", "aac", "-b:a", "128k",
            "-r", str(VIDEO_FPS), outro_clip
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        try:
            os.remove(outro_img)
        except Exception:
            pass
        return outro_clip if r.returncode == 0 and os.path.exists(outro_clip) else None

    # ─────────────────────────────────────────
    # Wrap with FanOrbit intro + outro
    # ─────────────────────────────────────────
    def _add_intro_outro(self, main_video, video_id, video_type="news"):
        """Prepend FanOrbit intro (news only) and append 2s outro (both types)."""
        ffmpeg, _ = _get_ffmpeg()
        parts = []

        # Intro — news only
        if video_type == "news":
            for name in ["FanOrbit-Intro.mp4", "FanOrbit-Intro-fixed.mp4"]:
                src = os.path.join(ASSETS_DIR, name)
                if os.path.exists(src):
                    norm = os.path.join(OUTPUT_DIR, f"{video_id}_intro_norm.mp4")
                    if self._normalize_for_concat(src, norm):
                        parts.append(norm)
                        logger.info(f"  FanOrbit intro added: {name}")
                    break
        else:
            logger.info("  Story video: skipping intro — content starts immediately")

        parts.append(main_video)

        # Outro
        outro = self._make_fanorbit_outro(video_id)
        if outro:
            parts.append(outro)
            logger.info("  FanOrbit outro added")

        if len(parts) == 1:
            return main_video  # nothing to prepend/append

        # Use concat demuxer (-c copy, no re-encode) — fast and avoids Windows pipe hang.
        # All parts are normalized to same codec/resolution, so copy is safe.
        branded = os.path.join(OUTPUT_DIR, f"{video_id}_branded.mp4")
        concat_list = os.path.join(OUTPUT_DIR, f"{video_id}_outro_concat.txt")
        with open(concat_list, "w") as f:
            for p in parts:
                f.write(f"file '{os.path.abspath(p).replace(chr(92), '/')}'\n")

        cmd = [
            ffmpeg, "-y",
            "-f", "concat", "-safe", "0",
            "-i", concat_list,
            "-c", "copy",
            "-movflags", "+faststart",
            branded
        ]
        logger.info(f"  Joining {len(parts)} parts (copy mode)...")
        try:
            # Use DEVNULL for output — avoids Windows pipe-drain hang after timeout
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL)
            try:
                proc.communicate(timeout=120)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                logger.warning("  ⚠️ Intro/outro concat timed out")
        except Exception as e:
            logger.warning(f"  ⚠️ Intro/outro concat error: {e}")

        # Cleanup temp parts (not main_video) and concat list
        try:
            os.remove(concat_list)
        except Exception:
            pass
        for p in parts:
            if p != main_video:
                try:
                    os.remove(p)
                except Exception:
                    pass

        if os.path.exists(branded) and os.path.getsize(branded) > 1024:
            mb = os.path.getsize(branded) / (1024 * 1024)
            logger.info(f"  ✅ Branded video: {branded} ({mb:.1f} MB)")
            return branded
        logger.warning("  ⚠️ Intro/outro failed — using main video")
        return main_video

    # ─────────────────────────────────────────
    # MAIN entry point
    # ─────────────────────────────────────────
    def create_video(self, media_items, audio_path, title, stories, video_id,
                      video_type="news"):
        """
        media_items: list of (path, is_video, story) from ImageGenerator.generate_*_batch()
        video_type: "news" (title card) or "story" (direct video start, no title card)
        Returns dict: {"main": ..., "shorts": ...}
        """
        logger.info(f"\n🎬 STEP 5: Assembling Video [{video_type}]...")
        ffmpeg, _ = _get_ffmpeg()

        # ── 1. Title card (news only) ────────────────────────────────
        clips = []
        story_start_times = []
        current_t = 0

        # No title card — all video types start directly with real footage
        logger.info("  Direct video start (no title card)")

        # ── 2. Normalize every media item → video clip ───────────────
        logger.info("  Normalizing clips...")

        for i, item in enumerate(media_items or []):
            if item is None:
                continue
            path, is_video, story = item
            story_start_times.append(current_t)

            if is_video:
                # Already normalized by ImageGenerator
                clips.append(path)
                current_t += self._get_duration(path)
            else:
                norm = os.path.join(OUTPUT_DIR, f"{video_id}_norm_{i}.mp4")
                logger.info(f"    Image → clip {i+1}...")
                ok = self._image_to_clip(path, norm, CLIP_SEC)
                if ok:
                    clips.append(norm)
                current_t += CLIP_SEC

        if not clips:
            logger.error("  ❌ No clips to assemble")
            return None

        # ── 3. Concat all clips ──────────────────────────────────────
        logger.info(f"  Concatenating {len(clips)} clips...")
        concat_file = os.path.join(OUTPUT_DIR, f"{video_id}_concat.txt")
        with open(concat_file, "w") as f:
            for c in clips:
                if os.path.exists(c):
                    f.write(f"file '{os.path.abspath(c).replace(chr(92), '/')}'\n")

        raw_video = os.path.join(OUTPUT_DIR, f"{video_id}_raw.mp4")
        r = subprocess.run(
            [ffmpeg, "-y", "-f", "concat", "-safe", "0",
             "-i", concat_file, "-c", "copy", raw_video],
            capture_output=True, text=True, timeout=120
        )
        if r.returncode != 0:
            logger.error(f"  ❌ Concat failed: {r.stderr[-300:]}")
            return None

        # ── 4. Add overlays + audio ──────────────────────────────────
        final_path = os.path.join(OUTPUT_DIR, f"{video_id}_final.mp4")
        ok = self._add_overlays(raw_video, audio_path, stories,
                                 story_start_times, final_path)
        if not ok:
            # Plain fallback
            logger.warning("  ⚠️ Overlay failed — using plain video")
            r2 = subprocess.run(
                [ffmpeg, "-y", "-i", raw_video, "-i", audio_path,
                 "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                 "-shortest", final_path],
                capture_output=True, text=True, timeout=120
            )
            if r2.returncode != 0:
                logger.error("  ❌ Final assembly failed")
                return None
            mb = os.path.getsize(final_path)/(1024*1024)
            logger.info(f"  ✅ Video (no overlays): {final_path} ({mb:.1f} MB)")

        # ── 5. Shorts (from final, capped at 55s) ───────────────────
        shorts = self._create_shorts(final_path, audio_path, title, video_id)

        # ── 6. Cleanup temp files ────────────────────────────────────
        cleanup = [raw_video, concat_file]
        for tmp in cleanup:
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)
            except Exception:
                pass

        # NOTE: intro/outro added AFTER captions in main.py so timestamps stay correct
        return {
            "main":   final_path,
            "shorts": shorts,
        }
