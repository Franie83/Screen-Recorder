"""Audio extraction module for ScreenClean Pro.

Extracts audio from video files using FFmpeg directly for better compatibility
with WebM/VP9/Opus formats from Chrome screen recordings.
"""
import logging
import os
import subprocess
from pathlib import Path
from typing import Union

logger = logging.getLogger(__name__)


def extract_audio(
    video_path: Union[str, Path],
    output_wav: Union[str, Path],
    sample_rate: int = 16000,
    channels: int = 1
) -> str:
    """Extract audio from a video file and save as WAV.

    Args:
        video_path: Path to the input video file.
        output_wav: Path where the output WAV file will be saved.
        sample_rate: Target sample rate in Hz (default: 16000).
        channels: Number of audio channels (default: 1 for mono).

    Returns:
        str: Path to the extracted WAV file.

    Raises:
        FileNotFoundError: If the input video file does not exist.
        RuntimeError: If audio extraction fails.
    """
    video_path = Path(video_path)
    output_wav = Path(output_wav)

    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    # Ensure output directory exists
    output_wav.parent.mkdir(parents=True, exist_ok=True)

    logger.info(f"Extracting audio from {video_path} to {output_wav}")

    # Try FFmpeg direct extraction first (more reliable)
    try:
        # Build FFmpeg command
        cmd = [
            'ffmpeg',
            '-i', str(video_path),
            '-vn',  # No video
            '-acodec', 'pcm_s16le',  # WAV format
            '-ar', str(sample_rate),  # Sample rate
            '-ac', str(channels),  # Channels
            '-y',  # Overwrite
            str(output_wav)
        ]

        logger.info(f"Running FFmpeg: {' '.join(cmd)}")

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )

        # Check if output file was created
        if not output_wav.exists() or output_wav.stat().st_size == 0:
            error_msg = result.stderr if result.stderr else "No audio track or empty output"
            raise RuntimeError(f"FFmpeg extraction failed: {error_msg}")

        logger.info(f"Audio extracted successfully: {output_wav}")
        return str(output_wav)

    except subprocess.TimeoutExpired:
        raise RuntimeError("Audio extraction timed out (60 seconds)")
    except FileNotFoundError:
        # Fallback: try MoviePy if FFmpeg is not in PATH
        logger.warning("FFmpeg not found in PATH, falling back to MoviePy")
        return _extract_with_moviepy(video_path, output_wav, sample_rate, channels)
    except Exception as e:
        # Try fallback to MoviePy
        logger.warning(f"FFmpeg extraction failed ({e}), falling back to MoviePy")
        try:
            return _extract_with_moviepy(video_path, output_wav, sample_rate, channels)
        except Exception as fallback_error:
            raise RuntimeError(f"Failed to extract audio: {fallback_error}")


def _extract_with_moviepy(
    video_path: Path,
    output_wav: Path,
    sample_rate: int = 16000,
    channels: int = 1
) -> str:
    """Fallback method using MoviePy for audio extraction."""
    try:
        from moviepy import VideoFileClip

        logger.info(f"Using MoviePy fallback to extract audio from {video_path}")

        video = VideoFileClip(str(video_path))

        if video.audio is None:
            video.close()
            raise RuntimeError("The video file has no audio track.")

        # Write audio file with specified parameters
        video.audio.write_audiofile(
            str(output_wav),
            fps=sample_rate,
            nbytes=2,
            codec='pcm_s16le',
            ffmpeg_params=['-ac', str(channels)]
        )

        video.close()

        if not output_wav.exists() or output_wav.stat().st_size == 0:
            raise RuntimeError("MoviePy created empty or missing audio file")

        logger.info(f"Audio extracted successfully with MoviePy: {output_wav}")
        return str(output_wav)

    except ImportError:
        raise RuntimeError("MoviePy is not installed. Please install it with: pip install moviepy")
    except Exception as e:
        raise RuntimeError(f"MoviePy extraction failed: {e}")