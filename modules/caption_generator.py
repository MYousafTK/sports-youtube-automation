"""
MODULE: CAPTION GENERATOR (Step 5b)
Generates timed SRT subtitles from script + audio duration.
Burns styled captions into video: bold white, black outline, center-bottom.
"""

import os
import re
import subprocess
import logging
import sys

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from config import OUTPUT_DIR

logger = logging.getLogger(__name__)


def _get_ffmpeg():
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        probe = os.path.join(os.path.dirname(exe),
                             os.path.basename(exe).replace("ffmpeg", "ffprobe"))
        if not os.path.exists(probe):
            probe = exe
        return exe, probe
    except Exception:
        return "ffmpeg", "ffprobe"


class CaptionGenerator:

    def _get_audio_duration(self, audio_path):
        """Get audio duration in seconds — ffmpeg stderr parse, then pydub fallback."""
        import re
        ffmpeg, _ = _get_ffmpeg()
        try:
            r = subprocess.run([ffmpeg, "-i", audio_path],
                               capture_output=True, text=True, timeout=15)
            m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", r.stderr)
            if m:
                h, mn, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
                return h * 3600 + mn * 60 + s
        except Exception:
            pass
        # Fallback: pydub
        try:
            from pydub import AudioSegment
            return len(AudioSegment.from_file(audio_path)) / 1000.0
        except Exception:
            return None

    def _split_chunks(self, text):
        """Split script into ~8-word caption chunks."""
        # Split on sentence boundaries first
        sentences = re.split(r'(?<=[.!?])\s+', text.strip())
        chunks = []
        for sentence in sentences:
            words = sentence.split()
            for i in range(0, max(len(words), 1), 8):
                chunk = " ".join(words[i:i + 8]).strip()
                if chunk:
                    chunks.append(chunk)
        return chunks

    def _srt_ts(self, seconds):
        """Seconds → SRT timestamp HH:MM:SS,mmm"""
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        ms = int((seconds - int(seconds)) * 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    def generate_srt(self, script_text, audio_duration, video_id):
        """Generate SRT file with proportional timing based on character count."""
        srt_path = os.path.join(OUTPUT_DIR, f"{video_id}_captions.srt")
        chunks = self._split_chunks(script_text)
        if not chunks:
            return None

        total_chars = sum(len(c) for c in chunks)
        # Use 90% of audio duration, leave buffer at end
        usable = audio_duration * 0.92 if audio_duration else len(chunks) * 3.5

        lines = []
        t = 0.0
        for i, chunk in enumerate(chunks):
            ratio = len(chunk) / total_chars if total_chars else 1 / len(chunks)
            dur = max(ratio * usable, 1.5)  # min 1.5s per caption
            start, end = t, t + dur
            t = end + 0.05  # tiny gap between captions
            lines += [str(i + 1),
                      f"{self._srt_ts(start)} --> {self._srt_ts(end)}",
                      chunk, ""]

        with open(srt_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        logger.info(f"  ✅ SRT: {len(chunks)} captions → {srt_path}")
        return srt_path

    def burn_captions(self, video_path, srt_path, output_path):
        """Burn SRT into video via FFmpeg subtitles filter."""
        ffmpeg, _ = _get_ffmpeg()
        # Windows path escaping for FFmpeg subtitles filter
        srt_escaped = srt_path.replace("\\", "/").replace(":", "\\:")
        style = (
            "FontName=Arial,"
            "FontSize=16,"
            "Bold=1,"
            "PrimaryColour=&H00FFFFFF,"
            "OutlineColour=&H00000000,"
            "BackColour=&H80000000,"
            "Outline=2,"
            "Shadow=1,"
            "Alignment=2,"
            "MarginV=45"
        )
        cmd = [
            ffmpeg, "-y",
            "-i", video_path,
            "-vf", f"subtitles='{srt_escaped}':force_style='{style}'",
            "-c:v", "libx264", "-preset", "fast", "-crf", "26",
            "-c:a", "copy",
            "-movflags", "+faststart",
            output_path
        ]
        logger.info("  Burning captions into video...")
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        except subprocess.TimeoutExpired:
            logger.warning("  ⚠️ Caption burn timed out")
            return False

        if r.returncode == 0 and os.path.exists(output_path):
            mb = os.path.getsize(output_path) / (1024 * 1024)
            logger.info(f"  ✅ Captioned video: {output_path} ({mb:.1f} MB)")
            return True
        logger.warning(f"  ⚠️ Caption burn failed: {r.stderr[-300:]}")
        return False

    def generate(self, script_text, audio_path, video_path, video_id):
        """
        Full pipeline: estimate timing → write SRT → burn into video.
        Returns (captioned_video_path, srt_path).
        Falls back to original video if burning fails.
        """
        logger.info("\n📝 STEP 5b: Generating Captions...")

        audio_duration = self._get_audio_duration(audio_path)
        if not audio_duration:
            logger.warning("  ⚠️ Could not get audio duration — skipping captions")
            return video_path, None

        srt_path = self.generate_srt(script_text, audio_duration, video_id)
        if not srt_path:
            return video_path, None

        captioned_path = video_path.replace("_final.mp4", "_captioned.mp4")
        if captioned_path == video_path:
            captioned_path = video_path.rsplit(".", 1)[0] + "_captioned.mp4"

        ok = self.burn_captions(video_path, srt_path, captioned_path)
        if ok:
            return captioned_path, srt_path
        return video_path, srt_path
