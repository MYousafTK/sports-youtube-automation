"""
MODULE 4: MEDIA GENERATOR
━━━━━━━━━━━━━━━━━━━━━━━━━
Cascade: Veo3 (Vertex AI) → Pexels Video → Pexels Photo → HF FLUX → Broadcast slide
"""

import requests
import os
import logging
import time
import subprocess
import textwrap
import base64
from PIL import Image, ImageDraw, ImageFont
import sys
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from config import (OUTPUT_DIR, VIDEO_WIDTH, VIDEO_HEIGHT, CHANNEL_NAME,
                    GOOGLE_CLOUD_PROJECT, GOOGLE_CLOUD_LOCATION, VEO_MODEL, ASSETS_DIR,
                    VEO_CLIPS_MAX, CLIPS_PER_SECTION, SECTION_CLIP_SEC)

logger = logging.getLogger(__name__)

PEXELS_VIDEO_QUERIES = {
    "world cup":   "world cup football stadium packed crowd",
    "goal":        "football goal celebration crowd erupts",
    "match":       "professional football match action stadium",
    "transfer":    "professional footballer running training pitch",
    "signing":     "professional footballer running training pitch",
    "player":      "elite football player dribbling stadium",
    "win":         "football team celebrating trophy victory",
    "penalty":     "football penalty kick goalkeeper save",
    "champion":    "football trophy celebration confetti crowd",
    "coach":       "football coach sideline professional stadium",
    "manager":     "football coach sideline professional stadium",
    "appointed":   "football coach sideline professional stadium",
    "sacked":      "football stadium crowd atmosphere",
    "fired":       "football stadium crowd atmosphere",
    "injury":      "football player medical treatment pitch",
    "injured":     "football player medical treatment pitch",
    "england":     "england football fans stadium crowd",
    "france":      "football stadium night lights crowd",
    "brazil":      "football stadium crowd colorful",
    "milan":       "football stadium professional match night",
    "arsenal":     "football stadium crowd professional match",
    "real madrid": "football stadium night packed crowd",
    "barcelona":   "football stadium professional match crowd",
    "final":       "football final stadium trophy ceremony",
    "preview":     "football training session professional pitch",
    "live":        "live football match stadium atmosphere",
    "update":      "football match stadium broadcast",
    "breaking":    "football stadium night crowd atmosphere",
}
PEXELS_VIDEO_DEFAULTS = [
    "professional football match stadium night",
    "football crowd stadium atmosphere",
    "soccer player running professional match",
    "world cup football stadium lights",
    "football fans celebrating stadium",
    "professional soccer game action close up",
    "football training elite player",
    "stadium football broadcast aerial",
]
PEXELS_PHOTO_QUERIES = {
    "world cup":  "FIFA world cup football",
    "transfer":   "football player signing contract",
    "goal":       "football goal celebration",
    "match":      "football match action",
    "player":     "football player stadium",
    "default":    "football soccer match",
}
NEON_GREEN = (0, 255, 87)
FANORBIT_BLACK = (5, 5, 5)
FANORBIT_SILVER = (192, 192, 192)

STORY_CATEGORIES = {
    "transfer":   "TRANSFER",
    "signing":    "TRANSFER",
    "signs":      "TRANSFER",
    "injury":     "INJURY",
    "injured":    "INJURY",
    "world cup":  "WORLD CUP",
    "sacked":     "SACKED",
    "fired":      "SACKED",
    "final":      "FINAL",
    "champions":  "UCL",
    "penalty":    "PENALTY",
    "goal":       "GOAL",
    "match":      "MATCH",
    "preview":    "PREVIEW",
    "breaking":   "BREAKING",
    "confirmed":  "CONFIRMED",
}


def _get_ffmpeg():
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        probe = exe.replace("ffmpeg-win-x86_64-v7.1", "ffmpeg-win-x86_64-v7.1").replace("ffmpeg", "ffprobe")
        return exe, probe
    except Exception:
        return "ffmpeg", "ffprobe"


def _find_font(size, bold=False):
    candidates = [
        os.path.join(ASSETS_DIR, "impact.ttf"),
        "C:/Windows/Fonts/impact.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibri.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "DejaVuSans.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            pass
    return ImageFont.load_default()


VEO_PROMPTS = {
    "goal":       "footballer scores spectacular goal, crowd erupts in celebration, slow motion replay, cinematic sports photography, golden hour stadium lighting",
    "match":      "intense football match, midfield battle, dramatic tackles and skillful dribbling, packed stadium roaring crowd, broadcast camera angles",
    "transfer":   "professional athlete running on green football pitch at dusk, stadium floodlights glowing, cinematic tracking shot, depth of field",
    "player":     "skilled footballer sprinting with ball, dynamic close-up action, motion blur, stadium atmosphere, professional sports cinematography",
    "win":        "football team celebrating on pitch, players hugging and cheering, stadium full of fans waving flags, confetti falling, golden light",
    "penalty":    "goalkeeper diving to save penalty kick, dramatic slow motion, stadium crowd frozen, cinematic wide shot, intense atmosphere",
    "champion":   "athlete lifting gleaming trophy, stadium erupts in celebration, fireworks bursting, crowd roaring, triumphant cinematic moment",
    "goalkeeper": "athletic goalkeeper making acrobatic save, full stretch dive, slow motion, stadium crowd reaction, dramatic lighting",
    "coach":      "football coach on sideline, intense expression, tactical hand gestures, stadium backdrop, cinematic depth of field",
    "fans":       "passionate football fans in stadium, waving scarves and flags, roaring crowd, colourful tifo display, cinematic wide angle",
    "stadium":    "aerial view of illuminated football stadium at night, packed stands glowing, green pitch under lights, dramatic atmosphere",
    "training":   "professional footballer training on pitch, ball control drills, morning mist, cinematic slow motion, stadium backdrop",
    "tackle":     "powerful football tackle in midfield, dramatic action freeze, stadium roaring, cinematic sports photography",
    "history":    "vintage football stadium with modern overlay, nostalgic and cinematic, archival sports atmosphere, dramatic black and white tones",
}
VEO_DEFAULT = "dynamic football action on lush green pitch, athletic players competing, packed stadium atmosphere, broadcast camera angles, cinematic depth of field, professional sports film"


class ImageGenerator:

    def _pexels_key(self):
        from config import PEXELS_API_KEY
        return PEXELS_API_KEY if PEXELS_API_KEY and PEXELS_API_KEY != "your_pexels_api_key_here" else None

    def _hf_token(self):
        from config import HUGGINGFACE_TOKEN
        return HUGGINGFACE_TOKEN if HUGGINGFACE_TOKEN and HUGGINGFACE_TOKEN != "your_huggingface_token_here" else None

    # ── Veo 3 (Vertex AI) — raw REST approach ─────────────────────
    def _veo_prompt(self, story):
        title = story.get("title", "").lower()
        for kw, prompt in VEO_PROMPTS.items():
            if kw in title:
                return prompt
        return VEO_DEFAULT

    def _veo_token(self):
        """Get Vertex AI Bearer token via google-auth ADC."""
        import google.auth
        import google.auth.transport.requests
        credentials, _ = google.auth.default(
            scopes=["https://www.googleapis.com/auth/cloud-platform"]
        )
        credentials.refresh(google.auth.transport.requests.Request())
        return credentials.token

    def _veo_start_rest(self, prompt, token, duration=8):
        """POST to predictLongRunning, return operation_name string."""
        url = (
            f"https://{GOOGLE_CLOUD_LOCATION}-aiplatform.googleapis.com/v1/"
            f"projects/{GOOGLE_CLOUD_PROJECT}/locations/{GOOGLE_CLOUD_LOCATION}/"
            f"publishers/google/models/{VEO_MODEL}:predictLongRunning"
        )
        payload = {
            "instances": [{"prompt": prompt}],
            "parameters": {
                "aspectRatio": "16:9",
                "sampleCount": 1,
                "durationSeconds": duration,
                "resolution": "1080p",
                "addWatermark": False,
                "personGeneration": "allow_adult",
            },
        }
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json=payload,
            timeout=120,
        )
        resp.raise_for_status()
        data = resp.json()
        op_name = data.get("name")
        if not op_name:
            raise RuntimeError(f"Veo no operation name: {data}")
        return op_name

    def _veo_poll_rest(self, op_name, token, index, max_wait=900):
        """Poll fetchPredictOperation until done. Returns result dict or None on timeout/error."""
        url = (
            f"https://{GOOGLE_CLOUD_LOCATION}-aiplatform.googleapis.com/v1/"
            f"projects/{GOOGLE_CLOUD_PROJECT}/locations/{GOOGLE_CLOUD_LOCATION}/"
            f"publishers/google/models/{VEO_MODEL}:fetchPredictOperation"
        )
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        elapsed = 0
        while elapsed < max_wait:
            time.sleep(15)
            elapsed += 15
            try:
                resp = requests.post(url, headers=headers,
                                     json={"operationName": op_name}, timeout=60)
                resp.raise_for_status()
                data = resp.json()
            except Exception as e:
                logger.warning(f"      [veo {index}] poll error: {e}")
                continue
            done = data.get("done", False)
            logger.info(f"      [veo {index}] {elapsed}s done={done}")
            if done:
                if "error" in data:
                    logger.warning(f"      [veo {index}] API error: {data['error']}")
                    return None
                return data
        logger.warning(f"      [veo {index}] timed out after {max_wait}s")
        return None

    def _veo_extract_bytes(self, result, token):
        """Extract video bytes from Veo result — handles base64, https:// and gs:// URIs."""
        response = result.get("response", {})

        # Format 1: predictions[]
        for pred in (response.get("predictions") or result.get("predictions") or []):
            b64 = pred.get("bytesBase64Encoded") or pred.get("video", {}).get("bytesBase64Encoded")
            if b64:
                return base64.b64decode(b64)
            uri = pred.get("uri") or pred.get("video", {}).get("uri")
            if uri:
                return self._veo_download_uri(uri, token)

        # Format 2: response.videos[]
        for video in response.get("videos", []):
            b64 = video.get("bytesBase64Encoded")
            if b64:
                return base64.b64decode(b64)
            uri = video.get("uri")
            if uri:
                return self._veo_download_uri(uri, token)

        # Format 3: generateVideoResponse.generatedSamples[]
        for loc in [response, result]:
            for sample in loc.get("generateVideoResponse", {}).get("generatedSamples", []):
                video = sample.get("video", {})
                b64 = video.get("bytesBase64Encoded")
                if b64:
                    return base64.b64decode(b64)
                uri = video.get("uri")
                if uri:
                    return self._veo_download_uri(uri, token)

        raise ValueError(f"No video bytes in Veo response: {str(result)[:300]}")

    def _veo_download_uri(self, uri, token):
        """Download video from https:// or gs:// URI."""
        if uri.startswith("gs://"):
            from google.cloud import storage as gcs
            path = uri[5:]
            bucket_name, blob_name = path.split("/", 1)
            client = gcs.Client(project=GOOGLE_CLOUD_PROJECT)
            return client.bucket(bucket_name).blob(blob_name).download_as_bytes()
        resp = requests.get(uri,
                            headers={"Authorization": f"Bearer {token}"},
                            timeout=180)
        resp.raise_for_status()
        return resp.content

    def generate_veo_video(self, story, output_path, duration=8):
        """Single Veo clip via REST — fires and polls inline."""
        try:
            token = self._veo_token()
            prompt = self._veo_prompt(story)
            logger.info(f"      Veo prompt: {prompt[:60]}...")
            op_name = self._veo_start_rest(prompt, token, duration)
            result = self._veo_poll_rest(op_name, token, index=0)
            if not result:
                return False
            video_bytes = self._veo_extract_bytes(result, token)
            raw = output_path + ".raw.mp4"
            with open(raw, "wb") as f:
                f.write(video_bytes)
            ok = self._normalize_clip(raw, output_path, duration)
            try:
                os.remove(raw)
            except Exception:
                pass
            return ok
        except Exception as e:
            logger.warning(f"    Veo error: {e}")
            return False

    # ── Pexels VIDEO ───────────────────────────────────────────────
    def _video_query(self, story, index):
        title = (story.get("title", "") + " " + story.get("summary", "")).lower()
        # Score each keyword by length (longer = more specific = better match)
        best_kw, best_q = "", None
        for kw, q in PEXELS_VIDEO_QUERIES.items():
            if kw in title and len(kw) > len(best_kw):
                best_kw, best_q = kw, q
        if best_q:
            return best_q
        return PEXELS_VIDEO_DEFAULTS[index % len(PEXELS_VIDEO_DEFAULTS)]

    def generate_pexels_video(self, story, index, output_path, target_seconds=28):
        key = self._pexels_key()
        if not key:
            return False
        query = self._video_query(story, index)
        page = (index % 4) + 1
        try:
            resp = requests.get(
                "https://api.pexels.com/videos/search",
                headers={"Authorization": key},
                params={"query": query, "per_page": 5, "page": page,
                        "orientation": "landscape", "size": "medium"},
                timeout=15,
            )
            if resp.status_code != 200:
                logger.warning(f"    Pexels video {resp.status_code}")
                return False
            videos = resp.json().get("videos", [])
            if not videos:
                return False
            video = videos[index % len(videos)]
            files = sorted(video.get("video_files", []),
                           key=lambda x: x.get("width", 0), reverse=True)
            chosen = next(
                (f for f in files if f.get("width", 0) >= 1280),
                files[0] if files else None
            )
            if not chosen:
                return False
            logger.info(f"      Downloading {video.get('duration','?')}s clip ({chosen.get('width')}x{chosen.get('height')})...")
            tmp = output_path + ".tmp.mp4"
            vid_resp = requests.get(chosen["link"], timeout=120, stream=True)
            if vid_resp.status_code != 200:
                return False
            with open(tmp, "wb") as f:
                for chunk in vid_resp.iter_content(65536):
                    f.write(chunk)
            ok = self._normalize_clip(tmp, output_path, target_seconds)
            try:
                os.remove(tmp)
            except Exception:
                pass
            return ok
        except Exception as e:
            logger.warning(f"    Pexels video error: {e}")
            return False

    def _normalize_clip(self, input_path, output_path, seconds):
        ffmpeg, _ = _get_ffmpeg()
        cmd = [
            ffmpeg, "-y",
            "-stream_loop", "-1",
            "-i", input_path,
            "-t", str(seconds),
            "-vf", (f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT}:"
                    f"force_original_aspect_ratio=increase,"
                    f"crop={VIDEO_WIDTH}:{VIDEO_HEIGHT},setsar=1"),
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26",
            "-an", "-r", "30", output_path
        ]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
            return r.returncode == 0 and os.path.exists(output_path) and os.path.getsize(output_path) > 10000
        except Exception as e:
            logger.warning(f"    Normalize error: {e}")
            return False

    # ── Pexels PHOTO ───────────────────────────────────────────────
    def generate_pexels_photo(self, story, output_path, width=VIDEO_WIDTH, height=VIDEO_HEIGHT):
        key = self._pexels_key()
        if not key:
            return False
        title = story.get("title", "").lower()
        query = next((q for kw, q in PEXELS_PHOTO_QUERIES.items() if kw in title),
                     PEXELS_PHOTO_QUERIES["default"])
        try:
            resp = requests.get(
                "https://api.pexels.com/v1/search",
                headers={"Authorization": key},
                params={"query": query, "per_page": 5, "orientation": "landscape"},
                timeout=15,
            )
            if resp.status_code != 200:
                return False
            photos = resp.json().get("photos", [])
            if not photos:
                return False
            src = photos[0]["src"]
            img_url = src.get("original") or src.get("large2x")
            img_resp = requests.get(img_url, timeout=30)
            if img_resp.status_code == 200 and len(img_resp.content) > 5000:
                with open(output_path, "wb") as f:
                    f.write(img_resp.content)
                self._fit_image(output_path, width, height)
                return True
        except Exception as e:
            logger.warning(f"    Pexels photo error: {e}")
        return False

    # ── Hugging Face FLUX ──────────────────────────────────────────
    def generate_huggingface(self, prompt, output_path, width=1024, height=576):
        token = self._hf_token()
        if not token:
            return False
        url = "https://api-inference.huggingface.co/models/black-forest-labs/FLUX.1-schnell"
        headers = {"Authorization": f"Bearer {token}"}
        payload = {"inputs": prompt, "parameters": {"width": width, "height": height}}
        try:
            for _ in range(3):
                resp = requests.post(url, headers=headers, json=payload, timeout=90)
                if resp.status_code == 200 and len(resp.content) > 5000:
                    with open(output_path, "wb") as f:
                        f.write(resp.content)
                    self._fit_image(output_path, VIDEO_WIDTH, VIDEO_HEIGHT)
                    return True
                elif resp.status_code == 503:
                    wait = min(resp.json().get("estimated_time", 20), 30)
                    logger.info(f"      HF loading, wait {wait:.0f}s...")
                    time.sleep(wait)
                else:
                    logger.warning(f"      HF status {resp.status_code}")
                    return False
        except Exception as e:
            logger.warning(f"      HF error: {e}")
        return False

    # ── FanOrbit broadcast slide ──────────────────────────────────
    def _get_story_badge(self, story):
        title = story.get("title", "").lower()
        for kw, badge in STORY_CATEGORIES.items():
            if kw in title:
                return badge
        return "BREAKING"

    def generate_broadcast_slide(self, story, index, output_path,
                                  width=VIDEO_WIDTH, height=VIDEO_HEIGHT):
        """FanOrbit stop-scroll slide: 5 distinct visual styles, auto-fit text."""
        NEON  = NEON_GREEN
        BLACK = FANORBIT_BLACK
        SILVER = FANORBIT_SILVER
        style = index % 5

        img = Image.new("RGB", (width, height), (8, 8, 10))
        draw = ImageDraw.Draw(img)

        # ── Scanline texture (all styles) ──────────────────────────────
        for y in range(0, height, 4):
            draw.line([(0, y), (width, y)], fill=(14, 14, 16))

        # ── Style-specific background elements ─────────────────────────
        if style == 0:
            # Diagonal slash lower portion (original design)
            draw.text((width - 60, height // 2 + 60), str(index + 1),
                      font=_find_font(520), fill=(22, 22, 22), anchor="rm")
            draw.polygon([
                (0, height), (0, height - 320),
                (width, height - 520), (width, height - 200),
            ], fill=(0, 40, 20))
            draw.line([(0, height - 320), (width, height - 520)], fill=NEON, width=6)

        elif style == 1:
            # Left neon panel split — news channel look
            draw.text((80, height // 2 + 40), str(index + 1),
                      font=_find_font(520), fill=(18, 18, 20), anchor="lm")
            draw.rectangle([0, 90, 18, height], fill=NEON)
            draw.rectangle([width // 3, 90, width // 3 + 4, height - 72], fill=(30, 30, 30))
            draw.rectangle([0, height - 230, width // 3, height - 72], fill=(0, 30, 15))
            draw.line([(0, height - 230), (width // 3, height - 230)], fill=NEON, width=4)

        elif style == 2:
            # Horizontal band behind headline — broadcast insert style
            draw.text((width - 60, height // 2), str(index + 1),
                      font=_find_font(520), fill=(20, 22, 20), anchor="rm")
            draw.rectangle([0, 155, width, 500], fill=(0, 22, 11))
            draw.rectangle([0, 155, width, 161], fill=NEON)
            draw.rectangle([0, 494, width, 500], fill=NEON)
            draw.rectangle([0, 0, 10, height], fill=NEON)

        elif style == 3:
            # Inverted slash — top portion accent
            draw.text((60, height // 2 + 80), str(index + 1),
                      font=_find_font(520), fill=(20, 20, 22), anchor="lm")
            draw.polygon([
                (0, 90), (width, 90),
                (width, 350), (0, 220),
            ], fill=(0, 35, 18))
            draw.line([(0, 220), (width, 350)], fill=NEON, width=6)
            draw.rectangle([0, 0, 10, height], fill=NEON)

        else:  # style == 4
            # Corner triangles — dynamic corner energy
            draw.text((width // 2, height // 2 + 60), str(index + 1),
                      font=_find_font(520), fill=(20, 20, 20), anchor="mm")
            draw.polygon([(0, 90), (380, 90), (0, 400)], fill=(0, 35, 18))
            draw.polygon([(width, height - 72), (width - 380, height - 72),
                          (width, height - 380)], fill=(0, 35, 18))
            draw.line([(380, 90), (0, 400)], fill=NEON, width=5)
            draw.line([(width - 380, height - 72), (width, height - 380)], fill=NEON, width=5)
            draw.rectangle([0, 0, 10, height], fill=NEON)

        # ── Left vertical neon bar (shared) ───────────────────────────
        if style not in (1,):
            draw.rectangle([0, 0, 10, height], fill=NEON)

        # ── Top brand strip (shared) ───────────────────────────────────
        draw.rectangle([0, 0, width, 86], fill=(5, 5, 5))
        draw.rectangle([0, 83, width, 89], fill=NEON)

        # FanOrbit logo top-left
        logo_path = os.path.join(ASSETS_DIR, "FanOrbit-logo-transparent.png")
        if not os.path.exists(logo_path):
            logo_path = os.path.join(ASSETS_DIR, "FanOrbit.png")
        if os.path.exists(logo_path):
            try:
                logo = Image.open(logo_path).convert("RGBA")
                logo.thumbnail((170, 68), Image.LANCZOS)
                img_rgba = img.convert("RGBA")
                img_rgba.paste(logo, (18, 9), logo)
                img = img_rgba.convert("RGB")
                draw = ImageDraw.Draw(img)
            except Exception:
                draw.text((20, 43), "FanOrbit", font=_find_font(38), fill=NEON, anchor="lm")
        else:
            draw.text((20, 43), "FanOrbit", font=_find_font(38), fill=NEON, anchor="lm")

        draw.text((width - 24, 43), "WORLD CUP 2026 ⚽",
                  font=_find_font(24), fill=SILVER, anchor="rm")

        # ── Category badge ─────────────────────────────────────────────
        badge = self._get_story_badge(story)
        bw = max(len(badge) * 19 + 44, 160)
        draw.rectangle([18, 102, 18 + bw, 150], fill=NEON)
        draw.text((18 + bw // 2, 126), badge,
                  font=_find_font(30), fill=BLACK, anchor="mm")

        # ── Main headline — auto-shrink to fit canvas ──────────────────
        title = story.get("title", "Football News Update")
        # Wrap into lines (~24 chars per line at large sizes)
        words = title.split()
        lines, cur = [], ""
        for w in words:
            test = (cur + " " + w).strip()
            if len(test) > 24 and cur:
                lines.append(cur)
                cur = w
            else:
                cur = test
        if cur:
            lines.append(cur)
        lines = lines[:3]

        # Find largest font that fits all lines within canvas width
        left_margin = 24
        right_margin = 40
        max_text_w = width - left_margin - right_margin
        font_size = 90
        hfont = _find_font(font_size)
        while font_size > 36:
            widths = [draw.textbbox((0, 0), l.upper(), font=hfont)[2] for l in lines]
            if max(widths) <= max_text_w:
                break
            font_size -= 4
            hfont = _find_font(font_size)
        # always recompute widths with the final hfont
        widths = [draw.textbbox((0, 0), l.upper(), font=hfont)[2] for l in lines]
        line_h = font_size + 14

        y_h = 175
        for line in lines:
            for dx, dy in [(-3, 3), (3, 3), (-3, -3), (3, -3)]:
                draw.text((left_margin + dx, y_h + dy), line.upper(),
                          font=hfont, fill=(0, 0, 0), anchor="lm")
            draw.text((left_margin, y_h), line.upper(),
                      font=hfont, fill=(255, 255, 255), anchor="lm")
            y_h += line_h

        # Neon accent underline
        draw.rectangle([18, y_h + 8, min(width - 18, 18 + max(widths)), y_h + 14],
                       fill=NEON)

        # ── Summary ────────────────────────────────────────────────────
        summary = story.get("summary", "")
        if summary:
            y_s = y_h + 34
            for line in textwrap.fill(summary[:160], width=64).split("\n")[:2]:
                draw.text((left_margin, y_s), line, font=_find_font(30),
                          fill=(190, 190, 190), anchor="lm")
                y_s += 42

        # ── Source tag ─────────────────────────────────────────────────
        source = story.get("source", "")
        if source:
            draw.text((left_margin, height - 102), f"VIA {source.upper()}",
                      font=_find_font(22), fill=(80, 80, 80), anchor="lm")

        # ── Bottom ticker ──────────────────────────────────────────────
        draw.rectangle([0, height - 72, width, height], fill=NEON)
        draw.text((width // 2, height - 34),
                  "  FANORBIT  ⚽  SUBSCRIBE FOR DAILY FOOTBALL  ⚽  WORLD CUP 2026  ",
                  font=_find_font(28), fill=BLACK, anchor="mm")

        img.save(output_path, quality=95)
        return True

    # ── Ken Burns effect ───────────────────────────────────────────
    def _apply_ken_burns(self, image_path, output_path, duration=28, index=0):
        """Animate a still image with Ken Burns (zoom + directional pan). Returns bool."""
        ffmpeg, _ = _get_ffmpeg()
        fps = 30
        total_frames = duration * fps
        # 5 movement styles so each slide feels unique
        style = index % 5
        if style == 0:
            # Zoom in from center
            x = "iw/2-(iw/zoom/2)"
            y = "ih/2-(ih/zoom/2)"
            z = "min(zoom+0.0005,1.5)"
        elif style == 1:
            # Zoom in + slow pan right
            x = "min(iw/2-(iw/zoom/2)+on*0.4, iw-(iw/zoom))"
            y = "ih/2-(ih/zoom/2)"
            z = "min(zoom+0.0004,1.4)"
        elif style == 2:
            # Zoom in + slow pan left
            x = "max(0, iw/2-(iw/zoom/2)-on*0.4)"
            y = "ih/2-(ih/zoom/2)"
            z = "min(zoom+0.0004,1.4)"
        elif style == 3:
            # Zoom OUT from tight crop (starts large, pulls back)
            x = "iw/2-(iw/zoom/2)"
            y = "ih/2-(ih/zoom/2)"
            z = "max(1.0, 1.5-0.0015*on)"
        else:
            # Zoom in + slow upward pan
            x = "iw/2-(iw/zoom/2)"
            y = "max(0, ih/2-(ih/zoom/2)-on*0.3)"
            z = "min(zoom+0.0004,1.4)"

        vf = (
            f"scale={VIDEO_WIDTH * 2}:{VIDEO_HEIGHT * 2},"
            f"zoompan=z='{z}':d={total_frames}:"
            f"x='{x}':y='{y}':"
            f"s={VIDEO_WIDTH}x{VIDEO_HEIGHT},setsar=1"
        )
        cmd = [
            ffmpeg, "-y",
            "-loop", "1", "-i", image_path,
            "-t", str(duration),
            "-vf", vf,
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26",
            "-an", "-r", str(fps),
            output_path
        ]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            return r.returncode == 0 and os.path.exists(output_path) and os.path.getsize(output_path) > 10000
        except Exception as e:
            logger.warning(f"    Ken Burns error: {e}")
            return False

    # ── Helpers ────────────────────────────────────────────────────
    def _fit_image(self, path, tw, th):
        try:
            img = Image.open(path).convert("RGB")
            scale = max(tw/img.width, th/img.height)
            img = img.resize((int(img.width*scale), int(img.height*scale)), Image.LANCZOS)
            left = (img.width - tw)//2
            top  = (img.height - th)//2
            img.crop((left, top, left+tw, top+th)).save(path, quality=92)
        except Exception as e:
            logger.warning(f"    Fit image error: {e}")

    def _hf_prompt(self, story):
        title = story.get("title", "").lower()
        if "world cup" in title:
            return "photorealistic World Cup stadium night packed fans dramatic lights 4k"
        if "transfer" in title:
            return "professional football player stadium cinematic 4k"
        if "goal" in title or "score" in title:
            return "football player scoring epic goal crowd erupting sports photography 4k"
        return "intense football match action stadium crowd cinematic 4k"

    def _fallback_media_item(self, story, index, output_base):
        """Pexels Video → FanOrbit Branded Slide + Ken Burns (no stock photos)."""
        video_path = output_base + ".mp4"
        logger.info(f"    [1] Pexels Video...")
        if self.generate_pexels_video(story, index, video_path):
            logger.info(f"    ✅ Pexels video clip")
            return video_path, True
        # Skip Pexels photo + HF — use branded slide animated with Ken Burns
        img_path = output_base + "_slide.jpg"
        kb_path  = output_base + ".mp4"
        logger.info(f"    [2] FanOrbit branded slide + Ken Burns animation (style {index % 5})...")
        if self.generate_broadcast_slide(story, index, img_path):
            if self._apply_ken_burns(img_path, kb_path, index=index):
                try:
                    os.remove(img_path)
                except Exception:
                    pass
                logger.info(f"    ✅ FanOrbit animated slide (Ken Burns)")
                return kb_path, True
            # Ken Burns failed — return static slide
            logger.info(f"    ✅ FanOrbit branded slide (static fallback)")
            return img_path, False
        return None, False

    # ── Public: one media item ─────────────────────────────────────
    def generate_media_item(self, story, index, output_base):
        """Returns (path, is_video). Cascade: Veo3 → Pexels Video → Pexels Photo → HF → Slide"""
        video_path = output_base + ".mp4"
        logger.info(f"    [0] Veo 3 (Vertex AI)...")
        if self.generate_veo_video(story, video_path, duration=8):
            logger.info(f"    ✅ Veo 3 AI video clip")
            return video_path, True
        return self._fallback_media_item(story, index, output_base)

    # ── Public: batch ──────────────────────────────────────────────
    def generate_batch(self, stories, video_id, count=6):
        """Returns list of (path, is_video, story) tuples.
        Fires all Veo requests in parallel via REST, polls simultaneously,
        falls back to Pexels/Slide for any that fail or time out."""
        logger.info("\n🎨 STEP 4: Generating Media (Veo3 parallel → Pexels → Slide)...")
        pexels_ok = bool(self._pexels_key())
        logger.info(f"  Sources: Veo3=REST (parallel), PexelsVideo={'yes' if pexels_ok else 'no'}, Broadcast=always")
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        batch = stories[:count]

        # ── Phase 1: get token + fire all Veo requests simultaneously ─
        token = None
        try:
            token = self._veo_token()
            veo_ok = True
        except Exception as e:
            logger.warning(f"  Veo token error: {e} — skipping Veo")
            veo_ok = False

        # ops: list of (index, op_name_or_None, output_path, story)
        ops = []
        if veo_ok:
            logger.info(f"  Firing {len(batch)} Veo REST requests in parallel...")
            for i, story in enumerate(batch):
                vpath = os.path.join(OUTPUT_DIR, f"{video_id}_media_{i+1}.mp4")
                prompt = self._veo_prompt(story)
                try:
                    op_name = self._veo_start_rest(prompt, token, duration=8)
                    ops.append((i, op_name, vpath, story))
                    logger.info(f"    [veo {i+1}] started: {prompt[:55]}...")
                except Exception as e:
                    logger.warning(f"    [veo {i+1}] start failed: {e}")
                    ops.append((i, None, vpath, story))

        # ── Phase 2: poll all ops simultaneously via REST ─────────────
        veo_results = {}  # index → True/False
        poll_url = (
            f"https://{GOOGLE_CLOUD_LOCATION}-aiplatform.googleapis.com/v1/"
            f"projects/{GOOGLE_CLOUD_PROJECT}/locations/{GOOGLE_CLOUD_LOCATION}/"
            f"publishers/google/models/{VEO_MODEL}:fetchPredictOperation"
        )
        poll_headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"} if token else {}

        if ops:
            pending = {i: op_name for i, op_name, _, _ in ops if op_name is not None}
            max_wait = 900
            waited = 0
            logger.info(f"  Polling {len(pending)} Veo ops (max {max_wait}s)...")

            while pending and waited < max_wait:
                time.sleep(15)
                waited += 15
                done_now = []
                for idx, op_name in list(pending.items()):
                    try:
                        resp = requests.post(poll_url, headers=poll_headers,
                                             json={"operationName": op_name}, timeout=60)
                        resp.raise_for_status()
                        data = resp.json()
                    except Exception as e:
                        logger.warning(f"    [veo {idx+1}] poll error: {e}")
                        continue
                    done = data.get("done", False)
                    if done:
                        done_now.append((idx, data))

                for idx, data in done_now:
                    pending.pop(idx)
                    vpath = ops[idx][2]
                    if "error" in data:
                        logger.warning(f"    [veo {idx+1}] API error: {data['error']}")
                        veo_results[idx] = False
                        continue
                    try:
                        video_bytes = self._veo_extract_bytes(data, token)
                        raw = vpath + ".raw.mp4"
                        with open(raw, "wb") as f:
                            f.write(video_bytes)
                        ok = self._normalize_clip(raw, vpath, 8)
                        try:
                            os.remove(raw)
                        except Exception:
                            pass
                        veo_results[idx] = ok
                        logger.info(f"    [veo {idx+1}] ✅ done at {waited}s")
                    except Exception as e:
                        logger.warning(f"    [veo {idx+1}] save error: {e}")
                        veo_results[idx] = False

                if pending:
                    logger.info(f"    Waiting... {waited}s, {len(pending)} still pending")

            for idx in pending:
                logger.warning(f"    [veo {idx+1}] timed out after {max_wait}s")
                veo_results[idx] = False

        # ── Phase 3: assemble results, fallback for failed Veo ───────
        items = []
        for i, story in enumerate(batch):
            base = os.path.join(OUTPUT_DIR, f"{video_id}_media_{i+1}")
            vpath = base + ".mp4"
            logger.info(f"  [{i+1}/{count}] {story['title'][:60]}...")
            if veo_results.get(i) and os.path.exists(vpath):
                kb = os.path.getsize(vpath) / 1024
                logger.info(f"  ✅ Veo AI video ({kb:.0f} KB)")
                items.append((vpath, True, story))
                continue
            # Veo failed → fallback cascade (skip Veo in generate_media_item)
            path, is_video = self._fallback_media_item(story, i, base)
            if path and os.path.exists(path):
                kb = os.path.getsize(path) / 1024
                logger.info(f"  ✅ Fallback {'Video' if is_video else 'Image'} ({kb:.0f} KB)")
                items.append((path, is_video, story))
            else:
                logger.warning(f"  ⚠️  All sources failed for item {i+1}")

        vids = sum(1 for _, iv, _ in items if iv)
        logger.info(f"  Total: {len(items)}/{count} ({vids} video clips, {len(items)-vids} images)")
        return items

    # ── Longform: section-aware clip generation ────────────────────

    def _veo_prompt_from_query(self, query, story):
        """Map a section search query to a cinematic Veo3 prompt."""
        combined = query.lower() + " " + story.get("title", "").lower()
        for kw, prompt in VEO_PROMPTS.items():
            if kw in combined:
                return prompt
        return VEO_DEFAULT

    def _normalize_clip_framed(self, input_path, output_path, seconds, add_frame=False):
        """Normalize clip to 1920×1080@30fps. If add_frame, burn a broadcast-style border."""
        ffmpeg, _ = _get_ffmpeg()
        scale = (
            f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT}:"
            f"force_original_aspect_ratio=increase,"
            f"crop={VIDEO_WIDTH}:{VIDEO_HEIGHT},setsar=1"
        )
        if add_frame:
            # Thin neon-green broadcast frame inset 8px from edges
            vf = f"{scale},drawbox=x=8:y=8:w=iw-16:h=ih-16:color=0x00FF57@0.55:t=4"
        else:
            vf = scale
        cmd = [
            ffmpeg, "-y",
            "-stream_loop", "-1", "-i", input_path,
            "-t", str(seconds),
            "-vf", vf,
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26",
            "-an", "-r", "30", output_path
        ]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            return r.returncode == 0 and os.path.exists(output_path) and os.path.getsize(output_path) > 10000
        except Exception as e:
            logger.warning(f"    Normalize+frame error: {e}")
            return False

    def generate_section_clips(self, query, section_idx, video_id,
                                count=4, target_sec=22):
        """Fetch `count` Pexels video clips for one script section.
        Applies broadcast frame to clips from every 3rd section.
        Hard cap: 60s total download per clip, 50 MB max file size."""
        key = self._pexels_key()
        results = []
        if not key:
            return results
        add_frame = (section_idx % 3 == 0)  # broadcast frame on every 3rd section
        MAX_DOWNLOAD_SEC = 60    # hard wall per clip download
        MAX_BYTES        = 50 * 1024 * 1024  # 50 MB cap

        for clip_i in range(count):
            page = (section_idx * 3 + clip_i) % 9 + 1
            out = os.path.join(OUTPUT_DIR, f"{video_id}_sec{section_idx}c{clip_i}.mp4")
            tmp = out + ".tmp.mp4"
            try:
                resp = requests.get(
                    "https://api.pexels.com/videos/search",
                    headers={"Authorization": key},
                    params={"query": query, "per_page": 5, "page": page,
                            "orientation": "landscape", "size": "medium"},
                    timeout=15,
                )
                if resp.status_code != 200:
                    logger.warning(f"    Pexels {resp.status_code} s{section_idx}c{clip_i}")
                    continue
                videos = resp.json().get("videos", [])
                if not videos:
                    continue
                video = videos[clip_i % len(videos)]
                files = sorted(video.get("video_files", []),
                               key=lambda x: x.get("width", 0), reverse=True)
                # Prefer 1080p or 720p; skip anything with no resolution info
                chosen = next((f for f in files
                               if 1280 <= f.get("width", 0) <= 1920), None)
                if not chosen:
                    chosen = files[0] if files else None
                if not chosen:
                    continue

                # Hard-cap: skip known giant files
                file_size = chosen.get("file_size", 0) or 0
                if file_size > MAX_BYTES:
                    logger.info(f"    Skip: {file_size//1024//1024}MB file too large")
                    # Try next smaller file
                    chosen = next(
                        (f for f in files
                         if f.get("width", 0) >= 1280
                         and (f.get("file_size") or MAX_BYTES) <= MAX_BYTES),
                        None
                    )
                    if not chosen:
                        continue

                vid_resp = requests.get(chosen["link"], timeout=30, stream=True)
                if vid_resp.status_code != 200:
                    continue

                # Download with total-time cap
                downloaded = 0
                dl_start = time.time()
                timed_out = False
                with open(tmp, "wb") as f:
                    for chunk in vid_resp.iter_content(65536):
                        if time.time() - dl_start > MAX_DOWNLOAD_SEC:
                            logger.warning(f"    Download timeout s{section_idx}c{clip_i} "
                                           f"({downloaded//1024}KB in {MAX_DOWNLOAD_SEC}s)")
                            timed_out = True
                            break
                        if downloaded > MAX_BYTES:
                            logger.info(f"    Size cap hit s{section_idx}c{clip_i}")
                            timed_out = True
                            break
                        f.write(chunk)
                        downloaded += len(chunk)

                if timed_out:
                    try:
                        os.remove(tmp)
                    except Exception:
                        pass
                    continue

                frame = add_frame and clip_i == 0
                ok = self._normalize_clip_framed(tmp, out, target_sec, add_frame=frame)
                try:
                    os.remove(tmp)
                except Exception:
                    pass
                if ok:
                    results.append((out, True))
            except Exception as e:
                logger.warning(f"    Section clip s{section_idx}c{clip_i}: {e}")
                try:
                    os.remove(tmp)
                except Exception:
                    pass
        return results

    def generate_longform_batch(self, section_queries, primary_story, video_id,
                                 veo_count=None, clips_per_section=None):
        """Generate 35–45 clips for a 12–15 min video.

        Strategy:
        - Fire `veo_count` Veo3 requests (for sections 0, mid, 2/3 of way through)
        - Fetch `clips_per_section` Pexels clips per section (all sections, sequential)
        - Poll Veo3 while Pexels downloads are happening
        - Return flat list of (path, is_video, story) in section order

        Falls back to broadcast slide ONLY if a section gets zero Pexels clips.
        """
        if veo_count is None:
            veo_count = VEO_CLIPS_MAX
        if clips_per_section is None:
            clips_per_section = CLIPS_PER_SECTION

        num_sections = len(section_queries)
        logger.info(f"\n🎨 STEP 4: Generating {num_sections} sections × {clips_per_section} clips "
                    f"(+{veo_count} Veo3)...")
        os.makedirs(OUTPUT_DIR, exist_ok=True)

        # Which sections get a Veo3 clip (hook, early-middle, late-middle)
        veo_indices = []
        if veo_count > 0 and num_sections > 0:
            veo_indices = [0]
            if num_sections >= 4 and veo_count >= 2:
                veo_indices.append(num_sections // 3)
            if num_sections >= 6 and veo_count >= 3:
                veo_indices.append(num_sections * 2 // 3)
            veo_indices = sorted(set(veo_indices))[:veo_count]

        # ── Phase 1: fire Veo3 requests ──────────────────────────────────────
        token = None
        veo_ops   = {}   # section_idx → op_name
        veo_paths = {}   # section_idx → output_path

        if veo_indices:
            try:
                token = self._veo_token()
                for sec_idx in veo_indices:
                    q = section_queries[sec_idx] if sec_idx < num_sections else ""
                    vp = self._veo_prompt_from_query(q, primary_story)
                    out = os.path.join(OUTPUT_DIR, f"{video_id}_veo_s{sec_idx}.mp4")
                    try:
                        op = self._veo_start_rest(vp, token, duration=8)
                        veo_ops[sec_idx]   = op
                        veo_paths[sec_idx] = out
                        logger.info(f"  [veo s{sec_idx}] started: {vp[:55]}...")
                    except Exception as e:
                        logger.warning(f"  [veo s{sec_idx}] start failed: {e}")
            except Exception as e:
                logger.warning(f"  Veo token error: {e} — skipping Veo3")

        # ── Phase 2: fetch Pexels clips (sequential, while Veo polls) ────────
        section_clips = {}  # section_idx → [(path, is_video)]
        for sec_idx, query in enumerate(section_queries):
            logger.info(f"  Section {sec_idx+1}/{num_sections}: {query[:55]}...")
            clips = self.generate_section_clips(
                query, sec_idx, video_id,
                count=clips_per_section, target_sec=SECTION_CLIP_SEC
            )
            if not clips:
                fallback_q = PEXELS_VIDEO_DEFAULTS[sec_idx % len(PEXELS_VIDEO_DEFAULTS)]
                logger.info(f"    → 0 clips, fallback query: {fallback_q[:45]}")
                clips = self.generate_section_clips(
                    fallback_q, sec_idx, video_id, count=2, target_sec=SECTION_CLIP_SEC
                )
            section_clips[sec_idx] = clips
            logger.info(f"    → {len(clips)} clip(s)")

        # ── Phase 3: poll Veo3 ────────────────────────────────────────────────
        veo_results = {}  # section_idx → bool
        if veo_ops and token:
            poll_url = (
                f"https://{GOOGLE_CLOUD_LOCATION}-aiplatform.googleapis.com/v1/"
                f"projects/{GOOGLE_CLOUD_PROJECT}/locations/{GOOGLE_CLOUD_LOCATION}/"
                f"publishers/google/models/{VEO_MODEL}:fetchPredictOperation"
            )
            poll_hdrs = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
            pending = dict(veo_ops)
            max_wait = 900
            waited   = 0
            logger.info(f"  Polling {len(pending)} Veo3 ops (max {max_wait}s)...")
            while pending and waited < max_wait:
                time.sleep(15)
                waited += 15
                done_now = []
                for sec_idx, op_name in list(pending.items()):
                    try:
                        r = requests.post(poll_url, headers=poll_hdrs,
                                          json={"operationName": op_name}, timeout=60)
                        r.raise_for_status()
                        d = r.json()
                        if d.get("done"):
                            done_now.append((sec_idx, d))
                    except Exception as e:
                        logger.warning(f"    [veo s{sec_idx}] poll: {e}")
                for sec_idx, d in done_now:
                    pending.pop(sec_idx)
                    if "error" in d:
                        logger.warning(f"    [veo s{sec_idx}] error: {d['error']}")
                        veo_results[sec_idx] = False
                        continue
                    try:
                        vbytes = self._veo_extract_bytes(d, token)
                        raw = veo_paths[sec_idx] + ".raw.mp4"
                        with open(raw, "wb") as f:
                            f.write(vbytes)
                        ok = self._normalize_clip(raw, veo_paths[sec_idx], 8)
                        try:
                            os.remove(raw)
                        except Exception:
                            pass
                        veo_results[sec_idx] = ok
                        logger.info(f"    [veo s{sec_idx}] ✅ at {waited}s")
                    except Exception as e:
                        logger.warning(f"    [veo s{sec_idx}] save: {e}")
                        veo_results[sec_idx] = False
                if pending:
                    logger.info(f"    {waited}s, {len(pending)} Veo3 still pending")
            for sec_idx in list(pending.keys()):
                logger.warning(f"    [veo s{sec_idx}] timed out")
                veo_results[sec_idx] = False

        # ── Phase 4: assemble flat clip list ─────────────────────────────────
        all_items = []
        for sec_idx, query in enumerate(section_queries):
            # Veo3 clip first (if succeeded)
            vpath = veo_paths.get(sec_idx)
            if vpath and veo_results.get(sec_idx) and os.path.exists(vpath):
                all_items.append((vpath, True, primary_story))

            # Pexels clips
            pex = section_clips.get(sec_idx, [])
            for path, is_video in pex:
                if os.path.exists(path):
                    all_items.append((path, is_video, primary_story))

            # Absolute last resort: broadcast slide (only if section got ZERO clips)
            if not pex and not (vpath and veo_results.get(sec_idx)):
                logger.warning(f"  s{sec_idx}: zero clips — using broadcast slide fallback")
                base = os.path.join(OUTPUT_DIR, f"{video_id}_sec{sec_idx}_fb")
                path, is_video = self._fallback_media_item(primary_story, sec_idx, base)
                if path:
                    all_items.append((path, is_video, primary_story))

        vids = sum(1 for _, iv, _ in all_items if iv)
        logger.info(f"  Total: {len(all_items)} clips ({vids} video, "
                    f"{len(all_items)-vids} image), "
                    f"{sum(1 for s in veo_results.values() if s)} Veo3 succeeded")
        return all_items

    # ── Public: thumbnail ──────────────────────────────────────────
    def generate_thumbnail(self, title, video_id):
        """FanOrbit branded thumbnail: black bg, neon green accents, bold title."""
        logger.info("  Generating FanOrbit thumbnail...")
        out = os.path.join(OUTPUT_DIR, f"{video_id}_thumbnail.jpg")

        # Try to get a background photo to overlay
        bg_path = os.path.join(OUTPUT_DIR, f"{video_id}_thumb_bg.jpg")
        bg_story = {"title": "football stadium crowd night lights",
                    "summary": "", "source": ""}
        has_bg = (
            self.generate_pexels_photo(bg_story, bg_path, 1280, 720) or
            self.generate_huggingface(
                "dramatic football stadium night crowd cinematic wide shot 4k",
                bg_path, 1280, 720)
        )

        self._make_fanorbit_thumbnail(title, out, bg_path if has_bg else None)

        if has_bg and os.path.exists(bg_path):
            try:
                os.remove(bg_path)
            except Exception:
                pass

        logger.info(f"  ✅ FanOrbit thumbnail: {out}")
        return out

    def _make_fanorbit_thumbnail(self, title, out_path, bg_path=None):
        """FanOrbit brand style: black/silver/neon-green, bold Impact text."""
        NEON = (0, 255, 87)
        SILVER = (192, 192, 192)
        BLACK = (5, 5, 5)
        w, h = 1280, 720

        if bg_path and os.path.exists(bg_path):
            img = Image.open(bg_path).convert("RGB").resize((w, h), Image.LANCZOS)
            # Dark overlay so text is readable
            overlay = Image.new("RGBA", (w, h), (0, 0, 0, 175))
            img = img.convert("RGBA")
            img = Image.alpha_composite(img, overlay).convert("RGB")
        else:
            img = Image.new("RGB", (w, h), BLACK)

        draw = ImageDraw.Draw(img)

        # Neon green accent bars
        draw.rectangle([0, 0, w, 7], fill=NEON)
        draw.rectangle([0, h - 7, w, h], fill=NEON)
        draw.rectangle([0, 0, 8, h], fill=NEON)

        # FanOrbit logo top-left
        logo_path = os.path.join(ASSETS_DIR, "FanOrbit-logo-transparent.png")
        if not os.path.exists(logo_path):
            logo_path = os.path.join(ASSETS_DIR, "FanOrbit.png")
        if os.path.exists(logo_path):
            try:
                logo = Image.open(logo_path).convert("RGBA")
                logo.thumbnail((160, 70), Image.LANCZOS)
                img.paste(logo, (20, 14), logo)
            except Exception:
                draw.text((20, 30), "FanOrbit", font=_find_font(36), fill=NEON, anchor="lm")
        else:
            draw.text((20, 30), "FanOrbit", font=_find_font(36), fill=NEON, anchor="lm")

        # "BREAKING" badge
        badge_x1, badge_y1, badge_x2, badge_y2 = 20, 90, 215, 132
        draw.rectangle([badge_x1, badge_y1, badge_x2, badge_y2], fill=NEON)
        draw.text(((badge_x1 + badge_x2) // 2, (badge_y1 + badge_y2) // 2),
                  "BREAKING", font=_find_font(26), fill=BLACK, anchor="mm")

        # Main headline — large bold Impact text, centered
        import textwrap
        lines = textwrap.fill(title.upper(), width=20).split("\n")[:3]
        total_text_h = len(lines) * 110
        y = (h - total_text_h) // 2 + 30
        for line in lines:
            # Shadow
            draw.text((w // 2 + 3, y + 3), line, font=_find_font(96),
                      fill=(0, 0, 0), anchor="mm")
            draw.text((w // 2, y), line, font=_find_font(96),
                      fill=(255, 255, 255), anchor="mm")
            y += 108

        # Channel branding — bottom
        draw.text((w // 2, h - 28), f"FanOrbit  •  Football",
                  font=_find_font(28), fill=SILVER, anchor="mm")

        img.save(out_path, quality=95)
