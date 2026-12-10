import asyncio
import gc
import os
import re
import subprocess
import sys
import tempfile
import threading
import uuid
import edge_tts
import imageio_ffmpeg
from flask import Flask, jsonify, render_template, request, send_file
from moviepy import AudioFileClip

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AUDIO_PATH = os.path.join(BASE_DIR, "voiceover.mp3")
PORT = int(os.environ.get("SERVER_PORT") or os.environ.get("PORT") or 15159)
MAX_SAVED_MP4S = 3

PY_JOBS = {}
PY_LOCK = threading.Lock()

RUNNER_WRAPPER = r'''
import os, runpy, sys

def emit(pct, msg):
    print(f"__STUDIO_PROG__:{pct}:{msg}", flush=True)

# Lower render priority on Linux so Flask status polling stays responsive under 35% CPU cap
if hasattr(os, "nice"):
    try:
        os.nice(10)
    except OSError:
        pass

emit(5, "Initializing script...")

# Fallback for Windows font paths when running on Linux (WispByte)
try:
    from PIL import ImageFont
    _orig_truetype = ImageFont.truetype
    _LINUX_FONTS = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    )

    def _safe_truetype(font=None, size=10, *a, **kw):
        if isinstance(font, str) and not os.path.exists(font):
            for lf in _LINUX_FONTS:
                if os.path.exists(lf):
                    return _orig_truetype(lf, size, *a, **kw)
            try:
                return ImageFont.load_default(size=size)
            except TypeError:
                return ImageFont.load_default()
        return _orig_truetype(font, size, *a, **kw)

    ImageFont.truetype = _safe_truetype
except Exception:
    pass

try:
    import edge_tts
    _orig_save = edge_tts.Communicate.save
    _orig_stream = edge_tts.Communicate.stream

    async def _p_save(self, *a, **kw):
        emit(12, "Generating Edge-TTS voiceover...")
        return await _orig_save(self, *a, **kw)

    async def _p_stream(self, *a, **kw):
        emit(12, "Generating Edge-TTS voiceover...")
        async for chunk in _orig_stream(self, *a, **kw):
            yield chunk

    edge_tts.Communicate.save = _p_save
    edge_tts.Communicate.stream = _p_stream
except Exception:
    pass

try:
    from proglog import ProgressBarLogger
    from moviepy.video.VideoClip import VideoClip

    class _StudioLogger(ProgressBarLogger):
        def __init__(self):
            super().__init__()
            self._last = -1

        def bars_callback(self, bar, attr, value, old_value=None):
            try:
                if attr != "index":
                    return
                total = self.bars.get(bar, {}).get("total") or 0
                if total <= 0:
                    return
                if bar in ("frame_index", "t"):
                    pct = 20 + int((value / total) * 76)
                    if pct != self._last:
                        self._last = pct
                        emit(min(96, pct), f"Rendering frames ({value}/{total})...")
                elif bar == "chunk":
                    pct = 14 + int((value / total) * 6)
                    if pct != self._last:
                        self._last = pct
                        emit(min(20, pct), "Mixing audio...")
            except Exception:
                pass

    _orig_write = VideoClip.write_videofile

    def _p_write(self, *a, **kw):
        if kw.get("logger") in (None, "bar"):
            kw["logger"] = _StudioLogger()
        # Enforce low-RAM / low-CPU x264 defaults on Linux hosts (WispByte 512MB)
        if os.name != "nt":
            kw["threads"] = 1
            kw.setdefault("preset", "ultrafast")
            kw.setdefault("audio_fps", 22050)
            kw.setdefault("audio_bitrate", "96k")
            if not kw.get("ffmpeg_params"):
                kw["ffmpeg_params"] = [
                    "-crf", "25",
                    "-pix_fmt", "yuv420p",
                    "-x264-params", "rc-lookahead=10:ref=1:bframes=0",
                ]
        emit(20, "Starting video render...")
        return _orig_write(self, *a, **kw)

    VideoClip.write_videofile = _p_write
except Exception:
    pass

target = sys.argv[1]
sys.argv = [target]
runpy.run_path(target, run_name="__main__")
'''


def safe_filename(name):
    cleaned = re.sub(r'[<>:"/\\|?*]+', "", (name or "").strip())
    cleaned = re.sub(r"\s+", "_", cleaned).strip("._")
    return cleaned[:60] or "studio_video"


def extract_python_title(code):
    m = re.search(r'^\s*VIDEO_TITLE\s*=\s*["\']([^"\']+)["\']', code, re.MULTILINE)
    if m:
        return m.group(1)
    m = re.search(r'^\s*OUTPUT_FILE\s*=\s*["\']([^"\']+)\.mp4["\']', code, re.MULTILINE)
    if m and m.group(1).lower() != "output":
        return m.group(1)
    return "advanced_video"


def cleanup_voiceover():
    if os.path.exists(AUDIO_PATH):
        try:
            os.remove(AUDIO_PATH)
        except OSError:
            pass


def prune_old_mp4s(keep_path=None):
    """Keep only the most recent MP4 files so WispByte's 1 GB disk stays free."""
    mp4s = []
    for f in os.listdir(BASE_DIR):
        if f.lower().endswith(".mp4"):
            full = os.path.join(BASE_DIR, f)
            if keep_path and os.path.abspath(full) == os.path.abspath(keep_path):
                continue
            try:
                mp4s.append((os.path.getmtime(full), full))
            except OSError:
                pass
    mp4s.sort(reverse=True)
    for _, old_path in mp4s[MAX_SAVED_MP4S - 1 :]:
        try:
            os.remove(old_path)
        except OSError:
            pass


async def synthesize_tts(text, voice, rate):
    voices = [voice] + [v for v in ("en-US-AndrewMultilingualNeural", "en-US-GuyNeural", "en-US-ChristopherNeural") if v != voice]
    last_err = None
    for v in voices:
        try:
            try:
                comm = edge_tts.Communicate(text, voice=v, rate=rate, boundary="WordBoundary")
            except TypeError:
                comm = edge_tts.Communicate(text, voice=v, rate=rate)
            words = []
            with open(AUDIO_PATH, "wb") as f:
                async for chunk in comm.stream():
                    ctype = chunk.get("type")
                    if ctype == "audio":
                        f.write(chunk["data"])
                    elif ctype == "WordBoundary":
                        start = chunk["offset"] / 1e7
                        dur = chunk["duration"] / 1e7
                        words.append({"text": chunk["text"], "start": start, "end": start + dur})
            if os.path.exists(AUDIO_PATH) and os.path.getsize(AUDIO_PATH) > 500:
                return words
        except Exception as e:
            last_err = e
            await asyncio.sleep(0.8)
    raise RuntimeError(f"Edge-TTS failed: {last_err}")


def fallback_word_timings(text, total_dur):
    tokens = re.findall(r"\S+", text)
    if not tokens:
        return []
    weights = [max(2, len(re.sub(r"[^\w]", "", w))) for w in tokens]
    total_w = sum(weights)
    words, cur = [], 0.0
    for tok, w in zip(tokens, weights):
        seg = total_dur * (w / total_w)
        words.append({"text": tok, "start": cur, "end": cur + seg})
        cur += seg
    return words


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok", "port": PORT})


# --- ADVANCED JS MODE: LIGHTWEIGHT TTS-ONLY & CLEANUP ---

@app.route("/api/tts-only", methods=["POST"])
def tts_only():
    data = request.get_json(force=True)
    text = (data.get("text") or "").strip()
    voice = data.get("voice", "en-US-AndrewMultilingualNeural")
    rate = data.get("rate", "+10%")

    if not text:
        return jsonify({"error": "Narration text is empty"}), 400

    try:
        words = asyncio.run(synthesize_tts(text, voice, rate))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    with AudioFileClip(AUDIO_PATH) as clip:
        duration = float(clip.duration)

    if not words:
        words = fallback_word_timings(text, duration)

    gc.collect()
    return jsonify({
        "audio_url": f"/api/audio?v={int(os.path.getmtime(AUDIO_PATH) * 1000)}",
        "duration": round(duration, 3),
        "words": words,
    })


@app.route("/api/cleanup-audio", methods=["POST"])
def cleanup_audio_route():
    cleanup_voiceover()
    return jsonify({"status": "ok"})


# --- SIMPLE MODE (JSON) ---

@app.route("/api/generate", methods=["POST"])
def generate():
    data = request.get_json(force=True)
    scenes = data.get("scenes", [])
    voice = data.get("voice", "en-US-AndrewMultilingualNeural")
    rate = data.get("rate", "+10%")

    if not scenes:
        return jsonify({"error": "No scenes provided"}), 400

    full_text = " ".join(s.get("text", "").strip() for s in scenes if s.get("text", "").strip())
    if not full_text:
        return jsonify({"error": "Scene text is empty"}), 400

    try:
        words = asyncio.run(synthesize_tts(full_text, voice, rate))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    with AudioFileClip(AUDIO_PATH) as clip:
        duration = float(clip.duration)

    if not words:
        words = fallback_word_timings(full_text, duration)

    counts = [max(1, len(re.findall(r"\S+", s.get("text", "")))) for s in scenes]
    total_counts = sum(counts)
    timed_scenes = []
    word_idx = 0

    for i, (scene, cnt) in enumerate(zip(scenes, counts)):
        if words and len(words) >= len(scenes):
            next_idx = len(words) if i == len(scenes) - 1 else min(len(words) - 1, round((sum(counts[: i + 1]) / total_counts) * len(words)))
            start_t = 0.0 if i == 0 else words[min(word_idx, len(words) - 1)]["start"]
            end_t = duration if i == len(scenes) - 1 else words[min(next_idx, len(words) - 1)]["start"]
            word_idx = next_idx
        else:
            start_t = duration * (sum(counts[:i]) / total_counts)
            end_t = duration * (sum(counts[: i + 1]) / total_counts)

        s_copy = dict(scene)
        s_copy["start"] = round(start_t, 3)
        s_copy["end"] = round(max(start_t + 0.5, end_t), 3)
        timed_scenes.append(s_copy)

    gc.collect()
    return jsonify({
        "audio_url": f"/api/audio?v={int(os.path.getmtime(AUDIO_PATH) * 1000)}",
        "duration": round(duration, 3),
        "words": words,
        "scenes": timed_scenes,
    })


@app.route("/api/audio")
def serve_audio():
    resp = send_file(AUDIO_PATH, mimetype="audio/mpeg")
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.route("/api/export-mp4", methods=["POST"])
def export_mp4():
    if "video" not in request.files:
        return jsonify({"error": "Missing video upload"}), 400

    title = request.form.get("title", "studio_video")
    filename = f"{safe_filename(title)}.mp4"
    out_path = os.path.join(BASE_DIR, filename)

    with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as tmp:
        request.files["video"].save(tmp.name)
        webm_path = tmp.name

    try:
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        cmd = [
            ffmpeg, "-y",
            "-threads", "1",
            "-i", webm_path,
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart",
            out_path,
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        if os.path.exists(webm_path):
            os.remove(webm_path)

    cleanup_voiceover()
    prune_old_mp4s(keep_path=out_path)
    gc.collect()
    return send_file(out_path, as_attachment=True, download_name=filename)


# --- ADVANCED MODE (PYTHON) WITH LIVE PROGRESS ---

def _update_job(job_id, **fields):
    with PY_LOCK:
        if job_id in PY_JOBS:
            PY_JOBS[job_id].update(fields)


def _execute_python_job(job_id, code, custom_title):
    title = custom_title or extract_python_title(code)
    target_filename = f"{safe_filename(title)}.mp4"
    target_path = os.path.join(BASE_DIR, target_filename)

    before_mp4s = {
        f: os.path.getmtime(os.path.join(BASE_DIR, f))
        for f in os.listdir(BASE_DIR)
        if f.lower().endswith(".mp4")
    }

    temp_script = os.path.join(BASE_DIR, f"_temp_render_{job_id}.py")
    runner_script = os.path.join(BASE_DIR, f"_runner_{job_id}.py")

    with open(temp_script, "w", encoding="utf-8") as f:
        f.write(code)
    with open(runner_script, "w", encoding="utf-8") as f:
        f.write(RUNNER_WRAPPER)

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    env["MALLOC_ARENA_MAX"] = "2"

    log_lines = []
    timed_out = False

    try:
        proc = subprocess.Popen(
            [sys.executable, "-u", runner_script, temp_script],
            cwd=BASE_DIR,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=env,
        )

        def _kill_on_timeout():
            nonlocal timed_out
            timed_out = True
            try:
                proc.kill()
            except Exception:
                pass

        timer = threading.Timer(600, _kill_on_timeout)
        timer.start()

        try:
            for raw_line in proc.stdout:
                line = raw_line.rstrip("\r\n")
                if line.startswith("__STUDIO_PROG__:"):
                    parts = line.split(":", 2)
                    if len(parts) == 3:
                        try:
                            pct = max(0, min(98, int(parts[1])))
                            _update_job(job_id, progress=pct, stage=parts[2])
                        except ValueError:
                            pass
                elif line.strip():
                    log_lines.append(line)
                    if len(log_lines) > 60:
                        log_lines.pop(0)
                    m = re.search(r"\b(\d{1,3})%", line)
                    if m:
                        p = int(m.group(1))
                        if 0 <= p <= 100:
                            scaled = 20 + int(p * 0.75)
                            _update_job(job_id, progress=min(96, scaled))
            proc.wait()
        finally:
            timer.cancel()

        if timed_out:
            _update_job(job_id, status="error", error="Render timed out after 10 minutes.", stage="Timed out")
            return

        if proc.returncode != 0:
            err = "\n".join(log_lines[-25:]) or "Unknown Python error (or out of memory on 512MB container)"
            _update_job(job_id, status="error", error=err[-1400:], stage="Render failed")
            return

        _update_job(job_id, progress=98, stage="Finalizing MP4 & cleaning up...")

        changed = []
        for f in os.listdir(BASE_DIR):
            if f.lower().endswith(".mp4"):
                full = os.path.join(BASE_DIR, f)
                mtime = os.path.getmtime(full)
                if f not in before_mp4s or mtime > before_mp4s[f] + 0.01:
                    changed.append((mtime, full))

        if not changed:
            _update_job(
                job_id,
                status="error",
                error="Script finished without creating an .mp4 file.\n" + "\n".join(log_lines[-10:]),
                stage="No MP4 found",
            )
            return

        newest_mp4 = sorted(changed, reverse=True)[0][1]
        if os.path.abspath(newest_mp4) != os.path.abspath(target_path):
            os.replace(newest_mp4, target_path)

        cleanup_voiceover()
        prune_old_mp4s(keep_path=target_path)
        gc.collect()

        _update_job(
            job_id,
            status="done",
            progress=100,
            stage=f"Saved {target_filename}",
            result={
                "filename": target_filename,
                "video_url": f"/api/video/{target_filename}?v={int(os.path.getmtime(target_path) * 1000)}",
                "download_url": f"/api/video/{target_filename}?download=1",
                "logs": "\n".join(log_lines[-10:])[-600:],
            },
        )
    except Exception as e:
        _update_job(job_id, status="error", error=str(e), stage="Error")
    finally:
        for p in (temp_script, runner_script):
            if os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass


@app.route("/api/run-python", methods=["POST"])
def run_python():
    data = request.get_json(force=True)
    code = (data.get("code") or "").strip()
    custom_title = (data.get("title") or "").strip()

    if not code:
        return jsonify({"error": "Python code is empty"}), 400

    job_id = uuid.uuid4().hex[:12]
    with PY_LOCK:
        PY_JOBS[job_id] = {
            "status": "running",
            "progress": 2,
            "stage": "Starting Python...",
            "error": None,
            "result": None,
        }

    t = threading.Thread(target=_execute_python_job, args=(job_id, code, custom_title), daemon=True)
    t.start()
    return jsonify({"job_id": job_id})


@app.route("/api/python-status/<job_id>")
def python_status(job_id):
    with PY_LOCK:
        job = PY_JOBS.get(job_id)
        if not job:
            return jsonify({"error": "Job not found"}), 404
        return jsonify(dict(job))


@app.route("/api/video/<path:filename>")
def serve_video(filename):
    safe = os.path.basename(filename)
    if not safe.lower().endswith(".mp4"):
        return jsonify({"error": "Invalid file"}), 400
    full_path = os.path.join(BASE_DIR, safe)
    if not os.path.exists(full_path):
        return jsonify({"error": "Video not found"}), 404
    as_dl = request.args.get("download") == "1"
    resp = send_file(full_path, mimetype="video/mp4", as_attachment=as_dl, download_name=safe)
    resp.headers["Cache-Control"] = "no-store"
    return resp


if __name__ == "__main__":
    print(f"Video Studio running on http://0.0.0.0:{PORT}", flush=True)
    app.run(host="0.0.0.0", port=PORT, debug=False, threaded=True)