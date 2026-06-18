/**
 * ScreenClean Pro - Screen Recorder Module
 * Uses MediaRecorder API for browser-based screen and audio recording
 */

let mediaRecorder = null;
let recordedChunks = [];
let stream = null;
let recordingStartTime = null;
let timerInterval = null;
let isPaused = false;
let pausedDuration = 0;
let pauseStartTime = null;

const previewVideo = document.getElementById('previewVideo');
const previewPlaceholder = document.getElementById('previewPlaceholder');
const recordingTimer = document.getElementById('recordingTimer');
const recordingStatus = document.getElementById('recordingStatus');

const btnStart = document.getElementById('btnStart');
const btnPause = document.getElementById('btnPause');
const btnResume = document.getElementById('btnResume');
const btnStop = document.getElementById('btnStop');
const btnDownloadLocal = document.getElementById('btnDownloadLocal');

/**
 * Format seconds into HH:MM:SS
 */
function formatTime(totalSeconds) {
    const hours = Math.floor(totalSeconds / 3600);
    const minutes = Math.floor((totalSeconds % 3600) / 60);
    const seconds = totalSeconds % 60;
    return `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
}

/**
 * Update recording timer display
 */
function updateTimer() {
    const now = Date.now();
    const elapsed = Math.floor((now - recordingStartTime - pausedDuration) / 1000);
    recordingTimer.textContent = formatTime(elapsed);
}

/**
 * Start screen recording
 */
async function startRecording() {
    try {
        // Request screen capture with audio
        stream = await navigator.mediaDevices.getDisplayMedia({
            video: {
                cursor: 'always',
                displaySurface: 'monitor'
            },
            audio: {
                echoCancellation: true,
                noiseSuppression: true,
                sampleRate: 44100
            }
        });

        // Also request microphone if available
        let micStream = null;
        try {
            micStream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    sampleRate: 44100
                }
            });
        } catch (micErr) {
            console.warn('Microphone access denied or not available:', micErr);
        }

        // Combine streams if microphone is available
        if (micStream) {
            const combinedTracks = [
                ...stream.getVideoTracks(),
                ...stream.getAudioTracks(),
                ...micStream.getAudioTracks()
            ];
            stream = new MediaStream(combinedTracks);
        }

        // Show preview
        previewVideo.srcObject = stream;
        previewPlaceholder.classList.add('d-none');

        // Initialize MediaRecorder
        const mimeType = MediaRecorder.isTypeSupported('video/webm;codecs=vp9,opus')
            ? 'video/webm;codecs=vp9,opus'
            : MediaRecorder.isTypeSupported('video/webm;codecs=vp8,opus')
                ? 'video/webm;codecs=vp8,opus'
                : 'video/webm';

        mediaRecorder = new MediaRecorder(stream, { mimeType });

        // Handle data available
        mediaRecorder.ondataavailable = (event) => {
            if (event.data && event.data.size > 0) {
                recordedChunks.push(event.data);
            }
        };

        // Handle recording stop
        mediaRecorder.onstop = () => {
            stopTimer();
            previewVideo.srcObject = null;
            stream.getTracks().forEach(track => track.stop());
            recordingStatus.textContent = 'Stopped';
            recordingStatus.className = 'badge bg-secondary ms-2';
            document.body.classList.remove('recording-active');
        };

        // Handle errors
        mediaRecorder.onerror = (event) => {
            console.error('MediaRecorder error:', event);
            showAlert('Recording error occurred. Please try again.', 'danger');
            stopRecording();
        };

        // Start recording
        recordedChunks = [];
        mediaRecorder.start(1000); // Collect data every second
        recordingStartTime = Date.now();
        pausedDuration = 0;
        isPaused = false;

        // Start timer
        timerInterval = setInterval(updateTimer, 1000);
        recordingStatus.textContent = 'Recording';
        recordingStatus.className = 'badge bg-danger ms-2';
        document.body.classList.add('recording-active');

        // Update button states
        updateButtonStates('recording');

        console.log('Recording started with MIME type:', mimeType);

    } catch (error) {
        console.error('Failed to start recording:', error);
        showAlert('Failed to start recording: ' + error.message, 'danger');
    }
}

/**
 * Pause recording
 */
function pauseRecording() {
    if (mediaRecorder && mediaRecorder.state === 'recording') {
        mediaRecorder.pause();
        isPaused = true;
        pauseStartTime = Date.now();
        clearInterval(timerInterval);
        recordingStatus.textContent = 'Paused';
        recordingStatus.className = 'badge bg-warning text-dark ms-2';
        document.body.classList.remove('recording-active');
        updateButtonStates('paused');
    }
}

/**
 * Resume recording
 */
function resumeRecording() {
    if (mediaRecorder && mediaRecorder.state === 'paused') {
        mediaRecorder.resume();
        isPaused = false;
        if (pauseStartTime) {
            pausedDuration += Date.now() - pauseStartTime;
        }
        timerInterval = setInterval(updateTimer, 1000);
        recordingStatus.textContent = 'Recording';
        recordingStatus.className = 'badge bg-danger ms-2';
        document.body.classList.add('recording-active');
        updateButtonStates('recording');
    }
}

/**
 * Stop recording
 */
function stopRecording() {
    if (mediaRecorder && mediaRecorder.state !== 'inactive') {
        mediaRecorder.stop();
    }
    if (stream) {
        stream.getTracks().forEach(track => track.stop());
    }
    updateButtonStates('stopped');
    btnDownloadLocal.disabled = false;
}

/**
 * Stop timer
 */
function stopTimer() {
    if (timerInterval) {
        clearInterval(timerInterval);
        timerInterval = null;
    }
}

/**
 * Download local recording
 */
function downloadLocalRecording() {
    if (recordedChunks.length === 0) {
        showAlert('No recording available to download.', 'warning');
        return;
    }

    const blob = new Blob(recordedChunks, { type: 'video/webm' });
    const url = URL.createObjectURL(blob);
    const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
    const filename = `screenclean-recording-${timestamp}.webm`;

    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);

    showAlert('Recording downloaded successfully!', 'success');
}

/**
 * Update button states based on recording status
 */
function updateButtonStates(state) {
    const states = {
        ready: { start: false, pause: true, resume: true, stop: true, download: true },
        recording: { start: true, pause: false, resume: true, stop: false, download: true },
        paused: { start: true, pause: true, resume: false, stop: false, download: true },
        stopped: { start: false, pause: true, resume: true, stop: true, download: false }
    };

    const current = states[state] || states.ready;
    btnStart.disabled = current.start;
    btnPause.disabled = current.pause;
    btnResume.disabled = current.resume;
    btnStop.disabled = current.stop;
    btnDownloadLocal.disabled = current.download;
}

// Handle user ending screen share via browser UI
if (previewVideo) {
    previewVideo.addEventListener('ended', () => {
        if (mediaRecorder && mediaRecorder.state !== 'inactive') {
            stopRecording();
        }
    });
}

// Listen for stream inactive (user clicks "Stop sharing")
stream?.addEventListener?.('inactive', () => {
    stopRecording();
});
