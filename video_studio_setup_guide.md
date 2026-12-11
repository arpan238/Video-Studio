# Video Studio

A lightweight, browser-based studio for generating 9:16 vertical educational Shorts (45–60s) with AI voiceovers, word-synced kinetic captions, custom animations, 3D Three.js scenes, and 1-click MP4 export.

---

## Project Structure

```text
video-studio/
├── app.py               # Flask backend (Edge-TTS, FFmpeg export, Python runner)
├── requirements.txt     # Python dependencies
├── static/
│   └── logo.png         # App logo & browser favicon
└── templates/
    └── index.html       # Studio UI, Canvas engine, and Three.js integration
```

> **Note:** `venv/` (the Python virtual environment) is intentionally excluded from this repository. Every user generates their own locally in seconds using the commands below.

---

## Requirements

* **Python 3.10 or newer** — [Download Python](https://www.python.org/downloads/)
  * **Windows users:** Check **"Add python.exe to PATH"** on the first screen of the installer before clicking Install.
* **Internet connection** — Required for Edge-TTS voiceovers and first-time package installation.
* **Modern browser** — Chrome, Edge, or Safari recommended (supports direct hardware-accelerated MP4 recording).

---

## Quick Start

### Option 1: Windows

#### First-Time Setup
Download the repository (**Code → Download ZIP** and extract it, or clone with Git). Open the project folder, click the File Explorer address bar, type `cmd`, press **Enter**, and run:

```cmd
python -m venv venv
venv\Scripts\pip install -r requirements.txt
venv\Scripts\python app.py
```

*(If cloning via Git first: `git clone https://github.com/YOUR_USERNAME/YOUR_REPO.git && cd YOUR_REPO`)*

#### Running It Next Time
You only need to install packages once. Every time after that, run:

```cmd
venv\Scripts\python app.py
```

---

### Option 2: macOS / Linux

#### First-Time Setup
Open a terminal and run:

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPO.git
cd YOUR_REPO
python3 -m venv venv
venv/bin/pip install -r requirements.txt
venv/bin/python app.py
```

#### Running It Next Time
```bash
venv/bin/python app.py
```

---

### Option 3: Host Online on WispByte (No Commands Needed)

1. Create a free Python server on **WispByte** and open the **Files** tab.
2. Upload the repository files keeping the exact folder structure (`app.py`, `requirements.txt`, `templates/index.html`, and `static/logo.png`).
3. Right-click **`app.py`** and select **Use on startup**.
4. Open **Console** and click **Start**. WispByte automatically installs `requirements.txt` and binds to `0.0.0.0:15159` (or your assigned `SERVER_PORT`).

---

## Using the Studio

1. Once the terminal prints `Video Studio running on http://0.0.0.0:15159`, open **`http://127.0.0.1:15159`** in your browser.
2. Pick a mode at the top right and test the preloaded demo:
   * Click **`1. Generate Voice & Preview`** to synthesize the Edge-TTS narration and preview the synced animation.
   * Click **`2. Export MP4`** and keep the browser tab open and visible until the progress bar reaches 100%.

*(To use a custom local port such as `5000`, run `set PORT=5000 && venv\Scripts\python app.py` on Windows CMD, or `PORT=5000 venv/bin/python app.py` on macOS/Linux.)*

---

## Studio Modes Explained

| Mode | Where It Renders | Server Load | Best For |
| :--- | :--- | :--- | :--- |
| **Simple (`JSON`)** | Browser GPU (60 FPS Canvas) | ~2% CPU (TTS only) | Fast explainer Shorts using built-in visual templates (`museum`, `counter`, `newspaper`, `compare`, `timeline`, `radar`, `falling`, `jail`, `room`). |
| **Advanced → `JS Canvas`** | Browser GPU (60 FPS Canvas + Three.js + Web Audio) | ~2% CPU (TTS only) | **Recommended for WispByte & custom 2D/3D videos.** Supports full Three.js 3D scenes, custom shaders, procedural BGM/SFX, and direct browser MP4 export. |
| **Advanced → `Python`** | Server CPU (Pillow + MoviePy + FFmpeg) | High burst | Local PC renders or scripts that require Python libraries (NumPy, Pillow, MoviePy). On 512 MB hosts like WispByte, keep resolution to `540x960` at `18–24 FPS`. |

### Advanced JS Script Contract (`animation.js`)

Any custom script pasted into **Advanced → JS Canvas** follows this minimal structure:

```javascript
const VIDEO_TITLE = "My_Short_Title";
const TEXT = "Your narration script goes here."; // Or a SCENES array

// Optional: runs once before playback (pre-build stars, textures, or Three.js renderer)
function setup(W, H, info) {
  return {}; // returned object is passed as `state` to drawFrame
}

// Optional: Web Audio API background music & SFX routed into `dest`
function setupAudio(audioCtx, dest, remainingDur) {
  return () => {}; // optional cleanup callback
}

// Required: draws each 720x1280 frame
function drawFrame(ctx, t, dur, words, state) {
  // Draw 2D canvas or composite Three.js renderer.domElement
}
```

---

## Troubleshooting

| Issue | Cause | Fix |
| :--- | :--- | :--- |
| **`'python' is not recognized`** | Python wasn't added to PATH on Windows. | Re-run the Python installer, click **Modify**, check **Add Python to environment variables**, and reopen `cmd`. |
| **`ModuleNotFoundError: No module named 'flask'`** | Running global `python` instead of the virtual environment. | Always run `venv\Scripts\python app.py` (Windows) or `venv/bin/python app.py` (macOS/Linux). |
| **`TemplateNotFound: index.html`** | `index.html` is in the root folder instead of `templates/`. | Move `index.html` inside a lowercase `templates/` folder next to `app.py`. |
| **Edge-TTS connection error** | Outdated `edge-tts` package. | Run `venv\Scripts\pip install -U edge-tts` (Windows) or `venv/bin/pip install -U edge-tts` (macOS/Linux). |
| **Exported video freezes or drops frames** | Switched browser tabs during export. | Keep the Video Studio tab open and visible until export reaches 100%. |
| **Python mode crashes on WispByte (OOM)** | Exceeded 512 MB RAM container limit. | Switch to **Advanced → JS Canvas** (0% server render CPU), or lower Python resolution to `540x960` at `18–24 FPS`. |