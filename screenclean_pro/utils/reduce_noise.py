"""Noise reduction module for ScreenClean Pro with advanced noise removal."""
import logging
import numpy as np
import soundfile as sf
import noisereduce as nr
from pathlib import Path
from typing import Union
from scipy import signal

logger = logging.getLogger(__name__)


def reduce_noise(
    input_wav: Union[str, Path],
    output_wav: Union[str, Path],
    prop_decrease: float = 0.95,
    stationary: bool = False,
    normalize: bool = True,
    volume_boost: float = 1.8,
    target_peak: float = 0.95,
    n_fft: int = 2048,
    win_length: int = 2048,
    hop_length: int = 512,
    time_constant_s: float = 2.0,
) -> str:
    """
    Advanced noise reduction with multiple stages for cleaner audio.
    
    Args:
        input_wav: Path to input WAV file
        output_wav: Path for output cleaned WAV file
        prop_decrease: Proportion of noise to decrease (0.0 to 1.0)
        stationary: Whether noise is stationary (False = non-stationary is better)
        normalize: Whether to normalize audio levels
        volume_boost: Volume amplification factor
        target_peak: Target peak amplitude for normalization
        n_fft: FFT window size
        win_length: Window length
        hop_length: Hop length
        time_constant_s: Time constant for noise estimation (higher = more smoothing)
    
    Returns:
        str: Path to the cleaned audio file
    """
    input_wav = Path(input_wav)
    output_wav = Path(output_wav)
    
    if not input_wav.exists():
        raise FileNotFoundError(f"Input audio file not found: {input_wav}")
    
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Reducing noise in {input_wav} -> {output_wav}")
    
    try:
        # Load audio
        audio, sample_rate = sf.read(str(input_wav))
        
        # Convert to mono if stereo
        if len(audio.shape) > 1:
            audio = np.mean(audio, axis=1)
        
        duration = len(audio) / sample_rate
        logger.info(f"Audio loaded: sample_rate={sample_rate}, duration={duration:.2f}s, shape={audio.shape}")
        
        # Step 1: Pre-filter - remove very low frequencies (rumble) and very high frequencies (hiss)
        logger.info("Step 1: Applying pre-filtering...")
        audio = pre_filter_audio(audio, sample_rate)
        
        # Step 2: Noise reduction with multiple passes for better results
        logger.info("Step 2: Applying noise reduction (pass 1)...")
        if duration <= 60:
            cleaned = process_audio_chunk(audio, sample_rate, prop_decrease, stationary, n_fft, win_length, hop_length)
        else:
            cleaned = process_audio_in_chunks(audio, sample_rate, prop_decrease, stationary, n_fft, win_length, hop_length, chunk_duration=15)
        
        # Step 3: Second pass noise reduction on the cleaned audio (more aggressive)
        logger.info("Step 3: Applying noise reduction (pass 2 - aggressive)...")
        cleaned = process_audio_chunk(
            cleaned, 
            sample_rate, 
            prop_decrease=min(1.0, prop_decrease * 1.05), 
            stationary=False,
            n_fft=n_fft,
            win_length=win_length,
            hop_length=hop_length
        )
        
        # Step 4: Additional noise gate to remove remaining background noise
        logger.info("Step 4: Applying noise gate...")
        cleaned = apply_noise_gate(cleaned, threshold=0.003, attack_time=0.01, release_time=0.05, sample_rate=sample_rate)
        
        # Step 5: Apply audio enhancement (normalization and volume boost)
        logger.info("Step 5: Applying audio enhancement...")
        enhanced = enhance_audio(cleaned, normalize, volume_boost, target_peak)
        
        # Save cleaned audio
        sf.write(str(output_wav), enhanced, sample_rate)
        
        if not output_wav.exists() or output_wav.stat().st_size == 0:
            raise RuntimeError("Output file is empty or missing")
        
        logger.info(f"Noise reduction complete: {output_wav}")
        return str(output_wav)
        
    except MemoryError as e:
        logger.error(f"Memory error: {e}")
        # Fallback: simpler processing
        logger.warning("Falling back to simpler processing...")
        try:
            cleaned = process_audio_chunk(audio, sample_rate, prop_decrease=0.7, stationary=True, n_fft=1024, win_length=1024, hop_length=256)
            enhanced = enhance_audio(cleaned, normalize=True, volume_boost=1.5, target_peak=0.9)
            sf.write(str(output_wav), enhanced, sample_rate)
            return str(output_wav)
        except:
            raise RuntimeError(f"Failed to reduce noise: {e}")
    except Exception as e:
        logger.error(f"Noise reduction failed: {e}")
        raise RuntimeError(f"Failed to reduce noise: {e}")


def pre_filter_audio(audio, sample_rate):
    """
    Apply bandpass filter to remove extreme frequencies.
    Fixed to handle sample rates correctly.
    """
    try:
        nyquist = sample_rate / 2
        
        # Remove very low frequencies (rumble, AC hum) - below 80Hz
        low_cut = 80.0 / nyquist
        # Remove very high frequencies (hiss) - above 8000Hz  
        high_cut = 8000.0 / nyquist
        
        # Ensure frequencies are within valid range (0 < Wn < 1)
        if low_cut <= 0 or low_cut >= 1:
            low_cut = 0.01  # Default safe value
        if high_cut <= 0 or high_cut >= 1:
            high_cut = 0.99  # Default safe value
        
        # Ensure low_cut < high_cut
        if low_cut >= high_cut:
            low_cut = 0.01
            high_cut = 0.99
        
        logger.info(f"Filter frequencies: low_cut={low_cut:.4f}, high_cut={high_cut:.4f}")
        
        b, a = signal.butter(4, [low_cut, high_cut], btype='band')
        
        # Apply filter
        filtered = signal.filtfilt(b, a, audio)
        return filtered
    except Exception as e:
        logger.warning(f"Pre-filtering failed: {e}, skipping")
        return audio


def apply_noise_gate(audio, threshold=0.003, attack_time=0.01, release_time=0.05, sample_rate=16000):
    """
    Apply a noise gate to remove low-level background noise.
    
    Args:
        audio: Audio signal
        threshold: Amplitude threshold below which audio is attenuated
        attack_time: Time to fully open gate (seconds)
        release_time: Time to fully close gate (seconds)
        sample_rate: Sample rate in Hz
    
    Returns:
        np.ndarray: Gated audio
    """
    try:
        # Calculate attack and release samples
        attack_samples = max(1, int(attack_time * sample_rate))
        release_samples = max(1, int(release_time * sample_rate))
        
        # Calculate envelope
        envelope = np.abs(audio)
        
        # Smooth envelope
        window_size = min(int(0.01 * sample_rate), len(audio) // 10)
        if window_size > 0:
            kernel = np.ones(window_size) / window_size
            envelope = np.convolve(envelope, kernel, mode='same')
        
        # Apply gate
        gated = audio.copy()
        gate_state = 0.0
        attack_coef = 1.0 / attack_samples
        release_coef = 1.0 / release_samples
        
        for i in range(len(audio)):
            if envelope[i] > threshold:
                gate_state = min(1.0, gate_state + attack_coef)
            else:
                gate_state = max(0.0, gate_state - release_coef)
            gated[i] = audio[i] * gate_state
        
        return gated
    except Exception as e:
        logger.warning(f"Noise gate failed: {e}, skipping")
        return audio


def process_audio_in_chunks(audio, sample_rate, prop_decrease, stationary, n_fft, win_length, hop_length, chunk_duration=15):
    """Process audio in smaller chunks to save memory."""
    chunk_samples = int(chunk_duration * sample_rate)
    total_chunks = int(np.ceil(len(audio) / chunk_samples))
    logger.info(f"Processing {total_chunks} chunks of {chunk_duration}s each")
    
    cleaned_chunks = []
    for i in range(total_chunks):
        start = i * chunk_samples
        end = min((i + 1) * chunk_samples, len(audio))
        chunk = audio[start:end]
        
        logger.info(f"Processing chunk {i+1}/{total_chunks}")
        cleaned_chunk = process_audio_chunk(chunk, sample_rate, prop_decrease, stationary, n_fft, win_length, hop_length)
        cleaned_chunks.append(cleaned_chunk)
    
    return np.concatenate(cleaned_chunks)


def process_audio_chunk(audio_chunk, sample_rate, prop_decrease, stationary, n_fft, win_length, hop_length):
    """Process a single chunk of audio with noise reduction."""
    try:
        # Use smaller FFT if chunk is small
        chunk_len = len(audio_chunk)
        if chunk_len < n_fft:
            n_fft = min(512, chunk_len)
            win_length = n_fft
            hop_length = n_fft // 4
        
        # Ensure FFT is at least 64 samples
        n_fft = max(64, n_fft)
        
        # Process with noisereduce
        cleaned = nr.reduce_noise(
            y=audio_chunk,
            sr=sample_rate,
            prop_decrease=prop_decrease,
            stationary=stationary,
            n_fft=n_fft,
            win_length=win_length,
            hop_length=hop_length,
            time_constant_s=2.0,
        )
        
        return cleaned
        
    except MemoryError:
        logger.warning("Memory error in chunk, retrying with smaller FFT")
        smaller_fft = max(64, min(512, len(audio_chunk)))
        try:
            cleaned = nr.reduce_noise(
                y=audio_chunk,
                sr=sample_rate,
                prop_decrease=prop_decrease,
                stationary=stationary,
                n_fft=smaller_fft,
                win_length=smaller_fft,
                hop_length=smaller_fft // 4,
                time_constant_s=2.0,
            )
            return cleaned
        except:
            logger.warning("Falling back to original chunk")
            return audio_chunk
    except Exception as e:
        logger.warning(f"Chunk processing failed: {e}, returning original")
        return audio_chunk


def enhance_audio(audio, normalize=True, volume_boost=1.8, target_peak=0.95):
    """Enhance audio quality with normalization and volume boost."""
    logger.info("Applying audio enhancement...")
    
    enhanced = audio.copy()
    
    # Apply volume boost
    if volume_boost != 1.0:
        logger.info(f"Applying volume boost: {volume_boost}x")
        enhanced = enhanced * volume_boost
    
    # Apply normalization
    if normalize:
        current_peak = np.max(np.abs(enhanced))
        if current_peak > 0:
            norm_factor = target_peak / current_peak
            logger.info(f"Normalizing: peak {current_peak:.3f} -> {target_peak:.3f}")
            enhanced = enhanced * norm_factor
            enhanced = np.clip(enhanced, -1.0, 1.0)
    
    # Remove DC offset
    enhanced = enhanced - np.mean(enhanced)
    
    return enhanced