# ⚽ Football AI YouTube Channel — Complete Project Plan
> This document is written for **Claude Code** to fully understand the project,
> continue development, debug issues, and extend features.
> Read this entirely before touching any file.

---

## 🧠 Project Origin & Idea

The user wants to build a **fully automated YouTube channel** focused on **football (soccer) news**,
timed to capitalize on the **2026 FIFA World Cup** currently underway.

### Original Idea Journey
1. User initially considered using **EasySlice.ai** — a paid tool that connects to the FIFA
   YouTube channel, auto-detects viral moments, clips them, and reposts to other platforms.
2. We identified a **critical problem**: re-uploading FIFA/broadcast footage — even AI-stylized —
   triggers YouTube Content ID claims. FIFA and broadcasters (beIN Sports, Fox, BBC) are among
   the most aggressive copyright enforcers. Result: revenue goes to them, channel gets strikes,
   eventual termination.
3. We pivoted to a **fully original content model**: scrape football news articles → AI writes
   a script → AI voiceover → AI images → assembled video → auto-uploaded to YouTube.
4. This approach is **100% copyright-safe** because:
   - Facts/news are not copyrightable
   - Script is AI-generated (original)
   - Voiceover is AI-generated (original)
   - Images are AI-generated (original)
   - No broadcast footage used at all

### Inspiration Channel
The user shared a screenshot of **"Happy Kids"** YouTube channel (@HappyKidsKids):
- 8.86K subscribers, 184 videos
- Pixar-style 3D animated stories, AI voiceover
- Proven model: fully AI-generated content, monetized
- User wants to replicate this model but for football news

---

## 🎯 Project Goals

1. **Primary**: Build an automated pipeline that produces 1-2 football news videos per day
2. **Monetization target**: Reach YouTube Partner Program requirements (1,000 subs + 4,000 watch hours)
3. **Cost target**: $0/month — use only free APIs and open source tools
4. **Timing**: World Cup 2026 is live now — high search volume, ideal moment to launch
5. **Scale**: Eventually post to YouTube Shorts, Instagram Reels, TikTok from same pipeline

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    DAILY AUTOMATION LOOP                     │
│                   (runs 2x/day via scheduler)               │
└─────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────┐     ┌──────────────────────────────────────┐
│  MODULE 1       │     │  Sources:                            │
│  News Scraper   │────▶│  • RSS: BBC Sport, ESPN, Sky Sports  │
│  (free)         │     │  • NewsAPI (100 req/day free)        │
└─────────────────┘     │  • The Guardian API (free)           │
         │              └──────────────────────────────────────┘
         ▼ top 5 stories
┌─────────────────┐     ┌──────────────────────────────────────┐
│  MODULE 2       │     │  AI APIs (both free):                │
│  Script         │────▶│  • Groq/llama3 PRIMARY (14,400/day) │
│  Generator      │     │  • Gemini 1.5 Flash FALLBACK (1500) │
└─────────────────┘     └──────────────────────────────────────┘
         │ script + title + description + tags
         ▼
┌─────────────────┐     ┌──────────────────────────────────────┐
│  MODULE 3       │     │  TTS engines (all free):             │
│  Voice          │────▶│  • edge-tts PRIMARY (unlimited)     │
│  Generator      │     │  • gTTS FALLBACK (unlimited)        │
└─────────────────┘     │  • ElevenLabs OPTIONAL (10K/month)  │
         │ .mp3 voiceover
         ▼
┌─────────────────┐     ┌──────────────────────────────────────┐
│  MODULE 4       │     │  Image sources (all free):           │
│  Image          │────▶│  • Pollinations.ai PRIMARY (unlim.) │
│  Generator      │     │  • Hugging Face FALLBACK (free tier)│
└─────────────────┘     └──────────────────────────────────────┘
         │ 6x background images + 1 thumbnail
         ▼
┌─────────────────┐     ┌──────────────────────────────────────┐
│  MODULE 5       │     │  Tools (all free):                   │
│  Video          │────▶│  • FFmpeg (video assembly)          │
│  Assembler      │     │  • MoviePy (Python video editing)   │
└─────────────────┘     │  • Pillow (title cards, overlays)   │
         │ main.mp4 + shorts.mp4
         ▼
┌─────────────────┐     ┌──────────────────────────────────────┐
│  MODULE 6       │     │  YouTube Data API v3 (free):         │
│  YouTube        │────▶│  • 10,000 quota units/day           │
│  Uploader       │     │  • ~6 uploads/day on free tier      │
└─────────────────┘     │  • OAuth2 authentication            │
                        └──────────────────────────────────────┘
```

---

## 📁 Project File Structure

```
football_automation/
├── plan.md                  ← THIS FILE (read first)
├── main.py                  ← Entry point, orchestrates all modules
├── config.py                ← All settings and API keys
├── requirements.txt         ← Python dependencies
├── README.md                ← End-user setup guide
├── client_secret.json       ← YouTube OAuth (user must download from Google)
├── youtube_token.pickle     ← Auto-created after first YouTube auth
│
├── modules/
│   ├── __init__.py          ← (needs to be created)
│   ├── news_scraper.py      ← Module 1: Fetch news
│   ├── script_generator.py  ← Module 2: AI script writing
│   ├── voice_generator.py   ← Module 3: Text-to-speech
│   ├── image_generator.py   ← Module 4: AI image generation
│   ├── video_assembler.py   ← Module 5: Video assembly
│   └── youtube_uploader.py  ← Module 6: YouTube upload
│
├── output/                  ← Generated files saved here
│   ├── {video_id}_voice.mp3
│   ├── {video_id}_bg_1.jpg  ← Background images
│   ├── {video_id}_bg_2.jpg
│   ├── {video_id}_thumbnail.jpg
│   ├── {video_id}_final.mp4 ← Main video (landscape 1920x1080)
│   └── {video_id}_shorts.mp4 ← Shorts version (portrait 1080x1920, <60s)
│
├── assets/                  ← Static assets (intro music, logo, etc.)
└── logs/                    ← Daily log files (pipeline_YYYYMMDD.log)
```

---

## 🔑 Free APIs Reference

| API | Purpose | Free Limit | Get Key URL |
|-----|---------|-----------|-------------|
| **Groq** | Script generation (primary) | 14,400 req/day | https://console.groq.com |
| **Gemini 1.5 Flash** | Script generation (fallback) | 1,500 req/day | https://aistudio.google.com/app/apikey |
| **NewsAPI** | Football news articles | 100 req/day | https://newsapi.org/register |
| **The Guardian API** | Football news articles | Very generous | https://bonobo.capi.gutools.co.uk/register/developer |
| **RSS Feeds** | News (no key needed) | Unlimited | Built-in, no signup |
| **edge-tts** | Voiceover (no key needed) | Unlimited | `pip install edge-tts` |
| **gTTS** | Voiceover fallback (no key) | Unlimited | `pip install gtts` |
| **Pollinations.ai** | AI image generation (no key) | Unlimited | https://image.pollinations.ai |
| **Hugging Face** | Image fallback | Free tier | https://huggingface.co/settings/tokens |
| **YouTube Data API v3** | Upload videos | 10K units/day | https://console.cloud.google.com |
| **ElevenLabs** | Premium voice (optional) | 10K chars/month | https://elevenlabs.io |

### No-Key-Needed Tools (Install Only)
- **edge-tts**: Microsoft neural voices, completely free, best quality
- **Pollinations.ai**: REST API, no auth, no rate limit documented
- **FFmpeg**: Video processing, install system-wide
- **MoviePy**: Python wrapper over FFmpeg

---

## ⚙️ Configuration (config.py)

All settings are in `config.py`. Key variables:

```python
# API Keys (user must fill these in)
GROQ_API_KEY = "gsk_..."
GEMINI_API_KEY = "AIza..."
NEWS_API_KEY = "abc123..."
GUARDIAN_API_KEY = "abc123..."
YOUTUBE_CLIENT_SECRET_FILE = "client_secret.json"

# Channel identity
CHANNEL_NAME = "Football Daily News"

# Video specs
VIDEO_WIDTH = 1920
VIDEO_HEIGHT = 1080
VIDEO_FPS = 30

# Voice
TTS_VOICE = "en-US-ChristopherNeural"  # Best free news anchor voice

# AI model preference
AI_MODEL_PRIMARY = "groq"   # "groq" or "gemini"
GROQ_MODEL = "llama3-8b-8192"
GEMINI_MODEL = "gemini-1.5-flash"

# Schedule
VIDEOS_PER_DAY = 2
UPLOAD_TIMES = ["09:00", "18:00"]
```

---

## 🚀 How to Run

```bash
# Install dependencies
pip install -r requirements.txt

# Install FFmpeg (required for video)
# Windows: download from ffmpeg.org, add to PATH
# Mac:     brew install ffmpeg
# Linux:   sudo apt install ffmpeg

# Test run (no upload)
python main.py --dry-run

# Single run with upload
python main.py

# Run on automatic schedule (2x/day)
python main.py --schedule

# Run in background on Linux/Mac
nohup python main.py --schedule > logs/scheduler.log 2>&1 &
```

---

## 🎬 Video Format Details

### Main Video (YouTube)
- Resolution: 1920×1080 (Full HD landscape)
- Duration: ~3 minutes (350-word script at ~120 words/min)
- Format: MP4, H.264, AAC audio 192kbps
- Structure:
  - 0:00–0:03 — Title card (AI-generated with Pillow)
  - 0:03–3:00 — AI background images slideshow + voiceover
  - Subtle Ken Burns zoom effect on each image (via FFmpeg zoompan)

### Shorts Version (YouTube Shorts)
- Resolution: 1080×1920 (vertical 9:16)
- Duration: 55 seconds max (YouTube Shorts must be under 60s)
- Created by: cropping + trimming the main video
- Title suffix: `#Shorts #Football`

### Thumbnail
- Resolution: 1280×720
- Generated by Pollinations.ai with dramatic football prompt
- Uploaded separately via YouTube API after video upload

---

## 📜 Script Generation Details

The AI prompt instructs the model to:
1. Write ~350 words (3 min at speaking pace)
2. Start with a hook — exciting first sentence
3. Cover all 5 news stories naturally
4. Use transitions: "Meanwhile...", "In other news...", "Turning to..."
5. End with call-to-action: like, subscribe, comment
6. No stage directions, no bullet points (it's read aloud)
7. Also output: SEO title (60 chars), 150-word description, 15 tags

Output is parsed by splitting on `===VIDEO_METADATA===` delimiter.

---

## 🎙️ Voice Options (edge-tts — all free)

```
en-US-ChristopherNeural  ← DEFAULT: American male, professional news
en-US-GuyNeural          ← Energetic, great for sports highlights
en-GB-RyanNeural         ← British male, authoritative BBC style
en-GB-SoniaNeural        ← British female, clear and professional
en-AU-WilliamNeural      ← Australian male, casual sports style
```
Change in `config.py` → `TTS_VOICE`

---

## 🖼️ Image Generation Details

- Tool: Pollinations.ai (https://image.pollinations.ai/prompt/{prompt})
- No API key, no signup, completely free
- 6 images generated per video (one per story + extras)
- Each image is context-aware based on story keywords:
  - Player name detected → player action prompt
  - "world cup" detected → stadium/trophy prompt
  - "transfer" detected → signing ceremony prompt
  - "goal/score" detected → celebration prompt
- Thumbnail uses separate "dramatic poster" style prompt
- 1-second delay between requests (polite usage of free service)

---

## 📰 News Sources

### RSS Feeds (no key, unlimited)
```python
RSS_FEEDS = [
    "https://feeds.bbci.co.uk/sport/football/rss.xml",   # BBC Sport
    "https://www.goal.com/feeds/en/news",                 # Goal.com
    "https://www.espn.com/espn/rss/soccer/news",          # ESPN Soccer
    "https://www.skysports.com/rss/12040",                # Sky Sports Football
    "https://feeds.reuters.com/reuters/sportsNews",       # Reuters Sports
]
```

### Deduplication Logic
- Stories are combined from all sources
- Deduped by comparing first 50 characters of title (lowercased)
- Filtered by football keywords list
- Top 5 selected for script

---

## ⚠️ Known Issues & Fixes Needed

### 1. `modules/__init__.py` missing
```bash
touch modules/__init__.py
```

### 2. FFmpeg zoompan filter is slow
The `zoompan` effect in `video_assembler.py` can be slow on low-end machines.
If performance is an issue, remove this line from the FFmpeg command:
```
"zoompan=z='min(zoom+0.0008,1.05)':d=250:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)',"
```
Replace with a simpler: `"scale=1920:1080,fps=30"`

### 3. MoviePy import in video_assembler.py
Currently uses FFmpeg subprocess directly (more reliable). MoviePy import is not needed
for the current implementation but `moviepy` is in requirements.txt for future use.

### 4. Pollinations.ai can be slow (5-15s per image)
Add retry logic if needed:
```python
for attempt in range(3):
    success = self.generate_pollinations(prompt, output_path)
    if success: break
    time.sleep(2)
```

### 5. YouTube quota
10,000 units/day free. Each upload = 1,600 units.
- 2 main videos + 2 shorts = 6,400 units/day → safe
- If quota exceeded: set `AUTO_UPLOAD = False` and upload manually

---

## 🔮 Future Enhancements (Not Yet Built)

These were discussed but not implemented yet. Build these next:

### Priority 1: Multi-Platform Posting
Post the same video to:
- TikTok (use TikTok API or manual for now — API approval needed)
- Instagram Reels (Meta Graph API — requires business account)
- Twitter/X (upload via API)

### Priority 2: Better Video Quality
- Add intro/outro animation (5-second branded clip)
- Add background music (royalty-free from YouTube Audio Library)
- Add lower-third text overlays showing story titles
- Add channel watermark/logo overlay

### Priority 3: Topic Intelligence
- Track which topics get most views (YouTube Analytics API)
- Generate more content about high-performing topics
- A/B test different thumbnail styles

### Priority 4: Channel Branding
The user wants a recognizable brand (like "Happy Kids" channel):
- Consistent color scheme (suggested: dark navy + red + gold = football feel)
- Channel logo (generate with Midjourney or DALL-E)
- Intro animation (5s branded clip, create once, reuse)
- Consistent thumbnail template

### Priority 5: Content Types to Add
Beyond news, the user could add:
- **Match previews** (generated from upcoming fixtures API — football-data.org free API)
- **Player spotlights** ("Top 5 Goals by Mbappe")
- **Historical stories** ("The 1966 World Cup Story")
- These have longer shelf life than news and rank better over time

---

## 📊 Monetization Path

YouTube Partner Program requirements:
- **1,000 subscribers** + **4,000 watch hours** (long-form)
- OR **1,000 subscribers** + **10 million Shorts views**
- Realistic timeline with 2 videos/day during World Cup: 2-3 months

Once monetized:
- AdSense revenue from views
- Sponsorships (football betting apps, football gear — need channel policy review)

---

## 🗣️ Copyright Safety Summary

This project is designed to be fully copyright-safe:
- ✅ News facts are scraped but **rewritten by AI** — facts are not copyrightable
- ✅ Scripts are **AI-generated original content**
- ✅ Voiceover is **AI-generated** — no licensed audio
- ✅ Images are **AI-generated** by Pollinations.ai — not stock photos
- ✅ No FIFA footage, no broadcast clips, no YouTube rips
- ✅ No real player images (only AI-imagined football imagery)
- ⚠️ Avoid using real player names as main subjects in image prompts
  (likeness rights can be complex — keep prompts generic like "football player")

---

## 💬 Original Conversation Summary

For full context, here is what was discussed before building this:

1. User asked about EasySlice.ai for clipping FIFA videos → advised against (copyright)
2. User asked about AI-transforming FIFA footage → still risky (Content ID detects source)
3. User saw "Happy Kids" channel as inspiration → fully AI-generated, proven model
4. User proposed: RSS → summarize → script → video → upload → validated and improved
5. User asked for free tools → full free stack identified
6. User asked for Python automation → this full codebase was built
7. User asked for Groq + Gemini free APIs → both integrated with fallback logic
8. User asked to document everything for Claude Code → this file created

---

## ✅ Immediate Next Steps for Claude Code

When you (Claude Code) pick this up, do these first:

```bash
# 1. Create missing __init__.py
touch modules/__init__.py

# 2. Install all dependencies
pip install -r requirements.txt

# 3. Install FFmpeg (if not present)
ffmpeg -version || echo "FFmpeg not installed"

# 4. Test news scraper (no API keys needed for RSS)
python -c "from modules.news_scraper import FootballNewsScraper; s = FootballNewsScraper(); print(s.fetch_rss_feeds()[:2])"

# 5. Verify config has keys set
python -c "from config import GROQ_API_KEY; print('Groq key set:', GROQ_API_KEY != 'your_groq_api_key_here')"

# 6. Run dry run
python main.py --dry-run
```

Ask the user for their API keys if not yet set in config.py.
Start with `--dry-run` to verify the full pipeline works before enabling upload.

---

*Last updated: June 2026 | Built with Claude (claude.ai)*
