"""
MODULE 6: YOUTUBE UPLOADER
━━━━━━━━━━━━━━━━━━━━━━━━━━
Uploads videos using FREE YouTube Data API v3
- 10,000 quota units/day (free)
- Each upload costs ~1600 units = ~6 uploads/day free

SETUP (one-time):
1. Go to: https://console.cloud.google.com
2. Create project → Enable YouTube Data API v3
3. Create OAuth 2.0 credentials (Desktop app)
4. Download client_secret.json → place in project root
5. Run this script once to authenticate → token saved automatically

Install: pip install google-api-python-client google-auth-oauthlib
"""

import os
import sys
import logging
import json
import pickle
from datetime import datetime
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from config import (
    YOUTUBE_CLIENT_SECRET_FILE, VIDEO_CATEGORY,
    VIDEO_TAGS, UPLOAD_PRIVACY, CHANNEL_NAME
)

logger = logging.getLogger(__name__)


class YouTubeUploader:

    TOKEN_FILE = "youtube_token.pickle"
    SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
              "https://www.googleapis.com/auth/youtube"]

    def __init__(self):
        self.youtube = None

    # ─────────────────────────────────────────
    # Authenticate with YouTube
    # ─────────────────────────────────────────
    def authenticate(self):
        """Authenticate with YouTube Data API - stores token for reuse"""
        try:
            from google_auth_oauthlib.flow import InstalledAppFlow
            from google.auth.transport.requests import Request
            import googleapiclient.discovery

            credentials = None

            # Load saved token if exists
            if os.path.exists(self.TOKEN_FILE):
                with open(self.TOKEN_FILE, "rb") as f:
                    credentials = pickle.load(f)

            # Refresh or get new credentials
            if not credentials or not credentials.valid:
                if credentials and credentials.expired and credentials.refresh_token:
                    credentials.refresh(Request())
                else:
                    if not os.path.exists(YOUTUBE_CLIENT_SECRET_FILE):
                        logger.error(f"  ❌ {YOUTUBE_CLIENT_SECRET_FILE} not found!")
                        logger.error("  → Download from Google Cloud Console")
                        return False

                    flow = InstalledAppFlow.from_client_secrets_file(
                        YOUTUBE_CLIENT_SECRET_FILE, self.SCOPES
                    )
                    credentials = flow.run_local_server(port=0)

                # Save token for next time
                with open(self.TOKEN_FILE, "wb") as f:
                    pickle.dump(credentials, f)

            self.youtube = googleapiclient.discovery.build(
                "youtube", "v3", credentials=credentials
            )
            logger.info("  ✅ YouTube authenticated!")
            return True

        except ImportError:
            logger.error("  ❌ Install: pip install google-api-python-client google-auth-oauthlib")
            return False
        except Exception as e:
            logger.error(f"  ❌ YouTube auth failed: {e}")
            return False

    # ─────────────────────────────────────────
    # Upload video
    # ─────────────────────────────────────────
    def upload_video(self, video_path, title, description, tags=None, thumbnail_path=None):
        """Upload a video to YouTube"""
        if not self.youtube:
            if not self.authenticate():
                return None

        try:
            from googleapiclient.http import MediaFileUpload

            all_tags = (tags or []) + VIDEO_TAGS
            all_tags = list(set(all_tags))[:15]  # YouTube limit: 15 tags

            body = {
                "snippet": {
                    "title": title[:100],  # YouTube title limit
                    "description": description,
                    "tags": all_tags,
                    "categoryId": VIDEO_CATEGORY,
                    "defaultLanguage": "en",
                },
                "status": {
                    "privacyStatus": UPLOAD_PRIVACY,
                    "selfDeclaredMadeForKids": False,
                }
            }

            media = MediaFileUpload(
                video_path,
                mimetype="video/mp4",
                resumable=True,
                chunksize=1024 * 1024 * 5  # 5MB chunks
            )

            logger.info(f"  📤 Uploading: {title[:50]}...")
            request = self.youtube.videos().insert(
                part="snippet,status",
                body=body,
                media_body=media
            )

            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    progress = int(status.progress() * 100)
                    logger.info(f"  📊 Upload progress: {progress}%")

            video_id = response.get("id")
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            logger.info(f"  ✅ Uploaded! {video_url}")

            # Upload custom thumbnail if provided
            if thumbnail_path and os.path.exists(thumbnail_path):
                self.upload_thumbnail(video_id, thumbnail_path)

            return video_id

        except Exception as e:
            logger.error(f"  ❌ Upload failed: {e}")
            return None

    # ─────────────────────────────────────────
    # Upload thumbnail
    # ─────────────────────────────────────────
    def upload_thumbnail(self, video_id, thumbnail_path):
        """Upload custom thumbnail for a video"""
        try:
            from googleapiclient.http import MediaFileUpload
            media = MediaFileUpload(thumbnail_path, mimetype="image/jpeg")
            self.youtube.thumbnails().set(
                videoId=video_id,
                media_body=media
            ).execute()
            logger.info("  ✅ Thumbnail uploaded!")
        except Exception as e:
            logger.warning(f"  ⚠️  Thumbnail upload failed: {e}")

    # ─────────────────────────────────────────
    # MAIN: Upload all versions
    # ─────────────────────────────────────────
    def upload(self, video_paths, script_data):
        """Upload main video and Shorts version"""
        logger.info("\n📤 STEP 6: Uploading to YouTube...")

        results = {}
        title = script_data.get("title", "Football News Today | FanOrbit")
        tags  = script_data.get("tags", [])

        # Main video
        if video_paths.get("main") and os.path.exists(video_paths["main"]):
            description = self._build_description(script_data, video_paths.get("audio_duration"))
            video_id = self.upload_video(
                video_paths["main"], title, description, tags,
                video_paths.get("thumbnail")
            )
            results["main"] = video_id
            if video_id:
                logger.info(f"  🎬 Main: https://youtube.com/watch?v={video_id}")

        # Shorts
        if video_paths.get("shorts") and os.path.exists(video_paths["shorts"]):
            shorts_title = script_data.get("shorts_title", f"⚽ {title[:45]} #Shorts")
            shorts_desc  = self._build_shorts_description(script_data)
            shorts_tags  = tags + ["Shorts", "YouTubeShorts"]
            shorts_id = self.upload_video(
                video_paths["shorts"], shorts_title, shorts_desc, shorts_tags
            )
            results["shorts"] = shorts_id
            if shorts_id:
                logger.info(f"  📱 Shorts: https://youtube.com/shorts/{shorts_id}")

        return results

    def _build_description(self, script_data, audio_duration=None):
        """Build SEO description with auto chapter timestamps."""
        desc     = script_data.get("description", "")
        chapters = script_data.get("chapters", [])
        tags     = script_data.get("tags", [])

        # Build chapter block with evenly spaced timestamps
        chapter_block = ""
        if chapters:
            # Intro always at 0:00, then distribute across audio duration
            total = max(audio_duration or 150, 60)
            intro_dur = 8   # ~8s FanOrbit intro
            body_dur  = total - intro_dur
            per_story = body_dur / max(len(chapters), 1)

            lines = ["⚽ In This Video:"]
            lines.append(f"0:00 Intro")
            for i, ch in enumerate(chapters):
                secs = int(intro_dur + i * per_story)
                m, s = divmod(secs, 60)
                lines.append(f"{m}:{s:02d} {ch}")
            chapter_block = "\n".join(lines)

        # Top hashtags from tags
        hashtags = " ".join(f"#{t.replace(' ','')}" for t in tags[:5]) if tags else "#Football #WorldCup2026 #FanOrbit"

        return f"""{desc}

{chapter_block}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚽ FanOrbit — Daily Football News
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔔 Subscribe for daily World Cup 2026 coverage!
👍 Like if you enjoyed this!
💬 Drop your prediction in the comments!

📅 {datetime.now().strftime('%B %d, %Y')}

{hashtags}
#Football #Soccer #FIFA #WorldCup2026 #FootballNews #FanOrbit
"""

    def _build_shorts_description(self, script_data):
        shorts_desc = script_data.get("shorts_description", "")
        if shorts_desc:
            return shorts_desc
        title = script_data.get("title", "Football News")
        return (
            f"{title} 🔥 Follow FanOrbit for daily football news!\n"
            f"#Shorts #Football #WorldCup2026 #FanOrbit #FootballNews"
        )


if __name__ == "__main__":
    uploader = YouTubeUploader()
    print("YouTube Uploader ready.")
    print("Authenticate by running: uploader.authenticate()")
