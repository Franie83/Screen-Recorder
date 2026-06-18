"""Configuration module for ScreenClean Pro."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# Folder paths
UPLOAD_FOLDER = BASE_DIR / "uploads"
PROCESSED_FOLDER = BASE_DIR / "processed"
TEMP_FOLDER = BASE_DIR / "temp"
RECORDINGS_FOLDER = BASE_DIR / "static" / "recordings"
INSTANCE_FOLDER = BASE_DIR / "instance"

# File size limits (500 MB)
MAX_CONTENT_LENGTH = 500 * 1024 * 1024

# Allowed file extensions
ALLOWED_EXTENSIONS = {"mp4", "webm", "mov", "wav", "mp3", "avi", "mkv"}

# Video extensions (for processing)
VIDEO_EXTENSIONS = {"mp4", "webm", "mov", "avi", "mkv"}

# Audio extensions
AUDIO_EXTENSIONS = {"wav", "mp3", "aac", "flac", "ogg"}

# Security
SECRET_KEY = os.environ.get("SECRET_KEY", "screenclean-pro-dev-secret-key-2024")

# Debug mode - set to False to prevent auto-reloader crashes with numba/moviepy
# Set to True only for development with: set DEBUG=True
DEBUG = os.environ.get("DEBUG", "False").lower() == "true"

# Additional settings for better performance
FFMPEG_TIMEOUT = 120  # seconds
NOISE_REDUCTION_TIMEOUT = 300  # seconds