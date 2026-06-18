/**
 * Upload.js - Handles file upload, processing, and audio settings
 */

let currentFilename = null;
let audioSettings = {
    volume_boost: 1.8,
    noise_reduction: 0.95,
    normalize: true
};

// Audio enhancement settings with user controls
function updateAudioSettings() {
    const volumeSlider = document.getElementById('volumeBoost');
    const noiseSlider = document.getElementById('noiseReduction');
    const normalizeCheckbox = document.getElementById('normalizeAudio');
    
    if (volumeSlider) {
        audioSettings.volume_boost = parseFloat(volumeSlider.value);
    }
    if (noiseSlider) {
        audioSettings.noise_reduction = parseFloat(noiseSlider.value);
    }
    if (normalizeCheckbox) {
        audioSettings.normalize = normalizeCheckbox.checked;
    }
}

// Function to reset settings to defaults
function resetAudioSettings() {
    const volumeSlider = document.getElementById('volumeBoost');
    const noiseSlider = document.getElementById('noiseReduction');
    const normalizeCheckbox = document.getElementById('normalizeAudio');
    
    if (volumeSlider) {
        volumeSlider.value = 1.8;
        updateSliderDisplays();
    }
    if (noiseSlider) {
        noiseSlider.value = 0.95;
        updateSliderDisplays();
    }
    if (normalizeCheckbox) {
        normalizeCheckbox.checked = true;
    }
    
    // Update settings
    updateAudioSettings();
    
    // Show feedback
    showAlert('Settings reset to defaults (Aggressive noise reduction)', 'info');
}

// Function to update slider value displays
function updateSliderDisplays() {
    const volumeDisplay = document.getElementById('volumeDisplay');
    const noiseDisplay = document.getElementById('noiseDisplay');
    const volumeSlider = document.getElementById('volumeBoost');
    const noiseSlider = document.getElementById('noiseReduction');
    
    if (volumeDisplay && volumeSlider) {
        volumeDisplay.textContent = volumeSlider.value + 'x';
    }
    if (noiseDisplay && noiseSlider) {
        noiseDisplay.textContent = Math.round(noiseSlider.value * 100) + '%';
    }
}

// Quick preset function for audio settings
function applyPreset(preset) {
    const volumeSlider = document.getElementById('volumeBoost');
    const noiseSlider = document.getElementById('noiseReduction');
    const normalizeCheckbox = document.getElementById('normalizeAudio');
    
    const presets = {
        'gentle': { volume: 1.2, noise: 0.5, normalize: true, label: 'Gentle (Light noise removal)' },
        'balanced': { volume: 1.5, noise: 0.8, normalize: true, label: 'Balanced (Recommended)' },
        'aggressive': { volume: 2.0, noise: 0.95, normalize: true, label: 'Aggressive (Maximum removal)' },
        'voice': { volume: 2.5, noise: 0.98, normalize: true, label: 'Voice Only (Best for speech)' }
    };
    
    const settings = presets[preset];
    if (settings) {
        if (volumeSlider) volumeSlider.value = settings.volume;
        if (noiseSlider) noiseSlider.value = settings.noise;
        if (normalizeCheckbox) normalizeCheckbox.checked = settings.normalize;
        
        // Update displays
        updateSliderDisplays();
        updateAudioSettings();
        
        // Show feedback
        showAlert(`Applied "${settings.label}" preset`, 'info');
    }
}

// Initialize slider displays when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    // Add event listeners for sliders
    const volumeSlider = document.getElementById('volumeBoost');
    const noiseSlider = document.getElementById('noiseReduction');
    
    if (volumeSlider) {
        volumeSlider.addEventListener('input', function() {
            updateSliderDisplays();
            updateAudioSettings();
        });
    }
    if (noiseSlider) {
        noiseSlider.addEventListener('input', function() {
            updateSliderDisplays();
            updateAudioSettings();
        });
    }
    
    const normalizeCheckbox = document.getElementById('normalizeAudio');
    if (normalizeCheckbox) {
        normalizeCheckbox.addEventListener('change', updateAudioSettings);
    }
    
    // Initial update
    updateSliderDisplays();
    updateAudioSettings();
});

// Upload file function
function uploadFile() {
    const fileInput = document.getElementById('fileInput');
    const file = fileInput.files[0];
    
    if (!file) {
        showAlert('Please select a video file first.', 'warning');
        return;
    }
    
    // Validate file size (500 MB max)
    if (file.size > 500 * 1024 * 1024) {
        showAlert('File too large. Maximum size is 500 MB.', 'danger');
        return;
    }
    
    // Validate file type
    const validTypes = ['video/mp4', 'video/webm', 'video/quicktime', 'video/avi', 'video/x-matroska'];
    const validExtensions = ['.mp4', '.webm', '.mov', '.avi', '.mkv'];
    const ext = '.' + file.name.split('.').pop().toLowerCase();
    
    if (!validTypes.includes(file.type) && !validExtensions.includes(ext)) {
        showAlert('Invalid file type. Please upload MP4, WEBM, MOV, AVI, or MKV.', 'danger');
        return;
    }
    
    // Show upload progress
    const progressDiv = document.getElementById('uploadProgress');
    const progressBar = document.getElementById('uploadProgressBar');
    const statusText = document.getElementById('uploadStatus');
    
    progressDiv.classList.remove('d-none');
    progressBar.style.width = '0%';
    progressBar.textContent = '0%';
    statusText.textContent = 'Uploading...';
    
    const formData = new FormData();
    formData.append('file', file);
    
    fetch('/upload', {
        method: 'POST',
        body: formData
    })
    .then(response => {
        if (!response.ok) {
            return response.json().then(data => {
                throw new Error(data.error || 'Upload failed');
            });
        }
        return response.json();
    })
    .then(data => {
        if (data.success) {
            progressBar.style.width = '100%';
            progressBar.textContent = '100%';
            statusText.textContent = 'Upload complete!';
            
            currentFilename = data.filename;
            document.getElementById('uploadedFilename').textContent = 
                `Uploaded: ${data.filename} (${(data.size / 1024 / 1024).toFixed(2)} MB)`;
            
            // Show processing section and audio controls
            document.getElementById('processingSection').classList.remove('d-none');
            document.getElementById('audioControls').classList.remove('d-none');
            document.getElementById('uploadSection').style.display = 'none';
            
            showAlert('File uploaded successfully! Adjust audio settings below if needed.', 'success');
        } else {
            throw new Error(data.error || 'Upload failed');
        }
    })
    .catch(error => {
        progressDiv.classList.add('d-none');
        showAlert('Upload failed: ' + error.message, 'danger');
    });
}

// Remove noise function
function removeNoise() {
    if (!currentFilename) {
        showAlert('Please upload a file first.', 'warning');
        return;
    }
    
    // Update audio settings before processing
    updateAudioSettings();
    
    // Show processing progress
    const processDiv = document.getElementById('processProgress');
    const processStatus = document.getElementById('processStatus');
    const btnRemove = document.getElementById('btnRemoveNoise');
    
    processDiv.classList.remove('d-none');
    btnRemove.disabled = true;
    btnRemove.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span> Processing...';
    processStatus.textContent = 'Extracting audio...';
    
    // Show settings being used
    const settingsSummary = document.getElementById('settingsSummary');
    if (settingsSummary) {
        settingsSummary.textContent = `Volume: ${audioSettings.volume_boost}x, Noise Reduction: ${Math.round(audioSettings.noise_reduction * 100)}%, Normalization: ${audioSettings.normalize ? 'ON' : 'OFF'}`;
    }
    
    // Show settings in status
    const statusDiv = document.getElementById('processStatus');
    if (statusDiv) {
        statusDiv.innerHTML = `
            Extracting audio... 
            <span class="badge bg-info ms-2">
                ${Math.round(audioSettings.noise_reduction * 100)}% reduction
            </span>
        `;
    }
    
    fetch('/remove-noise', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            filename: currentFilename,
            volume_boost: audioSettings.volume_boost,
            noise_reduction: audioSettings.noise_reduction,
            normalize: audioSettings.normalize
        })
    })
    .then(response => {
        if (!response.ok) {
            return response.json().then(data => {
                throw new Error(data.error || 'Processing failed');
            });
        }
        return response.json();
    })
    .then(data => {
        if (data.success) {
            const statusDiv = document.getElementById('processStatus');
            if (statusDiv) {
                statusDiv.textContent = 'Processing complete!';
            }
            document.getElementById('resultSection').classList.remove('d-none');
            
            // Show download link
            const downloadLink = document.getElementById('downloadLink');
            downloadLink.href = data.download_url;
            
            // Show video preview
            const video = document.getElementById('resultVideo');
            video.src = data.download_url;
            video.load();
            
            showAlert('Video processed successfully! Download your clean video.', 'success');
            
            // Show settings used
            if (data.settings_used) {
                const resultSection = document.getElementById('resultSection');
                // Remove old settings info if exists
                const oldInfo = resultSection.querySelector('.settings-used');
                if (oldInfo) oldInfo.remove();
                
                const settingsInfo = document.createElement('div');
                settingsInfo.className = 'text-muted small mt-2 settings-used';
                settingsInfo.innerHTML = `
                    <i class="bi bi-info-circle"></i> 
                    Used: Volume ${data.settings_used.volume_boost}x, 
                    Noise Reduction ${Math.round(data.settings_used.noise_reduction * 100)}%, 
                    Normalization ${data.settings_used.normalize ? 'ON' : 'OFF'}
                `;
                resultSection.appendChild(settingsInfo);
            }
        } else {
            throw new Error(data.error || 'Processing failed');
        }
    })
    .catch(error => {
        const statusDiv = document.getElementById('processStatus');
        if (statusDiv) {
            statusDiv.textContent = 'Failed';
        }
        showAlert('Processing failed: ' + error.message, 'danger');
    })
    .finally(() => {
        btnRemove.disabled = false;
        btnRemove.innerHTML = '<i class="bi bi-magic me-2"></i>Remove Noise';
        setTimeout(() => {
            if (processDiv) {
                processDiv.classList.add('d-none');
            }
        }, 3000);
    });
}

// Show alert function
function showAlert(message, type = 'info') {
    const container = document.getElementById('alertContainer');
    if (!container) return;
    
    const alert = document.createElement('div');
    alert.className = `alert alert-${type} alert-dismissible fade show`;
    alert.role = 'alert';
    alert.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    container.appendChild(alert);
    
    // Auto dismiss after 10 seconds
    setTimeout(() => {
        alert.classList.remove('show');
        setTimeout(() => alert.remove(), 300);
    }, 10000);
}