# ============================================================
#  FANORBIT — CONFIGURATION TEMPLATE
#  Copy this file to config.py and fill in your API keys.
#  NEVER commit config.py — it contains secrets.
# ============================================================

# ── AI SCRIPT GENERATION ────────────────────────────────────

# Groq (Free: 14,400 req/day) → https://console.groq.com
GROQ_API_KEY = "your_groq_api_key_here"

# Gemini (Free: 1,500 req/day) → https://aistudio.google.com/app/apikey
GEMINI_API_KEY = "your_gemini_api_key_here"

# ── NEWS SOURCES ─────────────────────────────────────────────

# NewsAPI (Free: 100 req/day) → https://newsapi.org/register
NEWS_API_KEY = "your_newsapi_key_here"

# The Guardian (Free, generous) → https://bonobo.capi.gutools.co.uk/register/developer
GUARDIAN_API_KEY = "your_guardian_api_key_here"

# ── MEDIA ────────────────────────────────────────────────────

# Pexels (Free: 200 req/hour) → https://www.pexels.com/api/
PEXELS_API_KEY = "your_pexels_api_key_here"

# Hugging Face (Free inference) → https://huggingface.co/settings/tokens
HUGGINGFACE_TOKEN = "your_huggingface_token_here"

# ── GOOGLE CLOUD / VEO 3 ─────────────────────────────────────
# Required for AI video generation with Veo 3.1
# Setup: https://console.cloud.google.com → Vertex AI → enable billing
# Auth: run `gcloud auth application-default login`
GOOGLE_CLOUD_PROJECT = "your-gcp-project-id"
GOOGLE_CLOUD_LOCATION = "us-central1"
VEO_MODEL = "veo-3.1-generate-001"

# ── YOUTUBE UPLOAD ───────────────────────────────────────────
# Setup: https://console.cloud.google.com → YouTube Data API v3
# Download OAuth client_secret.json → place in project root
YOUTUBE_CLIENT_SECRET_FILE = "client_secret.json"

# ── ELEVENLABS (Optional) ────────────────────────────────────
# Leave empty to use free edge-tts / gTTS instead
ELEVENLABS_API_KEY = ""
ELEVENLABS_VOICE_ID = "pNInz6obpgDQGcFmaJgB"

# ── CHANNEL SETTINGS ────────────────────────────────────────
CHANNEL_NAME = "FanOrbit"
CHANNEL_NICHE = "football"
VIDEO_LANGUAGE = "en"

# ── VIDEO SETTINGS ──────────────────────────────────────────
VIDEO_WIDTH = 1920
VIDEO_HEIGHT = 1080
VIDEO_FPS = 30
VIDEO_DURATION_TARGET = 180
SHORTS_DURATION = 55

# ── VOICE SETTINGS ──────────────────────────────────────────
# Options: en-US-ChristopherNeural, en-GB-RyanNeural, en-US-GuyNeural
TTS_VOICE = "en-US-GuyNeural"
TTS_RATE = "+20%"
TTS_VOLUME = "+10%"

# ── RSS FEEDS ────────────────────────────────────────────────
RSS_FEEDS = [
    "https://feeds.bbci.co.uk/sport/football/rss.xml",
    "https://www.goal.com/feeds/en/news",
    "https://www.espn.com/espn/rss/soccer/news",
    "https://www.skysports.com/rss/12040",
    "https://feeds.reuters.com/reuters/sportsNews",
]

# ── CONTENT SETTINGS ────────────────────────────────────────
TOP_STORIES_COUNT = 5
SCRIPT_WORD_COUNT = 350
AI_MODEL_PRIMARY = "groq"
GROQ_MODEL = "llama-3.1-8b-instant"
GEMINI_MODEL = "gemini-2.0-flash-lite"

# ── UPLOAD SETTINGS ─────────────────────────────────────────
AUTO_UPLOAD = True
VIDEO_CATEGORY = "17"          # Sports
VIDEO_TAGS = [
    "football", "soccer", "FIFA", "World Cup 2026",
    "football news", "FanOrbit"
]
VIDEO_DEFAULT_LANGUAGE = "en"
UPLOAD_PRIVACY = "private"     # public / private / unlisted

# ── SCHEDULER ───────────────────────────────────────────────
VIDEOS_PER_DAY = 2
UPLOAD_TIMES = ["09:00", "18:00"]

# ── OUTPUT PATHS ────────────────────────────────────────────
OUTPUT_DIR = "output"
LOGS_DIR = "logs"
ASSETS_DIR = "assets"
