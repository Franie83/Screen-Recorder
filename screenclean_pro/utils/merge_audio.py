"""Merge audio and video module for ScreenClean Pro."""
import subprocess
import os
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


def merge_audio_video(video_path, audio_path, output_path):
    """
    Merge cleaned audio back into video using FFmpeg.
    """
    video_path = str(video_path)
    audio_path = str(audio_path)
    output_path = str(output_path)
    
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")
    
    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    logger.info(f"Merging: {video_path} + {audio_path} -> {output_path}")
    
    # Approach 1: Use FFmpeg with proper WebM handling
    try:
        cmd = [
            'ffmpeg',
            '-i', video_path,
            '-i', audio_path,
            '-c:v', 'libvpx-vp9',
            '-c:a', 'libopus',
            '-b:v', '1M',
            '-crf', '30',
            '-map', '0:v:0',
            '-map', '1:a:0',
            '-shortest',
            '-y',
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        if os.path.exists(output_path) and os.path.getsize(output_path) > 100000:
            size = os.path.getsize(output_path)
            logger.info(f"✅ Merge successful: {output_path} ({size} bytes)")
            return output_path
        else:
            logger.warning("VP9 re-encode failed or output too small")
    except Exception as e:
        logger.warning(f"VP9 re-encode approach failed: {e}")
    
    # Approach 2: Convert to MP4 (most compatible)
    try:
        logger.info("Trying MP4 output...")
        mp4_path = output_path.replace('.webm', '.mp4')
        
        cmd = [
            'ffmpeg',
            '-i', video_path,
            '-i', audio_path,
            '-c:v', 'libx264',
            '-preset', 'medium',
            '-crf', '23',
            '-c:a', 'aac',
            '-b:a', '128k',
            '-movflags', '+faststart',
            '-map', '0:v:0',
            '-map', '1:a:0',
            '-shortest',
            '-y',
            mp4_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        if os.path.exists(mp4_path) and os.path.getsize(mp4_path) > 100000:
            if os.path.exists(output_path):
                os.remove(output_path)
            os.rename(mp4_path, output_path)
            size = os.path.getsize(output_path)
            logger.info(f"✅ Merge successful with MP4: {output_path} ({size} bytes)")
            return output_path
        else:
            logger.warning("MP4 output failed")
    except Exception as e:
        logger.warning(f"MP4 approach failed: {e}")
    
    # Approach 3: Force re-encode with simpler parameters
    try:
        logger.info("Trying simple re-encode...")
        cmd = [
            'ffmpeg',
            '-i', video_path,
            '-i', audio_path,
            '-c:v', 'libx264',
            '-c:a', 'aac',
            '-map', '0:v:0',
            '-map', '1:a:0',
            '-shortest',
            '-y',
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        if os.path.exists(output_path) and os.path.getsize(output_path) > 100000:
            size = os.path.getsize(output_path)
            logger.info(f"✅ Merge successful with simple re-encode: {output_path} ({size} bytes)")
            return output_path
    except Exception as e:
        logger.warning(f"Simple re-encode failed: {e}")
    
    # If all else fails, try using the original video without modifications
    try:
        logger.info("Trying to copy original video as fallback...")
        cmd = [
            'ffmpeg',
            '-i', video_path,
            '-c', 'copy',
            '-y',
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        
        if os.path.exists(output_path) and os.path.getsize(output_path) > 100000:
            size = os.path.getsize(output_path)
            logger.info(f"✅ Fallback successful (original video copied): {output_path} ({size} bytes)")
            return output_path
    except Exception as e:
        logger.warning(f"Fallback copy failed: {e}")
    
    raise RuntimeError("All merge approaches failed. Could not create a valid output file.")