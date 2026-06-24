"""
MODULE 3: VOICE GENERATOR
━━━━━━━━━━━━━━━━━━━━━━━━━
Uses 100% FREE text-to-speech:

PRIMARY:  edge-tts (Microsoft) - FREE, no API key, very natural voices
FALLBACK: gTTS (Google)        - FREE, no API key, basic quality

Install: pip install edge-tts gtts
"""

import asyncio
import os
import re
import logging
import sys
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from config import TTS_VOICE, TTS_RATE, TTS_VOLUME, OUTPUT_DIR

logger = logging.getLogger(__name__)


def _clean_script_for_tts(text):
    """Fix common TTS pronunciation problems before synthesis."""
    # "B R E A K I N G" → "Breaking" — spaced-out letters read as individual letters
    text = re.sub(r'\b([A-Z])( [A-Z]){2,}\b',
                  lambda m: m.group(0).replace(' ', '').capitalize(), text)
    # ALL-CAPS words that TTS reads letter-by-letter → Title Case
    # Keep short caps like "FC", "AC", "UK", "US" etc. as-is
    def fix_caps(m):
        w = m.group(0)
        if len(w) <= 3:
            return w  # acronym, leave it
        return w.capitalize()
    text = re.sub(r'\b[A-Z]{5,}\b', fix_caps, text)
    # Remove any asterisks, markdown bold
    text = re.sub(r'\*+', '', text)
    # Remove hashtags
    text = re.sub(r'#\w+', '', text)
    return text.strip()


class VoiceGenerator:

    # ─────────────────────────────────────────
    # PRIMARY: edge-tts (Microsoft - 100% Free)
    # Very natural voices, no API key needed
    # Voices: en-US-AndrewNeural (warm sports anchor) ← current
    #         en-GB-RyanNeural (British authoritative)
    #         en-US-ChristopherNeural (deep news reader)
    #         en-US-EricNeural (energetic sports)
    #         en-US-GuyNeural (punchy highlights)
    # ─────────────────────────────────────────
    async def generate_edge_tts(self, text, output_path):
        """Generate voice using Microsoft edge-tts - completely free"""
        try:
            import edge_tts
            communicate = edge_tts.Communicate(
                text,
                voice=TTS_VOICE,
                rate=TTS_RATE,
                volume=TTS_VOLUME
            )
            await communicate.save(output_path)
            return True
        except ImportError:
            logger.warning("  ⚠️  edge-tts not installed. Run: pip install edge-tts")
            return False
        except Exception as e:
            logger.warning(f"  ⚠️  edge-tts failed: {e}")
            return False

    # ─────────────────────────────────────────
    # FALLBACK: gTTS (Google - 100% Free)
    # Basic quality but always works
    # ─────────────────────────────────────────
    def generate_gtts(self, text, output_path):
        """Generate voice using gTTS - completely free fallback"""
        try:
            from gtts import gTTS
            tts = gTTS(text=text, lang="en", slow=False)
            tts.save(output_path)
            return True
        except ImportError:
            logger.warning("  ⚠️  gTTS not installed. Run: pip install gtts")
            return False
        except Exception as e:
            logger.warning(f"  ⚠️  gTTS failed: {e}")
            return False

    # ─────────────────────────────────────────
    # OPTIONAL: ElevenLabs (Free: 10K chars/mo)
    # Set ELEVENLABS_API_KEY in config.py
    # Much better quality but has monthly limit
    # ─────────────────────────────────────────
    def generate_elevenlabs(self, text, output_path, api_key):
        """Generate voice using ElevenLabs - 10K chars/month free"""
        try:
            import requests
            from config import ELEVENLABS_VOICE_ID
            voice_id = ELEVENLABS_VOICE_ID or "pNInz6obpgDQGcFmaJgB"
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
            headers = {
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
                "xi-api-key": api_key,
            }
            payload = {
                "text": text,
                "model_id": "eleven_turbo_v2",
                "voice_settings": {
                    "stability": 0.4,
                    "similarity_boost": 0.75,
                    "style": 0.3,
                    "use_speaker_boost": True,
                }
            }
            response = requests.post(url, json=payload, headers=headers, timeout=60)
            if response.status_code == 200:
                with open(output_path, "wb") as f:
                    f.write(response.content)
                return True
            logger.warning(f"  ⚠️  ElevenLabs {response.status_code}: {response.text[:120]}")
            return False
        except Exception as e:
            logger.warning(f"  ⚠️  ElevenLabs failed: {e}")
            return False

    # ─────────────────────────────────────────
    # Get audio duration helper
    # ─────────────────────────────────────────
    def get_audio_duration(self, audio_path):
        """Get duration of generated audio in seconds"""
        try:
            from pydub import AudioSegment
            audio = AudioSegment.from_file(audio_path)
            return len(audio) / 1000.0
        except:
            # Estimate: average 150 words per minute
            return None

    # ─────────────────────────────────────────
    # MAIN: Generate Voice
    # ─────────────────────────────────────────
    def generate(self, script_text, filename="voiceover"):
        """Generate voiceover — ElevenLabs (if key set) → edge-tts → gTTS"""
        logger.info("\n🎙️  STEP 3: Generating Voiceover...")
        logger.info(f"  📝 Script length: {len(script_text)} characters")

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        output_path = os.path.join(OUTPUT_DIR, f"{filename}_voice.mp3")

        # Clean script before synthesis
        script_text = _clean_script_for_tts(script_text)

        # ElevenLabs first if key configured (premium sports commentator quality)
        from config import ELEVENLABS_API_KEY as _ELABS_KEY
        if _ELABS_KEY:
            logger.info("  🎤 Using ElevenLabs (premium voice)...")
            success = self.generate_elevenlabs(script_text, output_path, _ELABS_KEY)
            if success and os.path.exists(output_path):
                size_kb = os.path.getsize(output_path) / 1024
                logger.info(f"  ✅ Voiceover saved: {output_path} ({size_kb:.0f} KB)")
                return output_path
            logger.info("  🔄 ElevenLabs failed — falling back to edge-tts...")

        # edge-tts (free, high quality) — retry up to 3 times, 10s apart
        import time as _time
        logger.info(f"  🎤 Using edge-tts voice: {TTS_VOICE}")
        success = False
        for attempt in range(1, 4):
            success = asyncio.run(self.generate_edge_tts(script_text, output_path))
            if success:
                break
            if attempt < 3:
                logger.info(f"  ↩️  edge-tts attempt {attempt} failed — retrying in 10s...")
                _time.sleep(10)

        if not success:
            logger.info("  🔄 Falling back to gTTS...")
            success = self.generate_gtts(script_text, output_path)

        if success and os.path.exists(output_path):
            size_kb = os.path.getsize(output_path) / 1024
            logger.info(f"  ✅ Voiceover saved: {output_path} ({size_kb:.0f} KB)")
            return output_path
        logger.error("  ❌ Voice generation failed!")
        return None


# Available free voices reference:
AVAILABLE_VOICES = {
    "en-US-ChristopherNeural": "American male - professional news anchor style",
    "en-US-GuyNeural":         "American male - energetic, great for sports",
    "en-US-JennyNeural":       "American female - friendly, clear",
    "en-GB-RyanNeural":        "British male - authoritative, BBC-style",
    "en-GB-SoniaNeural":       "British female - clear and professional",
    "en-AU-NatashaNeural":     "Australian female - upbeat",
    "en-AU-WilliamNeural":     "Australian male - casual sports style",
}


if __name__ == "__main__":
    gen = VoiceGenerator()
    test_script = """
    Welcome to Football Daily News! Today we have some incredible stories from 
    around the world of football. France are looking unstoppable at the World Cup 
    after Mbappe scored another hat-trick last night. Stay tuned for all the details!
    """
    result = gen.generate(test_script, "test")
    print(f"Generated: {result}")
