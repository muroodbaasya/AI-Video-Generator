import os
import json
import subprocess
import uuid
import base64
import shutil
import time
import requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent.parent
# PythonAnywhere memakai nama file .env.pa; lokal memakai .env.
load_dotenv(BASE_DIR / ".env.pa")
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
ASSETS_DIR = BASE_DIR / "assets"
PROJECTS_DIR = BASE_DIR / "projects"

for d in (UPLOAD_DIR, OUTPUT_DIR, ASSETS_DIR, PROJECTS_DIR):
    d.mkdir(exist_ok=True)

HF_MODEL = "kuning233/wav2lip-hf"

PRESETS = {
    "1080x1920": {"label": "TikTok / Reels / Shorts", "w": 1080, "h": 1920, "ratio": 9 / 16},
    "1080x1080": {"label": "Instagram Post / Feed", "w": 1080, "h": 1080, "ratio": 1},
    "1080x1350": {"label": "Facebook / Threads", "w": 1080, "h": 1350, "ratio": 4 / 5},
    "1920x1080": {"label": "YouTube / Landscape", "w": 1920, "h": 1080, "ratio": 16 / 9},
    "1170x2532": {"label": "iPhone 14/15 (HP)", "w": 1170, "h": 2532, "ratio": 2532 / 1170},
    "1080x2340": {"label": "Android / HP umum", "w": 1080, "h": 2340, "ratio": 2340 / 1080},
}

VOICES = {"male": "Suara Pria", "female": "Suara Wanita"}

DEFAULT_SETTINGS = {
    "api_key_wav2lip": "",
    "api_key_openai": "",
    "api_key_elevenlabs": "",
    "api_key_custom": "",
    "api_key_mistral": "",
    "api_key_huggingface": "",
    "api_key_video": "",
    "api_key_sync": "",
    "render_provider": "auto",
    "api_endpoint": "https://manavisrani07-gradio-lipsync-wav2lip.hf.space",
    "render_model": "kuning233/wav2lip-hf",
    "elevenlabs_voice_id": "",
    "chat_provider": "offline",
    "chat_endpoint": "https://api.mistral.ai/v1",
    "chat_model": "mistral-small-latest",
    "fallback_on_error": True,
    "auto_fallback": True,
    "keep_project": True,
    "retry_attempts": 2,
}


SESSIONS_FILE = PROJECTS_DIR / "_sessions.json"


def _load_sessions():
    try:
        if SESSIONS_FILE.exists():
            data = json.loads(SESSIONS_FILE.read_text())
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def _save_sessions(sessions):
    tmp = SESSIONS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(sessions, indent=2))
    tmp.replace(SESSIONS_FILE)


def _load_settings(token=None):
    """Setting per sesi (token) kalau ada, fallback ke setting bersama."""
    if token:
        s = _load_sessions().get(token)
        if isinstance(s, dict):
            return {**DEFAULT_SETTINGS, **s}
    p = PROJECTS_DIR / "_settings.json"
    if p.exists():
        try:
            return {**DEFAULT_SETTINGS, **json.loads(p.read_text())}
        except Exception:
            return dict(DEFAULT_SETTINGS)
    return dict(DEFAULT_SETTINGS)


def save_settings(s, token=None):
    merged = {**DEFAULT_SETTINGS, **s}
    if token:
        sessions = _load_sessions()
        sessions[token] = merged
        _save_sessions(sessions)
        return
    p = PROJECTS_DIR / "_settings.json"
    p.write_text(json.dumps(merged, indent=2))


def get_api_key(settings=None):
    s = settings or _load_settings()
    return s.get("api_key") or os.getenv("HUGGINGFACE_TOKEN") or ""


def _run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, **kw)


def ensure_ffmpeg():
    try:
        _run(["ffmpeg", "-version"])
        return True
    except Exception:
        return False


def uuid4():
    return uuid.uuid4().hex[:12]


def tts_to_wav(text, voice="female", out_path=None):
    """Gunakan flite (via ffmpeg) sebagai TTS offline; pitch diatur gender."""
    out_path = out_path or str(OUTPUT_DIR / f"_tts_{uuid4()}.wav")
    safe_text = (text or "Video AI").replace("'", "").replace("\n", " ")[:500]
    rate = 1.15 if voice == "female" else 0.92
    cmd = ["ffmpeg", "-y", "-f", "lavfi", "-i",
           f"flite=text='{safe_text}':voice=slt",
           "-af", f"asetrate=24000*{rate},aresample=24000",
           "-ar", "24000", "-ac", "1", out_path]
    try:
        _run(cmd)
        return out_path
    except Exception:
        _run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=220:duration=2",
              "-ar", "24000", "-ac", "1", out_path])
        return out_path


def generate_fallback_video(text, audio_path=None, w=1080, h=1920, out_path=None,
                           image_path=None, duration_sec=None, color=(80, 140, 220)):
    """Fallback offline: animasi teks/zoom tanpa model AI. Jangan pesan error."""
    out_path = out_path or str(OUTPUT_DIR / f"fallback_{uuid4()}.mp4")
    dur = duration_sec or 5
    txt_path = str(OUTPUT_DIR / f"_text_{uuid4()}.txt")
    Path(txt_path).write_text((text or "Video AI")[:500])

    size = f"{w}x{h}"
    safe_text = (text or "Video AI").replace(":", "").replace("\n", " ")[:300]
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    draw = (f"drawtext=fontfile={font}:text='{safe_text}':"
            f"fontsize=56:fontcolor=white:box=1:boxcolor=black@0.4:x=(w-text_w)/2:y=h-120")
    color_hex = "#%02X%02X%02X" % tuple(int(c) for c in color)

    if image_path and os.path.exists(image_path):
        filter_complex = (
            f"[0:v]scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2[scaled];"
            f"[scaled]zoompan=z='1+0.0015*on':d={int(dur*30)}:s={size}:fps=30,{draw},format=yuv420p[v]"
        )
        if audio_path and os.path.exists(audio_path):
            cmd = ["ffmpeg", "-y", "-loop", "1", "-i", image_path, "-i", audio_path,
                   "-filter_complex",
                   f"[0:v]scale={w}:{h}:force_original_aspect_ratio=decrease,"
                   f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2[scaled];"
                   f"[scaled]zoompan=z='1+0.0015*on':d={int(dur*30)}:s={size}:fps=30,{draw},format=yuv420p[v]",
                   "-map", "[v]", "-map", "1:a", "-shortest", "-c:v", "libx264",
                   "-preset", "veryfast", "-c:a", "aac", out_path]
        else:
            cmd = ["ffmpeg", "-y", "-loop", "1", "-i", image_path,
                   "-filter_complex",
                   f"[0:v]scale={w}:{h}:force_original_aspect_ratio=decrease,"
                   f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2[scaled];"
                   f"[scaled]zoompan=z='1+0.0015*on':d={int(dur*30)}:s={size}:fps=30,{draw},format=yuv420p[v]",
                   "-map", "[v]", "-t", str(dur), "-c:v", "libx264",
                   "-preset", "veryfast", out_path]
    else:
        cmd = ["ffmpeg", "-y", "-f", "lavfi", "-i",
               f"color={color_hex}:size={size}:rate=30:duration={dur}",
               "-vf", f"{draw},format=yuv420p",
               "-c:v", "libx264", "-preset", "veryfast", out_path]

    try:
        _run(cmd, check=True)
        return out_path, True
    except Exception:
        try:
            _run(["ffmpeg", "-y", "-f", "lavfi", "-i",
                  f"color={color_hex}:size={size}:rate=30:duration={dur}",
                  "-vf", f"drawtext=fontfile={font}:text='{(text or 'Video AI')[:80].replace(chr(10), ' ')}':"
                  f"fontsize=40:fontcolor=white:x=(w-text_w)/2:y=h/2,format=yuv420p",
                  "-c:v", "libx264", "-preset", "veryfast", out_path])
            return out_path, True
        except Exception:
            return out_path, False


def _postprocess(src, dst, w, h, crf=23):
    """Resize/fit video ke dimensi target, preserve audio."""
    try:
        _run(["ffmpeg", "-y", "-i", src, "-vf",
              f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
              f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2",
              "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
              "-c:a", "aac", "-b:a", "192k", "-shortest", dst], check=True)
        return True
    except Exception:
        shutil.copy(src, dst)
        return False


def _extract_video_url(data):
    if not isinstance(data, list) or not data:
        return None, None
    first = data[0]
    if isinstance(first, str):
        return first, None
    if isinstance(first, dict):
        vid = first.get("video") or first.get("output") or {}
        if isinstance(vid, str):
            return vid, None
        if isinstance(vid, dict):
            return vid.get("url"), vid.get("path")
    return None, None


def _download_video(url, path, base_url, out_path, timeout=120):
    candidates = [url] if url else []
    if path:
        candidates += [f"{base_url}/file={path}", f"{base_url}/gradio_api/file={path}",
                       f"{base_url}/ca/file={path}"]
    last = "tidak ada tautan hasil"
    for u in candidates:
        if not u:
            continue
        try:
            r = requests.get(u, timeout=timeout, stream=True)
            ctype = (r.headers.get("content-type") or "").lower()
            if r.status_code == 200 and ("video" in ctype or len(r.content) > 1024):
                out_path.parent.mkdir(parents=True, exist_ok=True)
                with open(out_path, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        if chunk:
                            f.write(chunk)
                if out_path.exists() and out_path.stat().st_size > 1024:
                    return True, str(out_path)
                last = "hasil kosong"
            else:
                last = f"HTTP {r.status_code}"
        except Exception as e:
            last = str(e)
    return False, last


def call_space_api(image_path, audio_path, out_path=None, timeout=240):
    """Panggil Space wav2lip, unduh hasilnya, dan kembalikan path file video."""
    base_url = "https://manavisrani07-gradio-lipsync-wav2lip.hf.space"
    out_path = out_path or str(OUTPUT_DIR / f"_space_{uuid4()}.mp4")
    try:
        with open(audio_path, "rb") as a, open(image_path, "rb") as i:
            r1 = requests.post(f"{base_url}/upload", files={"files": i}, timeout=60)
            r2 = requests.post(f"{base_url}/upload", files={"files": a}, timeout=60)
        img_path = r1.json()[0]
        wav_path = r2.json()[0]

        payload = {"data": [
            {"path": img_path},
            {"path": wav_path},
            "wav2lip", 0, 10, 0, 0, 1
        ]}
        r3 = requests.post(f"{base_url}/call/generate", json=payload, timeout=30)
        event_id = r3.json()["event_id"]

        deadline = time.time() + timeout
        last = "Space belum selesai"
        while time.time() < deadline:
            time.sleep(2)
            r4 = requests.get(f"{base_url}/call/generate/{event_id}", timeout=30)
            if "complete" in r4.text:
                lines = [l for l in r4.text.splitlines() if l.startswith("data:")]
                if not lines:
                    return False, "Space tidak mengembalikan data hasil"
                try:
                    data = json.loads(lines[-1].replace("data:", "").strip())
                except Exception:
                    return False, "Data hasil Space tidak bisa dibaca"
                url, path = _extract_video_url(data)
                ok, res = _download_video(url, path, base_url, Path(out_path))
                if ok:
                    return True, str(out_path)
                last = res
                return False, f"File hasil Space tidak bisa diunduh: {res}"
            if "error" in r4.text.lower():
                last = "Space melaporkan galat"
        return False, last
    except Exception as e:
        return False, str(e)


def syncso_generate(image_path, audio_path, out_path=None, model="sync-3", timeout=600, key=None):
    """Lip-sync lewat API sync.so (sync-3 support gambar tetap). Return (ok, path/alasan)."""
    key = key or os.getenv("SYNC_SO_API_KEY") or ""
    if not key:
        return False, "Sync.so belum punya API key"
    out_path = out_path or str(OUTPUT_DIR / f"_syncso_{uuid4()}.mp4")
    try:
        with open(image_path, "rb") as img, open(audio_path, "rb") as aud:
            files = {
                "image": (os.path.basename(image_path), img, "image/png"),
                "audio": (os.path.basename(audio_path), aud, "audio/wav"),
            }
            r = requests.post("https://api.sync.so/v2/generate", files=files,
                              data={"model": model}, headers={"x-api-key": key}, timeout=60)
        if r.status_code not in (200, 201):
            return False, f"Sync.so HTTP {r.status_code}: {r.text[:300]}"
        job = r.json()
        jid = job.get("id")
        if not jid:
            return False, "Respons Sync.so tanpa id"

        deadline = time.time() + timeout
        last = "Sync.so belum selesai"
        while time.time() < deadline:
            time.sleep(5)
            rr = requests.get(f"https://api.sync.so/v2/generate/{jid}",
                             headers={"x-api-key": key}, timeout=30)
            if rr.status_code != 200:
                last = f"Status Sync.so HTTP {rr.status_code}"
                continue
            d = rr.json()
            status = (d.get("status") or "").upper()
            if status == "COMPLETED":
                url = d.get("outputUrl") or d.get("output_url")
                if not url:
                    return False, "Sync.so selesai tanpa outputUrl"
                ok, res = _download_video(url, None, "", Path(out_path), timeout=120)
                if ok:
                    return True, str(out_path)
                return False, f"Gagal mengunduh hasil Sync.so: {res}"
            if status in ("FAILED", "REJECTED", "NO_OP"):
                return False, f"Sync.so {status}: {d.get('error') or d.get('errorCode') or 'tanpa detail'}"
            last = f"status {status}"
        return False, last
    except Exception as e:
        return False, str(e)


def generate(project_id, text="", image_path=None, audio_path=None, voice="female",
            preset="1080x1920", duration_sec=None, quality="720p", retries=None,
            on_progress=None, history_cb=None, custom_w=None, custom_h=None,
            settings=None):
    """Generate video AI dengan fallback bertahap. Return dict hasil."""
    s = settings or _load_settings()
    retries = retries if retries is not None else int(s.get("retry_attempts", 2))
    if preset == "custom" and custom_w and custom_h:
        cfg = {"w": int(custom_w), "h": int(custom_h)}
    else:
        cfg = PRESETS.get(preset, PRESETS["1080x1920"])
    w, h = cfg["w"], cfg["h"]
    project_dir = PROJECTS_DIR / project_id
    project_dir.mkdir(exist_ok=True)

    audio_path = audio_path or tts_to_wav(text or "Video AI", voice)

    log = []

    def note(msg):
        log.append(msg)
        if on_progress:
            on_progress(msg)

    result_video, result_err = None, None
    if image_path:
        provider = (s.get("render_provider") or "auto").strip().lower()
        if provider in ("auto", "sync"):
            key = s.get("api_key_sync") or os.getenv("SYNC_SO_API_KEY") or ""
            if key:
                note("Menghubungi Sync.so untuk lip-sync...")
                ok, info = syncso_generate(image_path, audio_path, project_dir / "_syncso_output.mp4",
                                          key=s.get("api_key_sync") or os.getenv("SYNC_SO_API_KEY") or "")
                if ok:
                    result_video = info
                    note("Lip-sync selesai di Sync.so; hasil video dipakai.")
                else:
                    result_err = info
                    note(f"Sync.so belum mengembalikan file yang bisa dipakai: {info}")
            else:
                note("Sync.so belum ada API key; lanjut ke Space.")
        if result_video is None and provider in ("auto", "space"):
            note("Menghubungi model AI (Space)...")
            ok, info = call_space_api(image_path, audio_path, project_dir / "_space_output.mp4")
            if ok:
                result_video = info
                note("Lip-sync selesai di Space; hasil video dipakai.")
            else:
                result_err = info
                note(f"Space belum mengembalikan file yang bisa dipakai: {info}")
        if result_video is None and provider == "sync" and not s.get("auto_fallback", True):
            return {"ok": False, "error": result_err or "Gagal generate", "log": log}
    else:
        note("Tidak ada gambar input — model wajah tidak dapat dipakai, pakai animasi.")

    if result_video is None:
        if s.get("auto_fallback", True):
            reason = result_err or "tidak ada gambar input"
            note(f"Menggunakan fallback offline (animasi teks). Alasan: {reason}.")
            fallback_path, ok = generate_fallback_video(
                text or "Video AI",
                audio_path if audio_path and os.path.exists(audio_path) else None,
                w, h, project_dir / "_fallback.mp4",
                image_path=image_path, duration_sec=duration_sec)
            if ok:
                result_video = fallback_path
                note("Fallback berhasil: video animasi teks dibuat.")
            else:
                note("Fallback juga gagal.")
        else:
            return {"ok": False, "error": result_err or "Gagal generate", "log": log}

    note(f"Menyesuaikan ke ukuran {w}x{h} ...")
    out_name = f"video_{uuid4()}.mp4"
    out_path = OUTPUT_DIR / out_name
    _postprocess(str(result_video), str(out_path), w, h)

    note("Video selesai.")
    return {
        "ok": True,
        "video_path": str(out_path),
        "output_name": out_name,
        "width": w,
        "height": h,
        "preset": preset,
        "voice": voice,
        "log": log,
        "source": {"image": image_path, "audio": audio_path, "text": (text or "")[:500]},
        "error": None,
    }