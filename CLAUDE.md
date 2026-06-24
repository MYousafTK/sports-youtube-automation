# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Purpose

Fully automated YouTube channel pipeline for football (soccer) news videos. Scrapes news → generates AI script → creates voiceover → fetches/generates media → assembles video → uploads to YouTube. Zero cost using only free API tiers. Target: 2 videos/day during World Cup 2026.

## Commands

```bash
# Install
pip install -r requirements.txt
# FFmpeg must be installed separately and on PATH

# Run (test mode, no upload)
python main.py --dry-run

# Run (full pipeline + upload)
python main.py

# Run scheduled (2x/day at 09:00 and 18:00, loops indefinitely)
python main.py --schedule

# One-time Vertex AI auth (required before Veo3 will work)
gcloud auth application-default login

# Quick module smoke-tests (no API keys needed for RSS)
python -c "from modules.news_scraper import FootballNewsScraper; s = FootballNewsScraper(); print(s.fetch_rss_feeds()[:1])"
python -c "from config import GROQ_API_KEY; print('Groq key set:', bool(GROQ_API_KEY))"
ffmpeg -version

# Validate Veo3 REST API integration
python test_veo.py
```

No test framework, no linter config. Validation is via `--dry-run` and inspecting `output/` and `logs/`.

## Architecture

**Linear 8-step pipeline.** Each module is independent and passes data forward. `main.py` orchestrates; modules do not call each other.

```
news_scraper → news_filter → script_generator → voice_generator → image_generator → video_assembler → caption_generator → youtube_uploader
```

### Module responsibilities

| Module | Input | Output |
|--------|-------|--------|
| `news_scraper.py` | RSS/NewsAPI/Guardian | Raw story dicts from all sources |
| `news_filter.py` | Raw stories | Top 5 stories scored + deduplicated with category diversity |
| `script_generator.py` | Story list | Script text + metadata (title/description/tags/chapters) |
| `voice_generator.py` | Script text | MP3 audio file |
| `image_generator.py` | Stories + video_id | 6 media items (video clips or images) + thumbnail |
| `video_assembler.py` | Media items + audio + metadata | `{id}_final.mp4` (1920×1080) + `{id}_shorts.mp4` (1080×1920) |
| `caption_generator.py` | Script + audio + video | Captioned MP4 + SRT file |
| `youtube_uploader.py` | Video paths + script data | YouTube video URLs |

### Fallback chains (critical pattern)

Every external dependency has a fallback. Never remove a fallback without adding another.

- **Script AI**: Groq `llama-3.1-8b-instant` (14,400 req/day) → Gemini `gemini-2.0-flash-lite` (1,500/day)
- **TTS**: ElevenLabs (10K chars/month, if `ELEVENLABS_API_KEY` set) → `edge-tts` Microsoft neural (unlimited) → gTTS Google (unlimited)
- **Media**: Veo3 Vertex AI video → Pexels video → Pexels photo → Hugging Face FLUX image → broadcast slide (guaranteed)

### FFmpeg usage

Modules call FFmpeg via `subprocess.run()` with direct CLI commands — **not** moviepy's wrapper. FFmpeg exe path is detected via `imageio_ffmpeg.get_ffmpeg_exe()`. Avoid switching to moviepy-only abstractions; the raw subprocess approach is intentional for reliability.

### News filtering (news_filter.py)

`NewsFilter.score_story()` weights by keyword urgency (transfer/injury/sacked = 28–30 pts), named players (Mbappé/Haaland = 20 pts), teams (15 pts), and recency (3h = 25 pts, 24h = 10 pts). `filter_and_rank()` enforces a max-2-per-category cap across: `breaking_news`, `match_recap`, `player_story`, `viral_moment`, `football_facts`.

### Script generation (script_generator.py)

The AI response must contain `===VIDEO_METADATA===` as a delimiter. Everything before it is the spoken script; everything after is parsed as structured metadata (title, description, tags, chapters, shorts_title, shorts_description). If the delimiter is missing, the entire response is treated as the script with fallback metadata.

### Media generation (image_generator.py)

Veo3 requests fire in parallel via REST (`predictLongRunning`) and poll simultaneously (900s max timeout). `image_generator.py` uses the Vertex AI REST API directly with ADC bearer tokens — **not** the `google.genai` SDK (that SDK approach is only in `test_veo.py`). The broadcast slide fallback creates 5 distinct neon-green branded slide designs using Pillow — it always succeeds.

### Video assembly (video_assembler.py)

1. Creates 3-second broadcast title card
2. Normalizes all media to 1920×1080 @ 30fps
3. Concatenates clips + voiceover
4. Adds overlays: logo (top-right), subscribe bug (8–14s), lower-thirds (timed per story)
5. Prepends `assets/FanOrbit-Intro.mp4` (if present) and appends a 2-second branded outro
6. Creates Shorts version: blurred landscape background + centered original clip, cropped to 1080×1920, ≤55s

Assets (`assets/logo.png`, `assets/subscribe_bug.png`) are generated once on first run. Intro videos (`assets/FanOrbit-Intro*.mp4`) are manual assets — not auto-generated.

### YouTube upload (youtube_uploader.py)

OAuth2 with token persisted to `youtube_token.pickle`. Quota: 10,000 units/day; each upload ~1,600 units → safe limit is ~6 uploads/day. Client secret file path set in `config.py`.

## Configuration

All API keys and settings live in `config.py`. Key settings:

```python
GROQ_API_KEY                 # https://console.groq.com
GEMINI_API_KEY               # https://aistudio.google.com
NEWS_API_KEY                 # https://newsapi.org
GUARDIAN_API_KEY             # https://bonobo.capi.gutools.co.uk
PEXELS_API_KEY               # https://www.pexels.com/api
HUGGINGFACE_TOKEN            # https://huggingface.co/settings/tokens
GOOGLE_CLOUD_PROJECT         # GCP project ID for Vertex AI (Veo3)
GOOGLE_CLOUD_LOCATION        # GCP region, e.g. "us-central1"
VEO_MODEL                    # Vertex AI model, e.g. "veo-3.1-generate-001"
YOUTUBE_CLIENT_SECRET_FILE   # path to client_secret.json from Google Cloud
ELEVENLABS_API_KEY           # optional; enables premium TTS (10K chars/month free)
ELEVENLABS_VOICE_ID          # ElevenLabs voice ID to use
```

Channel-level settings also in `config.py`: `CHANNEL_NAME`, `TTS_VOICE`, `VIDEOS_PER_DAY`, `UPLOAD_TIMES`, `UPLOAD_PRIVACY`, `SCRIPT_WORD_COUNT`.

## Output structure

```
output/   ← generated videos and intermediate files (safe to delete between runs)
assets/   ← logo.png, subscribe_bug.png (auto-created), FanOrbit-Intro*.mp4 (manual, keep)
logs/     ← pipeline_YYYYMMDD.log per run
youtube_token.pickle  ← OAuth2 token (keep, re-auth required if deleted)
```

## Known constraints

- `moviepy==1.0.3` is pinned — newer versions have API changes that break `video_assembler.py`
- `numpy==1.26.4` is pinned for moviepy compatibility
- Windows path handling in FFmpeg concat lists uses forward-slash escaping — test on the target OS before changing path logic
- YouTube quota resets at midnight Pacific time; `--schedule` does not track intra-day quota usage
- `test_veo.py` uses the `google.genai` SDK, which differs from the REST approach in `image_generator.py` — keep them in sync if changing Veo3 integration
