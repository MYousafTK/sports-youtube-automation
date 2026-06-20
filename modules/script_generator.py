"""
MODULE 2: SCRIPT GENERATOR
━━━━━━━━━━━━━━━━━━━━━━━━━━
Uses FREE AI APIs to generate video scripts:
- Groq API  (FREE: 14,400 req/day) → https://console.groq.com
- Gemini API (FREE: 1500 req/day)  → https://aistudio.google.com/app/apikey

Groq is used first (faster), Gemini as fallback.
"""

import requests
import json
import logging
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from config import (
    GROQ_API_KEY, GEMINI_API_KEY,
    GROQ_MODEL, GEMINI_MODEL,
    SCRIPT_WORD_COUNT, AI_MODEL_PRIMARY, CHANNEL_NAME
)

logger = logging.getLogger(__name__)


class ScriptGenerator:

    # ─────────────────────────────────────────
    # GROQ API (Free - 14,400 req/day)
    # Fastest free AI API available
    # ─────────────────────────────────────────
    def generate_with_groq(self, prompt):
        """Call Groq API - completely free, very fast"""
        if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_api_key_here":
            logger.warning("  ⚠️  Groq key not set")
            return None

        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": GROQ_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 1500,
            "temperature": 0.7,
        }

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            data = response.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            logger.warning(f"  ⚠️  Groq failed: {e}")
            return None

    # ─────────────────────────────────────────
    # GEMINI API (Free - 1500 req/day)
    # Google's free AI model
    # ─────────────────────────────────────────
    def generate_with_gemini(self, prompt):
        """Call Gemini API - free tier, good quality"""
        if not GEMINI_API_KEY or GEMINI_API_KEY == "your_gemini_api_key_here":
            logger.warning("  ⚠️  Gemini key not set")
            return None

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
        headers = {"Content-Type": "application/json"}
        params = {"key": GEMINI_API_KEY}
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 1500,
            }
        }

        try:
            response = requests.post(url, headers=headers, params=params, json=payload, timeout=30)
            data = response.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as e:
            logger.warning(f"  ⚠️  Gemini failed: {e}")
            return None

    # ─────────────────────────────────────────
    # BUILD PROMPT
    # ─────────────────────────────────────────
    def build_prompt(self, stories):
        """Create the AI prompt from news stories"""

        stories_text = ""
        for i, story in enumerate(stories, 1):
            stories_text += f"""
Story {i}: {story['title']}
Source: {story['source']}
Details: {story['summary']}
---"""

        prompt = f"""You are the voice of FanOrbit — a bold, energetic football news channel. Write a tight YouTube video script for today's football news.

TODAY'S FOOTBALL NEWS:
{stories_text}

SCRIPT STRUCTURE (follow this sequence exactly):

HOOK (first 2-3 sentences): Start with the most explosive story. Open mid-action — no "Welcome" or "Hello". Grab the viewer instantly. Example: "Mbappe just did the unthinkable..." or "Everything just changed in world football..."

NEWS SUMMARY (main body): Cover all {len(stories)} stories. For each story use:
  - What happened (1-2 sentences, clear facts)
  - Why it matters to football fans (1 sentence — impact, stakes, drama)
  - FanOrbit take: a sharp, opinionated one-liner that sounds like a passionate fan

Use punchy transitions: "Meanwhile...", "But it gets better...", "In other news...", "Here's where it gets wild...", "And speaking of drama..."

CALL TO ACTION (final 2-3 sentences): End strong. Ask viewers to smash like, subscribe to FanOrbit, and drop their opinion in the comments. Make it feel urgent — "If you're not subscribed yet, you're missing out..."

SCRIPT REQUIREMENTS:
- Exactly {SCRIPT_WORD_COUNT} words (spoken aloud this should fill 90-120 seconds)
- No bullet points — flowing spoken paragraphs only
- No stage directions, [MUSIC], [CUT TO], or production notes
- Tone: passionate sports commentator, opinionated, fast-paced, like you're talking to mates
- Write ONLY the spoken words
- CRITICAL: Never spell out words as individual letters (e.g. never write "B R E A K I N G" — always write "Breaking")
- CRITICAL: Never use ALL CAPS for full words — title case only for emphasis
- No hashtags, no asterisks, no markdown formatting

Provide metadata at the end (separated by ===VIDEO_METADATA===):

TITLE: SEO-optimized YouTube title under 65 chars. Front-load hottest keyword. Include one hook word (BREAKING/OFFICIAL/REVEALED/CONFIRMED). No clickbait caps on every word.
DESCRIPTION: 3-sentence YouTube description. First sentence = hook with main story + player names. Second = other stories listed. Third = subscribe CTA. No timestamps (added automatically). No hashtags here.
TAGS: 18 comma-separated YouTube tags. Mix: player names, team names, "World Cup 2026", "football news today", "FanOrbit", specific story keywords.
CHAPTERS: One chapter label per story, in order. Format: "Story title (short)" — max 40 chars each, one per line.
SHORTS_TITLE: Punchy Shorts title under 60 chars. End with relevant emoji. Include #Shorts.
SHORTS_DESCRIPTION: 2 sentences max. Hook + subscribe line. End with 5 hashtags including #Shorts and #FanOrbit.

Format exactly:
[SCRIPT]
...script here...

===VIDEO_METADATA===
TITLE: ...
DESCRIPTION: ...
TAGS: ...
CHAPTERS:
- ...
- ...
SHORTS_TITLE: ...
SHORTS_DESCRIPTION: ...
"""
        return prompt

    # ─────────────────────────────────────────
    # PARSE OUTPUT
    # ─────────────────────────────────────────
    def parse_output(self, raw_text):
        """Split AI output into script and metadata"""
        if "===VIDEO_METADATA===" in raw_text:
            parts = raw_text.split("===VIDEO_METADATA===")
            script = parts[0].replace("[SCRIPT]", "").strip()
            meta_text = parts[1].strip()

            title = description = tags = shorts_title = shorts_description = ""
            chapters = []
            in_chapters = False

            for line in meta_text.split("\n"):
                stripped = line.strip()
                if stripped.startswith("TITLE:") and not in_chapters:
                    title = stripped.replace("TITLE:", "").strip()
                    in_chapters = False
                elif stripped.startswith("DESCRIPTION:"):
                    description = stripped.replace("DESCRIPTION:", "").strip()
                    in_chapters = False
                elif stripped.startswith("TAGS:"):
                    tags = stripped.replace("TAGS:", "").strip()
                    in_chapters = False
                elif stripped.startswith("CHAPTERS:"):
                    in_chapters = True
                elif stripped.startswith("SHORTS_TITLE:"):
                    shorts_title = stripped.replace("SHORTS_TITLE:", "").strip()
                    in_chapters = False
                elif stripped.startswith("SHORTS_DESCRIPTION:"):
                    shorts_description = stripped.replace("SHORTS_DESCRIPTION:", "").strip()
                    in_chapters = False
                elif in_chapters and stripped.startswith("-"):
                    chapters.append(stripped.lstrip("- ").strip())

            return {
                "script": script,
                "title": title or "Football News Today | FanOrbit",
                "description": description,
                "tags": [t.strip() for t in tags.split(",") if t.strip()],
                "chapters": chapters,
                "shorts_title": shorts_title or f"⚽ {title[:45]} #Shorts",
                "shorts_description": shorts_description,
            }
        else:
            return {
                "script": raw_text.strip(),
                "title": "Football News Today | FanOrbit",
                "description": "Today's top football news and updates.",
                "tags": ["football", "soccer", "news", "FIFA", "World Cup 2026"],
                "chapters": [],
                "shorts_title": "Football News Today ⚽ #Shorts",
                "shorts_description": "Daily football news from FanOrbit! #Shorts #Football #FanOrbit",
            }

    # ─────────────────────────────────────────
    # MAIN: Generate Script
    # ─────────────────────────────────────────
    def generate(self, stories):
        """Generate script using Groq first, Gemini as fallback"""
        logger.info("\n✍️  STEP 2: Generating Script...")

        prompt = self.build_prompt(stories)
        raw_text = None

        # Try primary model first
        if AI_MODEL_PRIMARY == "groq":
            logger.info("  🤖 Using Groq (llama3) - free & fast...")
            raw_text = self.generate_with_groq(prompt)
            if not raw_text:
                logger.info("  🔄 Falling back to Gemini...")
                raw_text = self.generate_with_gemini(prompt)
        else:
            logger.info("  🤖 Using Gemini - free tier...")
            raw_text = self.generate_with_gemini(prompt)
            if not raw_text:
                logger.info("  🔄 Falling back to Groq...")
                raw_text = self.generate_with_groq(prompt)

        if not raw_text:
            logger.error("  ❌ All AI APIs failed!")
            return None

        result = self.parse_output(raw_text)
        word_count = len(result["script"].split())
        logger.info(f"  ✅ Script generated: {word_count} words")
        logger.info(f"  📌 Title: {result['title']}")

        return result


if __name__ == "__main__":
    # Test with dummy stories
    test_stories = [
        {
            "title": "Mbappe scores hat-trick in World Cup opener",
            "summary": "Kylian Mbappe scored three goals as France defeated Uruguay 3-0...",
            "source": "BBC Sport"
        },
        {
            "title": "Argentina vs England preview: Rematch of the century",
            "summary": "The two nations meet again in what promises to be an epic encounter...",
            "source": "Sky Sports"
        }
    ]
    gen = ScriptGenerator()
    result = gen.generate(test_stories)
    if result:
        print("\n--- SCRIPT ---")
        print(result["script"][:500], "...")
        print("\n--- TITLE ---")
        print(result["title"])
