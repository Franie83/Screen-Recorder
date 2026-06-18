"""ScreenClean Pro - Flask Application.

A web application for screen recording and audio/video noise removal.
Built with Python Flask, MoviePy, noisereduce, and Bootstrap 5.

FFmpeg is automatically downloaded and configured on first run.
"""
import logging
import os
import uuid
from pathlib import Path
from datetime import datetime

# Auto-setup FFmpeg before importing MoviePy
import setup_ffmpeg
ffmpeg_ready = setup_ffmpeg.setup()

from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge

import config
from utils import extract_audio, reduce_noise, merge_audio_video, cleanup_temp_files

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__, instance_relative_config=True)
app.config.from_object(config)

# Ensure required directories exist
for folder in [config.UPLOAD_FOLDER, config.PROCESSED_FOLDER, config.TEMP_FOLDER,
               config.RECORDINGS_FOLDER, config.INSTANCE_FOLDER]:
    folder.mkdir(parents=True, exist_ok=True)


def allowed_file(filename: str) -> bool:
    """Check if a file has an allowed extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in config.ALLOWED_EXTENSIONS


def generate_unique_filename(original_filename: str) -> str:
    """Generate a unique filename using UUID while preserving extension."""
    ext = original_filename.rsplit(".", 1)[1].lower() if "." in original_filename else "webm"
    return f"{uuid.uuid4().hex}.{ext}"


@app.route("/")
def index() -> str:
    """Render the home page with screen recorder and upload interface."""
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload() -> tuple:
    """Handle video file upload."""
    if "file" not in request.files:
        return jsonify({"success": False, "error": "No file part in the request."}), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({"success": False, "error": "No file selected."}), 400

    if not allowed_file(file.filename):
        return jsonify({
            "success": False,
            "error": f"Invalid file type. Allowed: {', '.join(sorted(config.ALLOWED_EXTENSIONS))}"
        }), 400

    try:
        filename = generate_unique_filename(secure_filename(file.filename))
        file_path = config.UPLOAD_FOLDER / filename
        file.save(str(file_path))

        file_size = file_path.stat().st_size
        logger.info(f"File uploaded: {filename} ({file_size} bytes)")

        return jsonify({
            "success": True,
            "filename": filename,
            "path": str(file_path),
            "size": file_size
        }), 200

    except Exception as e:
        logger.error(f"Upload failed: {e}")
        return jsonify({"success": False, "error": f"Upload failed: {str(e)}"}), 500


@app.route("/remove-noise", methods=["POST"])
def remove_noise() -> tuple:
    """
    Process uploaded video: extract audio, reduce noise, merge back.
    Accepts user-controlled audio enhancement parameters.
    """
    data = request.get_json()

    if not data or "filename" not in data:
        return jsonify({"success": False, "error": "Filename is required."}), 400

    filename = secure_filename(data["filename"])
    video_path = config.UPLOAD_FOLDER / filename

    if not video_path.exists():
        return jsonify({"success": False, "error": "File not found. Please upload first."}), 404

    # Get user-controlled audio enhancement parameters with defaults
    volume_boost = float(data.get("volume_boost", 1.8))
    noise_reduction = float(data.get("noise_reduction", 0.95))
    normalize = data.get("normalize", True)
    if isinstance(normalize, str):
        normalize = normalize.lower() in ['true', '1', 'yes']
    
    # Clamp values to safe ranges
    volume_boost = max(0.5, min(3.0, volume_boost))  # 0.5x to 3.0x
    noise_reduction = max(0.0, min(1.0, noise_reduction))  # 0% to 100%
    
    process_id = uuid.uuid4().hex
    temp_wav = config.TEMP_FOLDER / f"{process_id}_extracted.wav"
    cleaned_wav = config.TEMP_FOLDER / f"{process_id}_cleaned.wav"

    # Always use MP4 output for better compatibility
    output_filename = f"{process_id}_cleaned.mp4"
    output_path = config.PROCESSED_FOLDER / output_filename

    temp_files = [temp_wav, cleaned_wav]

    try:
        logger.info(f"Starting noise removal for: {filename}")
        logger.info(f"Audio settings: volume_boost={volume_boost}x, noise_reduction={noise_reduction}, normalize={normalize}")

        logger.info("Step 1/3: Extracting audio...")
        extract_audio(video_path, temp_wav, sample_rate=16000, channels=1)

        logger.info("Step 2/3: Reducing noise and enhancing audio...")
        reduce_noise(
            temp_wav, 
            cleaned_wav, 
            prop_decrease=noise_reduction,
            stationary=False,           # Non-stationary works better for most recordings
            normalize=normalize,
            volume_boost=volume_boost,
            target_peak=0.95,
            n_fft=2048,
            win_length=2048,
            hop_length=512,
            time_constant_s=2.0
        )

        logger.info("Step 3/3: Merging audio and video...")
        merge_audio_video(video_path, cleaned_wav, output_path)

        logger.info(f"Processing complete: {output_filename}")

        return jsonify({
            "success": True,
            "download_url": f"/download/{output_filename}",
            "filename": output_filename,
            "settings_used": {
                "volume_boost": volume_boost,
                "noise_reduction": noise_reduction,
                "normalize": normalize
            }
        }), 200

    except Exception as e:
        logger.error(f"Noise removal failed: {e}")
        if output_path.exists():
            output_path.unlink()
        return jsonify({"success": False, "error": f"Processing failed: {str(e)}"}), 500

    finally:
        # Keep temp files for debugging - comment out to enable cleanup
        logger.info(f"Temp files kept for debugging: {temp_files}")
        # cleanup_temp_files(temp_files, silent=True)


@app.route("/download/<filename>")
def download(filename: str) -> tuple:
    """Serve processed video file for download."""
    filename = secure_filename(filename)
    file_path = config.PROCESSED_FOLDER / filename

    if not file_path.exists():
        return jsonify({"success": False, "error": "File not found."}), 404

    return send_from_directory(
        str(config.PROCESSED_FOLDER),
        filename,
        as_attachment=True,
        download_name=f"screenclean_{filename}"
    )


@app.route("/health")
def health() -> dict:
    """Health check endpoint."""
    return jsonify({
        "status": "running",
        "ffmpeg_ready": ffmpeg_ready,
        "timestamp": datetime.utcnow().isoformat()
    })


@app.errorhandler(RequestEntityTooLarge)
def handle_too_large(e):
    """Handle file upload exceeding maximum size limit."""
    return jsonify({
        "success": False,
        "error": f"File too large. Maximum size is {config.MAX_CONTENT_LENGTH // (1024 * 1024)} MB."
    }), 413


@app.errorhandler(404)
def handle_not_found(e):
    return jsonify({"success": False, "error": "Resource not found."}), 404


@app.errorhandler(500)
def handle_server_error(e):
    logger.error(f"Server error: {e}")
    return jsonify({"success": False, "error": "Internal server error."}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=config.DEBUG)