"""Auto-download and configure FFmpeg for ScreenClean Pro.

This script automatically downloads and configures FFmpeg for Windows,
macOS, and Linux without requiring manual installation or PATH changes.
"""
import logging
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path
from urllib.request import urlopen

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

# FFmpeg download URLs by platform
FFMPEG_URLS = {
    "Windows": {
        "url": "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip",
        "archive": "ffmpeg.zip",
        "bin_dir": "ffmpeg-master-latest-win64-gpl/bin",
        "exe": "ffmpeg.exe"
    },
    "Linux": {
        "url": "https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz",
        "archive": "ffmpeg.tar.xz",
        "bin_dir": "ffmpeg-7.1-amd64-static",
        "exe": "ffmpeg"
    },
    "Darwin": {  # macOS
        "url": "https://evermeet.cx/ffmpeg/getrelease/zip",
        "archive": "ffmpeg.zip",
        "bin_dir": ".",
        "exe": "ffmpeg"
    }
}


def get_project_root() -> Path:
    """Get the project root directory."""
    return Path(__file__).resolve().parent


def get_ffmpeg_dir() -> Path:
    """Get the FFmpeg installation directory."""
    return get_project_root() / "ffmpeg"


def get_ffmpeg_path() -> Path:
    """Get the path to the FFmpeg executable."""
    ffmpeg_dir = get_ffmpeg_dir()
    system = platform.system()

    if system == "Windows":
        return ffmpeg_dir / "bin" / "ffmpeg.exe"
    else:
        return ffmpeg_dir / "bin" / "ffmpeg"


def check_ffmpeg_installed() -> bool:
    """Check if FFmpeg is already available in the system PATH."""
    return shutil.which("ffmpeg") is not None


def check_local_ffmpeg() -> bool:
    """Check if FFmpeg is installed in the project directory."""
    ffmpeg_path = get_ffmpeg_path()
    return ffmpeg_path.exists()


def download_file(url: str, dest: Path, chunk_size: int = 8192) -> None:
    """Download a file with progress reporting."""
    logger.info(f"Downloading FFmpeg from {url}...")
    logger.info("This may take a few minutes depending on your connection.")

    response = urlopen(url)
    total_size = int(response.headers.get("Content-Length", 0))
    downloaded = 0

    with open(dest, "wb") as f:
        while True:
            chunk = response.read(chunk_size)
            if not chunk:
                break
            f.write(chunk)
            downloaded += len(chunk)
            if total_size > 0:
                percent = (downloaded / total_size) * 100
                sys.stdout.write(f"\rProgress: {percent:.1f}% ({downloaded // 1024 // 1024} MB / {total_size // 1024 // 1024} MB)")
                sys.stdout.flush()

    print()  # New line after progress
    logger.info(f"Download complete: {dest}")


def extract_archive(archive_path: Path, extract_to: Path) -> None:
    """Extract zip or tar archive."""
    logger.info(f"Extracting {archive_path.name}...")

    if archive_path.suffix == ".zip":
        with zipfile.ZipFile(archive_path, "r") as zf:
            zf.extractall(extract_to)
    elif archive_path.suffix in [".xz", ".gz"] or ".tar." in archive_path.name:
        with tarfile.open(archive_path, "r:*") as tf:
            tf.extractall(extract_to)
    else:
        raise ValueError(f"Unsupported archive format: {archive_path.suffix}")

    logger.info("Extraction complete")


def find_ffmpeg_binary(extract_dir: Path) -> Path:
    """Find the FFmpeg binary in the extracted directory."""
    system = platform.system()
    exe_name = "ffmpeg.exe" if system == "Windows" else "ffmpeg"

    for path in extract_dir.rglob(exe_name):
        if path.is_file():
            return path

    raise FileNotFoundError(f"Could not find {exe_name} in extracted files")


def install_ffmpeg() -> Path:
    """Download and install FFmpeg to the project directory."""
    system = platform.system()

    if system not in FFMPEG_URLS:
        raise OSError(f"Unsupported operating system: {system}")

    config = FFMPEG_URLS[system]
    project_root = get_project_root()
    ffmpeg_dir = get_ffmpeg_dir()
    temp_dir = project_root / "temp_download"
    archive_path = temp_dir / config["archive"]

    # Create directories
    temp_dir.mkdir(exist_ok=True)
    ffmpeg_dir.mkdir(exist_ok=True)

    try:
        # Download
        download_file(config["url"], archive_path)

        # Extract
        extract_dir = temp_dir / "extracted"
        extract_dir.mkdir(exist_ok=True)
        extract_archive(archive_path, extract_dir)

        # Find and move FFmpeg binary
        ffmpeg_binary = find_ffmpeg_binary(extract_dir)
        bin_dir = ffmpeg_dir / "bin"
        bin_dir.mkdir(exist_ok=True)

        # Copy all binaries (ffmpeg, ffprobe, ffplay)
        for binary in ffmpeg_binary.parent.iterdir():
            if binary.is_file():
                dest = bin_dir / binary.name
                shutil.copy2(binary, dest)
                if system != "Windows":
                    os.chmod(dest, 0o755)

        logger.info(f"FFmpeg installed to: {bin_dir}")
        return bin_dir / config["exe"]

    finally:
        # Cleanup temp files
        if temp_dir.exists():
            shutil.rmtree(temp_dir)
            logger.info("Cleaned up temporary files")


def configure_moviepy() -> None:
    """Configure MoviePy to use the local FFmpeg."""
    ffmpeg_path = get_ffmpeg_path()

    if ffmpeg_path.exists():
        # Set environment variable for MoviePy
        os.environ["IMAGEIO_FFMPEG_EXE"] = str(ffmpeg_path)
        os.environ["FFMPEG_BINARY"] = str(ffmpeg_path)

        # Also set for pydub
        os.environ["PATH"] = str(ffmpeg_path.parent) + os.pathsep + os.environ.get("PATH", "")

        logger.info(f"MoviePy configured to use: {ffmpeg_path}")


def verify_ffmpeg() -> bool:
    """Verify FFmpeg is working."""
    try:
        ffmpeg_path = get_ffmpeg_path()
        result = subprocess.run(
            [str(ffmpeg_path), "-version"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            version_line = result.stdout.split("\n")[0]
            logger.info(f"FFmpeg verified: {version_line}")
            return True
    except Exception as e:
        logger.warning(f"FFmpeg verification failed: {e}")
    return False


def setup() -> bool:
    """Main setup function - ensures FFmpeg is available.

    Returns:
        bool: True if FFmpeg is available and working.
    """
    # Check if already in PATH
    if check_ffmpeg_installed():
        logger.info("FFmpeg found in system PATH.")
        return True

    # Check if already downloaded locally
    if check_local_ffmpeg():
        logger.info("FFmpeg found in project directory.")
        configure_moviepy()
        return verify_ffmpeg()

    # Download and install
    logger.info("FFmpeg not found. Starting automatic installation...")
    try:
        install_ffmpeg()
        configure_moviepy()
        return verify_ffmpeg()
    except Exception as e:
        logger.error(f"Failed to install FFmpeg: {e}")
        logger.error("Please install FFmpeg manually and add it to your PATH.")
        return False


if __name__ == "__main__":
    success = setup()
    sys.exit(0 if success else 1)
