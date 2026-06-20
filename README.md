# FanOrbit — AI Football YouTube Channel Pipeline

Fully automated pipeline that scrapes football news, generates an AI script, creates a voiceover, produces AI video clips with Google Veo 3, assembles a branded video, burns captions, and uploads to YouTube — twice a day, zero cost on free tiers.

**Target: World Cup 2026 — 2 videos/day, fully hands-off.**

---

## Pipeline

```
News Scraper → AI Filter → Script (Groq/Gemini) → Voice (edge-tts)
    → Veo 3 AI Clips → Video Assembly → Captions → YouTube Upload
```

| Step | Module | What it does |
|------|--------|-------------|
| 1 | `news_scraper.py` | RSS + NewsAPI + Guardian → top 5 stories |
| 2 | `news_filter.py` | AI ranks stories by relevance & virality |
| 3 | `script_generator.py` | Groq/Gemini writes script + YouTube SEO metadata |
| 4 | `voice_generator.py` | edge-tts neural voice → MP3 |
| 5 | `image_generator.py` | Veo 3.1 AI clips (8s each, parallel) → Pexels fallback |
| 6 | `video_assembler.py` | FFmpeg: title card + clips + overlays + Shorts version |
| 7 | `caption_generator.py` | SRT captions burned in sync with voice |
| 8 | `youtube_uploader.py` | Uploads main + Shorts with chapters, tags, thumbnail |

Each video folder in `output/` also gets a `_metadata.json` with ready-to-paste YouTube title, description, chapters, tags, and Shorts title.

---

## Requirements

- Python 3.9+
- FFmpeg on PATH
- Google Cloud project with Vertex AI enabled (for Veo 3)
- `gcloud auth application-default login` (one-time)

---

## Setup

### 1. Clone & install

```bash
git clone https://github.com/YOUR_USERNAME/fanorbit.git
cd fanorbit
pip install -r requirements.txt
```

### 2. Configure

```bash
cp config.example.py config.py
# Open config.py and fill in your API keys
```

### 3. Add brand assets

Place these in the `assets/` folder:
```
assets/
├── FanOrbit-logo-transparent.png   ← your channel logo (PNG with transparency)
├── FanOrbit-Intro.mp4              ← branded intro clip (optional)
└── FanOrbit-Outro.mp4              ← branded outro clip (optional)
```

### 4. Google Cloud / Veo 3

```bash
# Install gcloud CLI → https://cloud.google.com/sdk/docs/install
gcloud auth application-default login
```

Enable **Vertex AI API** in your Google Cloud project. Veo 3 requires billing enabled but the free tier covers significant usage.

### 5. YouTube OAuth (for auto-upload)

1. Google Cloud Console → APIs & Services → Enable **YouTube Data API v3**
2. Create OAuth 2.0 credentials → Desktop App → download JSON
3. Rename to `client_secret.json` → place in project root
4. First upload run opens browser for authorization → token saved automatically

---

## Usage

```bash
# Test run — no upload, output saved to output/
python main.py --dry-run

# Full run — generates video and uploads to YouTube
python main.py

# Scheduled — runs automatically at 09:00 and 18:00 daily
python main.py --schedule
```

---

## Free API Limits

| Service | Free Limit | Used For |
|---------|-----------|----------|
| Groq | 14,400 req/day | Script generation (primary) |
| Gemini | 1,500 req/day | Script generation (fallback) |
| RSS Feeds | Unlimited | News scraping |
| Guardian API | Unlimited | News scraping |
| NewsAPI | 100 req/day | News scraping (optional) |
| edge-tts | Unlimited | Neural voiceover |
| gTTS | Unlimited | Voiceover fallback |
| Pexels | 200 req/hour | Video clips fallback |
| YouTube Data API | 10,000 units/day (~6 uploads) | Upload |

Veo 3 (Google Cloud) is paid but has a generous free tier. All other tools are 100% free.

---

## Output Structure

Each run creates a timestamped subfolder:

```
output/
└── football_20260620_013235/
    ├── football_20260620_013235_branded.mp4    ← main video (upload this)
    ├── football_20260620_013235_shorts.mp4     ← Shorts version
    ├── football_20260620_013235_thumbnail.jpg  ← custom thumbnail
    ├── football_20260620_013235_captions.srt   ← subtitle file
    ├── football_20260620_013235_metadata.json  ← YouTube title/desc/tags/chapters
    └── football_20260620_013235_voice.mp3      ← voiceover audio
```

---

## Configuration

Key settings in `config.py`:

```python
CHANNEL_NAME    = "FanOrbit"
TTS_VOICE       = "en-US-GuyNeural"   # neural voice
UPLOAD_PRIVACY  = "private"           # review before going public
VIDEOS_PER_DAY  = 2
UPLOAD_TIMES    = ["09:00", "18:00"]
SCRIPT_WORD_COUNT = 350               # ~90-120s spoken
```

---

## Troubleshooting

| Error | Fix |
|-------|-----|
| `FFmpeg not found` | Install FFmpeg, add to PATH |
| `edge-tts 403` | Microsoft endpoint flaky — gTTS fallback handles it automatically |
| `Veo timeout` | Increase `max_wait` in `image_generator.py`; Pexels fallback handles it |
| `YouTube auth failed` | Delete `youtube_token.pickle`, re-run to re-authorize |
| `No stories found` | Check internet connection; RSS feeds may be temporarily down |
| `Script generation failed` | Check `GROQ_API_KEY` and `GEMINI_API_KEY` in `config.py` |

---

## Project Structure

```
fanorbit/
├── main.py                  ← pipeline orchestrator
├── config.py                ← your keys & settings (gitignored)
├── config.example.py        ← template — copy to config.py
├── requirements.txt
├── modules/
│   ├── news_scraper.py      ← Step 1: RSS + API news fetch
│   ├── news_filter.py       ← Step 2: AI relevance ranking
│   ├── script_generator.py  ← Step 3: Groq/Gemini script + SEO metadata
│   ├── voice_generator.py   ← Step 4: edge-tts / gTTS voiceover
│   ├── image_generator.py   ← Step 5: Veo 3 AI clips + Pexels fallback
│   ├── video_assembler.py   ← Step 6: FFmpeg assembly + Shorts
│   ├── caption_generator.py ← Step 7: SRT captions burned to video
│   └── youtube_uploader.py  ← Step 8: YouTube Data API upload
├── assets/                  ← brand assets (logo, intro, fonts)
├── output/                  ← generated videos (gitignored)
└── logs/                    ← daily pipeline logs (gitignored)
```
