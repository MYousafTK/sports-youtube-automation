"""
Veo 3 test — generates a single football video clip and saves to output/
Edit CREDENTIALS_PATH to point to your Google service account JSON.
"""

import os
import time
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger(__name__)

# ── EDIT THESE ────────────────────────────────────────────────────────────────
CREDENTIALS_PATH = r"C:\Users\ST\AppData\Roaming\gcloud\application_default_credentials.json"   # <-- change this
PROJECT_ID       = "erudite-realm-499409-r7"
LOCATION         = "us-central1"
MODEL            = "veo-3.1-generate-001"   # try this first; fallback below
OUTPUT_FILE      = "output/test_veo_football1.mp4"

PROMPT = (
    "A dramatic football match in a packed stadium at night. "
    "Players sprint toward goal, crowd roaring, stadium floodlights blazing. "
    "Cinematic broadcast camera angle, slow-motion goal celebration, "
    "confetti raining down. Ultra-realistic 4K sports footage."
)

DURATION_SECONDS = 8   # 5–8 recommended for test
# ─────────────────────────────────────────────────────────────────────────────


def check_credentials():
    """Point google libraries at the service account JSON."""
    if not os.path.exists(CREDENTIALS_PATH):
        raise FileNotFoundError(
            f"Credentials not found: {CREDENTIALS_PATH}\n"
            "Edit CREDENTIALS_PATH in test_veo.py to the correct path."
        )
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = CREDENTIALS_PATH
    log.info(f"Credentials: {CREDENTIALS_PATH}")


def build_client():
    from google import genai
    client = genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION)
    log.info(f"Client ready — project={PROJECT_ID}, location={LOCATION}")
    return client


def generate(client):
    from google.genai import types as gentypes

    log.info(f"Model : {MODEL}")
    log.info(f"Prompt: {PROMPT[:80]}...")
    log.info(f"Firing request (duration={DURATION_SECONDS}s)...")

    operation = client.models.generate_videos(
        model=MODEL,
        prompt=PROMPT,
        config=gentypes.GenerateVideosConfig(
            aspect_ratio="16:9",
            duration_seconds=DURATION_SECONDS,
            number_of_videos=1,
        ),
    )
    log.info("Request accepted — polling (this takes 2–5 min)...")
    return operation


def poll(client, operation, max_wait=600):
    waited = 0
    while True:
        time.sleep(15)
        waited += 15
        operation = client.operations.get(operation)
        log.info(f"  {waited}s — done={operation.done}")
        if operation.done:
            break
        if waited >= max_wait:
            raise TimeoutError(f"Veo did not complete within {max_wait}s")
    return operation


def save(operation):
    videos = getattr(operation.response, "generated_videos", None)
    if not videos:
        raise RuntimeError("No videos in response — check quota/permissions")
    video_bytes = videos[0].video.video_bytes
    if not video_bytes:
        raise RuntimeError("video_bytes is empty")
    os.makedirs("output", exist_ok=True)
    with open(OUTPUT_FILE, "wb") as f:
        f.write(video_bytes)
    size_kb = os.path.getsize(OUTPUT_FILE) / 1024
    log.info(f"Saved: {OUTPUT_FILE}  ({size_kb:.0f} KB)")


def main():
    check_credentials()
    client = build_client()
    op = generate(client)
    op = poll(client, op)
    save(op)
    log.info("Done. Open output/test_veo_football.mp4 to review.")


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as e:
        print(f"\nERROR: {e}")
    except Exception as e:
        log.exception(f"Failed: {e}")
        print(f"\nIf you got a 404/model error, try changing MODEL to:")
        print('  MODEL = "veo-3.1-generate-001"')
        print('  MODEL = "veo-2.0-generate-001"')
