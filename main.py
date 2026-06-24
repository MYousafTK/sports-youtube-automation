"""
╔══════════════════════════════════════════════════════════════╗
║          FOOTBALL AI YOUTUBE CHANNEL - MAIN PIPELINE         ║
║                   100% Free to Run!                          ║
╚══════════════════════════════════════════════════════════════╝

FULL AUTOMATED PIPELINE:
  1. 📡 Scrape football news (RSS + NewsAPI + Guardian)
  2. ✍️  Generate script (Groq AI - free / Gemini - free)
  3. 🎙️  Create voiceover (edge-tts - completely free)
  4. 🎨  Generate images (Pollinations.ai - completely free)
  5. 🎬  Assemble video (FFmpeg + MoviePy - free)
  6. 📤  Upload to YouTube (YouTube Data API - free)

USAGE:
  python main.py              → Run full pipeline once
  python main.py --dry-run    → Test without uploading
  python main.py --schedule   → Run on schedule (2x/day)
  python main.py --shorts     → Also create Shorts version
"""

import os
import sys
import logging
import argparse
import schedule
import shutil
import glob
import time
from datetime import datetime

# Force UTF-8 output on Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if sys.stderr.encoding != 'utf-8':
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Setup logging
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(f"logs/pipeline_{datetime.now().strftime('%Y%m%d')}.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

from config import (VIDEOS_PER_DAY, UPLOAD_TIMES, AUTO_UPLOAD, OUTPUT_DIR,
                    YOUTUBE_CLIENT_SECRET_FILE, VEO_CLIPS_MAX)


# ── Output housekeeping ────────────────────────────────────────────────────────

_TEMP_PATTERNS = [
    "_lt_*.png", "_shorts_top.png", "_shorts_bot.png",
    "*_raw.mp4", "*_norm_*.mp4", "*_tc.jpg", "*_tc.mp4",
    "*_concat.txt", "*_outro_norm.mp4", "*_outro.mp4", "*_outro.png",
    "*_intro_norm.mp4", "*_slide.jpg", "*_thumb_bg.jpg",
]


def _clean_temp_files(video_id=None):
    """Delete intermediate/temp files from output dir.
    If video_id given, only clean that video's temp files."""
    removed = 0
    for pat in _TEMP_PATTERNS:
        prefix = f"{video_id}{pat.lstrip('*')}" if video_id and not pat.startswith("_") else pat
        for f in glob.glob(os.path.join(OUTPUT_DIR, prefix)):
            try:
                os.remove(f)
                removed += 1
            except Exception:
                pass
    if removed:
        logger.info(f"  🧹 Cleaned {removed} temp files")


def _organize_video(video_id, video_paths):
    """Move all video_id output files into output/{video_id}/ subfolder."""
    dest = os.path.join(OUTPUT_DIR, video_id)
    os.makedirs(dest, exist_ok=True)

    # Move every file that starts with video_id
    moved = []
    for f in glob.glob(os.path.join(OUTPUT_DIR, f"{video_id}_*")):
        if os.path.isfile(f):
            target = os.path.join(dest, os.path.basename(f))
            try:
                shutil.move(f, target)
                moved.append(os.path.basename(f))
            except Exception as e:
                logger.warning(f"  Could not move {f}: {e}")

    logger.info(f"  📁 Organized {len(moved)} files → output/{video_id}/")

    # Update returned paths to point into subfolder
    if video_paths:
        for key, val in list(video_paths.items()):
            if val and isinstance(val, str) and os.path.basename(val).startswith(video_id):
                new_path = os.path.join(dest, os.path.basename(val))
                if os.path.exists(new_path):
                    video_paths[key] = new_path

    return dest
from modules.news_scraper import FootballNewsScraper
from modules.news_filter import NewsFilter
from modules.script_generator import ScriptGenerator
from modules.voice_generator import VoiceGenerator
from modules.image_generator import ImageGenerator
from modules.video_assembler import VideoAssembler
from modules.caption_generator import CaptionGenerator
from modules.youtube_uploader import YouTubeUploader


def run_pipeline(dry_run=False, video_type="news"):
    """Run the complete longform video creation pipeline.

    video_type: "news"  — breaking/trending news, uses FanOrbit intro jingle
                "story" — deep-dive analysis/feature, direct video start
    """

    banner = f"""
╔══════════════════════════════════════════════╗
║     ⚽ FANORBIT PIPELINE [{video_type.upper():^5}] STARTING ⚽      ║
╚══════════════════════════════════════════════╝"""
    logger.info(banner)

    video_id = f"fanorbit_{video_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    logger.info(f"📋 Video ID: {video_id}")

    results = {"video_id": video_id, "success": False, "video_type": video_type}

    try:
        # ─────────────────────────────────────────
        # STEP 1: Scrape + Filter → pick top story
        # ─────────────────────────────────────────
        scraper = FootballNewsScraper()
        raw_stories = scraper.get_top_stories(count=10)

        if not raw_stories:
            logger.error("❌ No stories found! Check RSS feeds.")
            return results

        news_filter = NewsFilter()
        ranked = news_filter.filter_and_rank(raw_stories, count=5)

        # Story type: pick 2nd-ranked for variety if available
        primary_story = ranked[1] if video_type == "story" and len(ranked) > 1 else ranked[0]
        stories = [primary_story]  # single story for longform
        results["stories_count"] = 1
        logger.info(f"  📰 Selected: {primary_story['title'][:70]}")

        # ─────────────────────────────────────────
        # STEP 2: Generate Longform Script (~2000 words)
        # ─────────────────────────────────────────
        script_gen = ScriptGenerator()
        script_data = script_gen.generate_longform(primary_story, video_type=video_type)

        if not script_data:
            logger.error("❌ Script generation failed! Check AI API keys.")
            return results

        section_queries = script_data.get("section_queries", [])
        results["title"] = script_data["title"]
        logger.info(f"\n  📌 VIDEO TITLE: {script_data['title']}")
        logger.info(f"  📋 Sections: {len(section_queries)}")

        # ─────────────────────────────────────────
        # STEP 3: Generate Voiceover
        # ─────────────────────────────────────────
        voice_gen = VoiceGenerator()
        audio_path = voice_gen.generate(script_data["script"], video_id)

        if not audio_path:
            logger.error("❌ Voice generation failed!")
            return results

        results["audio_path"] = audio_path

        # ─────────────────────────────────────────
        # STEP 4: Generate Media (section-aware, longform)
        # ─────────────────────────────────────────
        img_gen = ImageGenerator()

        if section_queries:
            media_items = img_gen.generate_longform_batch(
                section_queries, primary_story, video_id,
                veo_count=VEO_CLIPS_MAX
            )
        else:
            # Fallback if AI didn't produce section queries
            logger.warning("  No section queries — using legacy batch (6 clips)")
            media_items = img_gen.generate_batch(stories, video_id, count=6)

        thumbnail_path = img_gen.generate_thumbnail(script_data["title"], video_id)
        results["images_count"] = len(media_items)

        # ─────────────────────────────────────────
        # STEP 5: Assemble Video
        # ─────────────────────────────────────────
        assembler = VideoAssembler()
        video_paths = assembler.create_video(
            media_items, audio_path,
            script_data["title"], stories, video_id,
            video_type=video_type
        )

        if not video_paths or not video_paths.get("main"):
            logger.error("❌ Video assembly failed! Check FFmpeg installation.")
            return results

        video_paths["thumbnail"] = thumbnail_path
        results["video_paths"] = video_paths

        # ─────────────────────────────────────────
        # STEP 5b: Burn Captions
        # ─────────────────────────────────────────
        caption_gen = CaptionGenerator()
        captioned_main, srt_path = caption_gen.generate(
            script_data["script"], audio_path, video_paths["main"], video_id
        )
        if srt_path:
            video_paths["srt"] = srt_path

        # ─────────────────────────────────────────
        # STEP 5c: Add intro/outro (news=intro+outro, story=outro only)
        # ─────────────────────────────────────────
        logger.info(f"  Adding {'intro + outro' if video_type == 'news' else 'outro only'}...")
        branded_path = assembler._add_intro_outro(captioned_main, video_id,
                                                   video_type=video_type)
        video_paths["main"] = branded_path

        # ─────────────────────────────────────────
        # STEP 5d: Get audio duration for chapter timestamps
        # ─────────────────────────────────────────
        try:
            from modules.caption_generator import CaptionGenerator as _CG
            audio_duration = _CG()._get_audio_duration(audio_path)
            video_paths["audio_duration"] = audio_duration
        except Exception:
            video_paths["audio_duration"] = None

        # ─────────────────────────────────────────
        # STEP 5e: Save YouTube metadata JSON
        # ─────────────────────────────────────────
        import json as _json
        metadata = {
            "video_id":          video_id,
            "title":             script_data.get("title", ""),
            "description":       script_data.get("description", ""),
            "tags":              script_data.get("tags", []),
            "chapters":          script_data.get("chapters", []),
            "shorts_title":      script_data.get("shorts_title", ""),
            "shorts_description":script_data.get("shorts_description", ""),
        }
        meta_path = os.path.join(OUTPUT_DIR, f"{video_id}_metadata.json")
        with open(meta_path, "w", encoding="utf-8") as f:
            _json.dump(metadata, f, indent=2, ensure_ascii=False)
        video_paths["metadata"] = meta_path
        logger.info(f"  📋 Metadata saved: {meta_path}")

        # ─────────────────────────────────────────
        # STEP 5f: Clean temp files + organize
        # ─────────────────────────────────────────
        _clean_temp_files(video_id)
        video_folder = _organize_video(video_id, video_paths)
        results["video_folder"] = video_folder

        # ─────────────────────────────────────────
        # STEP 6: Upload to YouTube
        # ─────────────────────────────────────────
        if AUTO_UPLOAD and not dry_run:
            uploader = YouTubeUploader()
            if not os.path.exists(YOUTUBE_CLIENT_SECRET_FILE):
                logger.warning(f"  ⚠️  {YOUTUBE_CLIENT_SECRET_FILE} not found — skipping upload")
                logger.info(f"  📁 Video ready at: {video_paths.get('main')}")
            else:
                upload_results = uploader.upload(video_paths, script_data)
                results["youtube"] = upload_results
                logger.info(f"\n  🎉 UPLOADED!")
        else:
            logger.info("\n  ⏭️  Upload skipped (dry_run=True or AUTO_UPLOAD=False)")
            logger.info(f"  📁 Video saved at: {video_paths.get('main')}")

        results["success"] = True

    except KeyboardInterrupt:
        logger.info("\n⛔ Pipeline interrupted by user")
    except Exception as e:
        logger.error(f"\n❌ Pipeline error: {e}", exc_info=True)

    # ─────────────────────────────────────────
    # Summary Report
    # ─────────────────────────────────────────
    logger.info("\n" + "═" * 50)
    logger.info("📊 PIPELINE SUMMARY")
    logger.info("═" * 50)
    logger.info(f"  Status:  {'✅ SUCCESS' if results['success'] else '❌ FAILED'}")
    logger.info(f"  Video:   {results.get('title', 'N/A')}")
    logger.info(f"  Folder:  {results.get('video_folder', 'N/A')}")
    logger.info(f"  Stories: {results.get('stories_count', 0)}")
    logger.info(f"  Images:  {results.get('images_count', 0)}")
    if results.get("youtube"):
        yt = results["youtube"]
        if yt.get("main"):
            logger.info(f"  URL:     https://youtube.com/watch?v={yt['main']}")
        if yt.get("shorts"):
            logger.info(f"  Shorts:  https://youtube.com/shorts/{yt['shorts']}")
    logger.info("═" * 50)

    return results


def run_scheduler():
    """Run 2 videos/day: news at first slot, story at second slot."""
    logger.info(f"⏰ Scheduler started — news @ {UPLOAD_TIMES[0]}, "
                f"story @ {UPLOAD_TIMES[1] if len(UPLOAD_TIMES) > 1 else UPLOAD_TIMES[0]}")

    schedule.every().day.at(UPLOAD_TIMES[0]).do(run_pipeline, video_type="news")
    if len(UPLOAD_TIMES) > 1:
        schedule.every().day.at(UPLOAD_TIMES[1]).do(run_pipeline, video_type="story")

    logger.info("  🟢 Scheduler running... Press Ctrl+C to stop\n")
    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="FanOrbit Football YouTube Pipeline")
    parser.add_argument("--dry-run", action="store_true",
                        help="Run without uploading to YouTube")
    parser.add_argument("--schedule", action="store_true",
                        help="Run on automatic schedule (news @ 09:00, story @ 18:00)")
    parser.add_argument("--video-type", choices=["news", "story"], default="news",
                        help="Video format: 'news' (breaking) or 'story' (deep-dive analysis)")
    args = parser.parse_args()

    if args.schedule:
        run_scheduler()
    else:
        run_pipeline(dry_run=args.dry_run, video_type=args.video_type)
