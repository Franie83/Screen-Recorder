# ScreenClean Pro

A complete web application for **screen recording** and **audio/video noise removal**, built with Python Flask, MoviePy, and noisereduce.

> **No FFmpeg installation required!** The app automatically downloads and configures FFmpeg on first run.

## Features

- **Screen Recording**: Record your screen + microphone directly in the browser
- **Audio Noise Removal**: Remove background noise, hiss, and hum from video audio
- **Video Processing**: Extract audio, clean it, and merge back into video
- **Local Downloads**: Save recordings locally or download processed videos
- **Responsive UI**: Works on desktop and mobile devices
- **Auto-FFmpeg**: No manual FFmpeg installation needed

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.12, Flask |
| Video Processing | MoviePy, FFmpeg (auto-downloaded) |
| Audio Processing | noisereduce, librosa, soundfile, scipy |
| Frontend | HTML5, CSS3, Bootstrap 5, Vanilla JavaScript |
| Recording | MediaRecorder API, getDisplayMedia() |

## Quick Start (Easiest Method)

### 1. Install Python 3.12
Download from [python.org](https://python.org) and install with "Add Python to PATH" checked.

### 2. Extract the Project
Unzip `screenclean_pro.zip` to any folder.

### 3. Open Terminal in Project Folder
```bash
cd screenclean_pro
```

### 4. Create Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 5. Install Dependencies
```bash
pip install -r requirements.txt
```

### 6. Run the App
```bash
python app.py
```

> **First run only:** FFmpeg will be automatically downloaded (~80MB). This takes 2-5 minutes depending on your internet speed.

### 7. Open in Browser
Navigate to: [http://127.0.0.1:5000](http://127.0.0.1:5000)

---

## Manual FFmpeg Setup (Optional)

If automatic download fails or you prefer manual installation:

**Windows:**
1. Download from [ffmpeg.org/download.html](https://ffmpeg.org/download.html)
2. Extract to `C:\ffmpeg`
3. Add `C:\ffmpeg\bin` to your system PATH
4. Verify: `ffmpeg -version`

**macOS:**
```bash
brew install ffmpeg
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt update && sudo apt install ffmpeg
```

## Project Structure

```
screenclean_pro/
├── app.py                  # Flask application entry point
├── config.py               # Configuration settings
├── setup_ffmpeg.py         # Auto-download FFmpeg
├── requirements.txt        # Python dependencies
├── README.md              # This file
├── uploads/               # Uploaded video files
├── processed/             # Processed output videos
├── temp/                  # Temporary audio files
├── ffmpeg/                # Auto-downloaded FFmpeg (created on first run)
├── utils/
│   ├── __init__.py
│   ├── extract_audio.py   # Extract audio from video
│   ├── reduce_noise.py    # Noise reduction with noisereduce
│   ├── merge_audio.py     # Merge cleaned audio with video
│   └── cleanup.py         # Temporary file cleanup
├── templates/
│   ├── base.html          # Base layout template
│   └── index.html         # Main page template
└── static/
    ├── css/
    │   └── style.css      # Custom styles
    ├── js/
    │   ├── recorder.js    # Screen recording logic
    │   └── upload.js      # Upload & processing logic
    └── recordings/        # Local recording storage
```

## How to Use

### Screen Recording
1. Click **Start** to begin recording your screen
2. Select which screen/window to share (include audio if desired)
3. Click **Pause** to pause, **Resume** to continue
4. Click **Stop** to finish recording
5. Click **Download** to save the raw recording locally

### Noise Removal
1. Click **Choose File** and select your video
2. Click **Upload Video** to send it to the server
3. Click **Remove Noise** to process the video
4. Wait for processing (extract audio → clean → merge)
5. Preview and **Download Clean Video**

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Home page |
| POST | `/upload` | Upload video file |
| POST | `/remove-noise` | Process video noise removal |
| GET | `/download/<filename>` | Download processed video |
| GET | `/health` | Health check |

## Processing Pipeline

```
Upload Video
    ↓
Extract Audio (MoviePy → WAV, 16kHz, mono)
    ↓
Reduce Noise (noisereduce + librosa spectral gating)
    ↓
Merge Audio (MoviePy: cleaned audio + original video)
    ↓
Download MP4
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| FFmpeg download fails | Run `python setup_ffmpeg.py` manually, or install FFmpeg yourself |
| Upload fails | Check file size ≤ 500 MB and format is supported |
| No audio in recording | Allow audio when sharing screen in browser |
| Processing timeout | Large videos take longer; check server logs |
| Microphone not recorded | Grant microphone permissions in browser |
| "Module not found" errors | Run `pip install -r requirements.txt` again |

## License

MIT License - Free for personal and commercial use.

## Credits

Built with [Flask](https://flask.palletsprojects.com), [MoviePy](https://zulko.github.io/moviepy), [noisereduce](https://github.com/timsainb/noisereduce), and [Bootstrap 5](https://getbootstrap.com).
