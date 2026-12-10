# 🎬 Video Studio — 3-Engine 9:16 Shorts Generator

A local **Flask + HTML5 Canvas + Three.js + MoviePy** studio for creating **9:16 vertical short-form videos (`720×1280`)** for YouTube Shorts, Instagram Reels, and TikTok—complete with **Edge-TTS** voiceovers, **word-synced kinetic captions**, live phone-frame preview, and automatic MP4 export.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Backend-000000?logo=flask&logoColor=white)
![Three.js](https://img.shields.io/badge/Three.js-0.187.0-000000?logo=threedotjs&logoColor=white)
![MoviePy](https://img.shields.io/badge/MoviePy-2.x-f97316)
![Format](https://img.shields.io/badge/Output-720x1280%20MP4-22c55e)

---

## ✨ Key Features

- **3 Video Engines in One Local UI:** Switch seamlessly between **Simple JSON**, **Advanced JS Canvas (2D / 2.5D / Three.js 3D)**, and **Advanced Python (MoviePy + Pillow/NumPy)**.
- **Zero-Cost Edge-TTS + Exact Word Sync:** Generates natural neural voiceovers (English & Hindi) with `WordBoundary` timestamps for live yellow word-highlighted captions.
- **GPU-First Browser Preview & Export:** Preview Simple and JS/Three.js videos instantly at **60 fps** in a 9:16 phone frame with **0% server render CPU**, then export directly to an auto-named `.mp4`.
- **True 3D WebGL Ready:** Preloads **`three@0.187.0`** (`window.THREE`) for real-time 3D meshes, GLSL shaders, particles, and 2D HUD overlays.
- **Automatic Cleanup:** Temporary audio files and scripts are cleaned up automatically after rendering and export.

---

## 🛠️ Setup (Windows)

Follow these steps the first time you set up the project:

| Step | Action |
| :---: | :--- |
| **1** | Open the project folder in **File Explorer**. |
| **2** | Click on the **address bar** at the top of File Explorer. |
| **3** | Type **`cmd`** and press **Enter** to open Command Prompt in that folder. |
| **4** | *(Skip if `video_env` already exists)* Create the virtual environment: **`python -m venv video_env`** and press **Enter**. |
| **5** | Run **`video_env\Scripts\pip install flask && mkdir templates`** and press **Enter**. |

> **Full Media & TTS Dependencies:** To enable Edge-TTS narration, FFmpeg MP4 export, and Python MoviePy rendering, also run in the same `cmd` window:
> ```cmd
> video_env\Scripts\pip install edge-tts moviepy imageio-ffmpeg pillow numpy
> ```
> Make sure `index.html` is placed inside the `templates` folder.

---

## 🚀 Start the App (Windows)

| Step | Action |
| :---: | :--- |
| **1** | Open the project folder in **File Explorer**. |
| **2** | Click on the **address bar** at the top of File Explorer. |
| **3** | Type **`cmd`** and press **Enter**. |
| **4** | Run **`video_env\Scripts\python app.py`** and press **Enter**. |
| **5** | Open your browser and go to **`http://127.0.0.1:15159`**. |

> **Custom Port:** The server defaults to port `15159`. You can override it using the `SERVER_PORT` or `PORT` environment variable.

---

## 🎛️ Choose Your Mode

The UI features two top-level tabs (**Simple** and **Advanced**), where **Advanced** switches between **JS Canvas** and **Python**:

| Feature | Simple (`JSON`) | Advanced — `JS Canvas` (2D / 2.5D) | Advanced — `JS Canvas + Three.js` (3D) | Advanced — `Python` (Server) |
| :--- | :--- | :--- | :--- | :--- |
| **Preview Speed** | Instant (60 fps Canvas) | Instant (60 fps GPU) | Instant (60 fps WebGL + 2D) | 1–3 min server render |
| **Server Render CPU** | 0% (TTS only) | 0% (TTS only) | 0% (TTS only) | High (MoviePy + x264) |
| **Visual Freedom** | 9 built-in templates | Custom 2D/2.5D art, HUDs, orbits | True 3D meshes, GLSL shaders, particles | Anything Pillow + NumPy can draw |
| **Audio / SFX** | Built-in `whoosh`, `stamp`, `ding` | Web Audio API BGM + SFX (`setupAudio`) | Web Audio API BGM + SFX (`setupAudio`) | NumPy stereo synthesis |
| **Synced Captions** | Built-in kinetic captions | `drawCaptions` pattern | `drawCaptions` pattern | `draw_captions` pattern |
| **MP4 Export** | Browser `MediaRecorder` / FFmpeg | Browser `MediaRecorder` / FFmpeg | Browser `MediaRecorder` / FFmpeg | Direct server MoviePy MP4 |
| **Best For** | Fact lists, stats, news, stories | Custom explainers, globes, dashboards | Multi-scene 3D worlds, science, shaders | Offline / batch Python pipelines |

---

## 📋 Mode Reference

### 1. Simple Mode (`JSON`)

Paste a JSON script with `{ "videoTitle": "My_Short", "scenes": [...] }`, click **1. Generate Voice & Preview**, then **2. Export MP4**.

| Visual Template | Key Fields | Best Used For |
| :--- | :--- | :--- |
| `room` | `chars: [{ x, mood, hat, badge }]` | Dialogue, characters, storytelling |
| `museum` | `stolen`, `artLabel` | Heists, history, artifacts |
| `counter` | `number`, `suffix`, `sub`, `color` | Big animated statistics & numbers |
| `newspaper` | `headline`, `sub` | Breaking news, historical headlines |
| `compare` | `bars: [{ label, value, max, text, color }]`, `callout` | Side-by-side size/stat comparisons |
| `timeline` | `steps: ["YEAR: event", ...]` | Chronological events & history |
| `radar` | `points: [{ label, dist, angle }]` | Tracking, discovery, space/sea pings |
| `falling` | `icon` (`"cash"` / `"meteor"`), `bigText`, `sub` | Crashes, money drops, dramatic events |
| `jail` | `bigText`, `sub` | Crime stories, bans, verdicts |

- **Backgrounds (`bg`):** `office`, `hotel`, `street`, `ocean`, `space`, `dark`
- **Sound Effects (`sfx`):** `whoosh`, `stamp`, `ding`
- **Optional Overlay (`stamp`):** Angled badge text such as `"TRUE!"` or `"STOLEN!"`

---

### 2. Advanced Mode — JS Canvas (2D / 2.5D & Three.js 3D)

Your script runs inside the studio canvas context (`W = 720`, `H = 1280`) with **`window.THREE` (`three@0.187.0`)** preloaded.

| Symbol | Required | Role |
| :--- | :---: | :--- |
| `VIDEO_TITLE` / `videoTitle` | Recommended | Auto-sanitized output MP4 filename |
| `SCENES` or `TEXT` / `SCRIPT` | **Yes** | Narration text sent to Edge-TTS (`TEXT = SCENES.map(s => s.text).join(" ")`) |
| `setup(width, height, info)` | Optional | Runs once after TTS (`info = { duration, words, videoTitle }`); returns `state` |
| `setupAudio(audioCtx, dest, remainingDur)` | Optional | Procedural Web Audio BGM/SFX routed to `dest`; returns a `() => cleanup()` fn |
| `drawFrame(ctx, t, dur, words, state)` | **Yes** | Pure 60 fps renderer; `words` provides `[{ text, start, end }]` |

> **Three.js Best Practices:** Initialize `THREE.WebGLRenderer({ antialias: true, alpha: false, preserveDrawingBuffer: true })`, set `setPixelRatio(1)` and `setSize(width, height, false)`, return `renderer` inside `state` for automatic WebGL cleanup, and use procedural `CanvasTexture` / GLSL shaders (avoiding external CORS images).

---

### 3. Advanced Mode — Python (`MoviePy + Pillow`)

Paste a self-contained `.py` script and click **Run & Render MP4**.

| Standard | Default Value | Notes |
| :--- | :--- | :--- |
| **Resolution & FPS** | `720×1280` @ `30 fps` | Standard 9:16 vertical Shorts format |
| **Encoding** | `libx264` + `aac` (`ultrafast`, `threads=2`) | Fast local CPU encoding (`logger=None`) |
| **MoviePy API** | `from moviepy import ...` | MoviePy 2.x (not `moviepy.editor`) |
| **TTS Strategy** | Single `edge_tts.Communicate(..., boundary="WordBoundary")` | Uses fallback voices to avoid rate limits |
| **Limits & Retention** | 10-minute timeout · `MAX_SAVED_MP4S = 3` | Auto-renames output `.mp4` and prunes old exports |

---

## 🎙️ Built-In Voices & Speeds

| Voice ID | Language / Accent | Speed Presets |
| :--- | :--- | :---: |
| `en-US-AndrewMultilingualNeural` | English (Multilingual) | `+0%` |
| `en-US-GuyNeural` | English (US) | **`+10%` (Default)** |
| `en-IN-PrabhatNeural` | English (India) | `+18%` |
| `hi-IN-MadhurNeural` | Hindi (Devanagari) | — |

> **Hindi / Unicode Tip:** In custom JS scripts, use `'Nirmala UI', 'Segoe UI', sans-serif` for crisp Devanagari rendering and normalize tokens with `/[^\p{L}\p{M}\p{N}]/gu` so Hindi letters and vowel matras align accurately with Edge-TTS `WordBoundary` timestamps.

---

## 🏗️ Tech Stack & API Endpoints

### Stack

| Layer | Technology |
| :--- | :--- |
| **Backend** | Python 3.13, Flask, `edge-tts`, `moviepy` (2.x), `imageio-ffmpeg`, Pillow, NumPy |
| **Frontend** | `templates/index.html`, HTML5 Canvas (`720×1280`), Web Audio API, `three@0.187.0` |

### Flask API Routes

| Endpoint | Purpose |
| :--- | :--- |
| `POST /api/generate` | Generates Edge-TTS voiceover & timeline for **Simple JSON** mode |
| `POST /api/tts-only` | Generates Edge-TTS audio & `WordBoundary` timestamps for **JS Canvas** mode |
| `POST /api/cleanup-audio` | Cleans up temporary generated audio files |
| `POST /api/export-mp4` | Finalizes / converts browser-recorded WebM exports to MP4 via FFmpeg |
| `POST /api/run-python` | Launches a server-side **Python** MoviePy rendering job |
| `GET /api/python-status/<job_id>` | Polls render status and progress for a Python job |
| `GET /api/video/<filename>` | Streams or downloads rendered MP4 files |

---

## 💡 Export Tips

- **Browser Recording (Simple & JS Modes):** Keep the browser tab **visible and active** while **2. Export MP4** is running so `requestAnimationFrame` maintains a steady 60 fps without browser throttling.
- **Short-Form Pacing:** Aim for **130–170 words** (~45–60 seconds at `+10%` speed) for ideal YouTube Shorts / Reels retention.

---

## 📄 License

Open-source under the **MIT License** — feel free to fork, customize templates, and build your own visual engines.
