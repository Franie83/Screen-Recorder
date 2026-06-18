import subprocess
import os
from pathlib import Path

def extract_audio(video_path, output_wav, sample_rate=4000, channels=1):
    """
    Extract audio from video file using FFmpeg.
    
    Args:
        video_path: Path to input video file
        output_wav: Path for output WAV file
        sample_rate: Audio sample rate (default: 8000 - optimized for voice and memory)
        channels: Number of audio channels (default: 1 for mono)
    
    Returns:
        str: Path to extracted audio file
    
    Raises:
        FileNotFoundError: If input file doesn't exist
        RuntimeError: If extraction fails
    """
    video_path = str(video_path)
    output_wav = str(output_wav)
    
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")
    
    # Create output directory if it doesn't exist
    os.makedirs(os.path.dirname(output_wav), exist_ok=True)
    
    # Build FFmpeg command - optimized for voice with lower sample rate
    # Lower sample rate = less memory usage in noise reduction
    cmd = [
        'ffmpeg',
        '-i', video_path,
        '-vn',  # No video
        '-acodec', 'pcm_s16le',  # WAV format
        '-ar', str(sample_rate),  # Sample rate (8000 Hz is sufficient for voice)
        '-ac', str(channels),  # Channels (mono)
        '-af', 'highpass=f=80, lowpass=f=4000',  # Voice frequency filter (80Hz - 4000Hz)
        '-y',  # Overwrite
        output_wav
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        
        # Check if output file was created successfully
        if not os.path.exists(output_wav) or os.path.getsize(output_wav) == 0:
            # If filtering failed, try without filters
            logger.warning("FFmpeg with filters failed, retrying without filters")
            cmd_no_filter = [
                'ffmpeg',
                '-i', video_path,
                '-vn',
                '-acodec', 'pcm_s16le',
                '-ar', str(sample_rate),
                '-ac', str(channels),
                '-y',
                output_wav
            ]
            result = subprocess.run(cmd_no_filter, capture_output=True, text=True, timeout=60)
            
            if not os.path.exists(output_wav) or os.path.getsize(output_wav) == 0:
                error_msg = result.stderr if result.stderr else "No audio track or empty output"
                raise RuntimeError(f"FFmpeg extraction failed: {error_msg}")
        
        return output_wav
        
    except subprocess.TimeoutExpired:
        raise RuntimeError("Audio extraction timed out (60 seconds)")
    except Exception as e:
        raise RuntimeError(f"Failed to extract audio: {str(e)}")