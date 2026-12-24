import os
import json
import uuid
import base64
import shutil
import threading
from datetime import datetime, timedelta
from pathlib import Path
import requests
from flask import Flask, request, jsonify, send_file, session, redirect, url_for, render_template
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

from api import core as video_core

load_dotenv()

BASE = Path(__file__).parent.parent
UPLOAD_DIR = BASE / "uploads"
OUTPUT_DIR = BASE / "outputs"
ASSETS_DIR = BASE / "assets"
PROJECTS_DIR = BASE / "projects"
SCHEDULER_FILE = PROJECTS_DIR / "_scheduler.json"

for d in (UPLOAD_DIR, OUTPUT_DIR, ASSETS_DIR, PROJECTS_DIR):
    d.mkdir(exist_ok=True)

app = Flask(__name__, static_folder=str(BASE / "static"), template_folder=str(BASE / "templates"))
app.secret_key = os.getenv("FLASK_SECRET", "video-ai-virtual-2026-super-secret")

SCHEDULER_THREAD = None
_scheduler_lock = threading.Lock()

REQUIREMENTS_NOTE = "input_media_optional"


# ---------- Util ----------
def now_iso():
    return datetime.now().isoformat()


def load_json(path, default):
    try:
        if Path(path).exists():
            return json.loads(Path(path).read_text())
    except Exception:
        pass
    return default


def save_json(path, data):
    try:
        Path(path).write_text(json.dumps(data, indent=2, default=str))
    except Exception:
        pass


def safe_uid():
    return uuid.uuid4().hex[:12]


def get_projects():
    p = PROJECTS_DIR / "projects.json"
    data = load_json(p, [])
    return data


def save_projects(projects):
    save_json(PROJECTS_DIR / "projects.json", projects)


def get_project(pid):
    projects = get_projects()
    for p in projects:
        if p.get("id") == pid:
            return p
    return None


def save_project(p):
    projects = get_projects()
    for i, x in enumerate(projects):
        if x.get("id") == p.get("id"):
            projects[i] = p
            save_projects(projects)
            return p
    projects.append(p)
    save_projects(projects)
    return p


def get_scheduler():
    return load_json(SCHEDULER_FILE, [])


def save_scheduler(items):
    save_json(SCHEDULER_FILE, items)


def settings(token=None):
    return video_core._load_settings(token)


def set_settings(s, token=None):
    current = video_core._load_settings(token)
    merged = dict(current)
    for k, v in s.items():
        if k.startswith("api_key_") and not str(v).strip():
            continue
        merged[k] = v
    video_core.save_settings(merged, token)


def _session_token():
    return (request.headers.get("X-Session-Token") or "").strip() or None


def public_settings(token=None):
    """Kirim pengaturan tanpa menampilkan nilai key."""
    s = settings(token)
    out = {k: v for k, v in s.items() if not k.startswith("api_key_")}
    for k in KEY_FIELDS:
        out["has_" + k] = bool(s.get(k))
    out["session"] = bool(token)
    return out


KEY_FIELDS = [
    "api_key_wav2lip",
    "api_key_openai",
    "api_key_elevenlabs",
    "api_key_custom",
    "api_key_mistral",
    "api_key_huggingface",
    "api_key_video",
    "api_key_sync",
]


def _safe_text(value, limit=300):
    text = str(value or "").replace("\n", " ")[:limit]
    return text


def _redact(text, key):
    if not key:
        return _safe_text(text)
    return _safe_text(str(text).replace(key, "[redacted]"))


def _chat_result(ok, message):
    return jsonify({"ok": bool(ok), "message": message})


def _finish_project_generation(project_id, result):
    proj = get_project(project_id) or {"id": project_id, "created": now_iso()}
    proj["status"] = "done" if result.get("ok") else "error"
    proj["output"] = result.get("output_name")
    proj["log"] = result.get("log", [])
    proj["error"] = result.get("error")
    proj["last_run"] = now_iso()
    save_project(proj)
    _update_scheduler_run(pid=project_id, ok=result.get("ok"))


def _update_scheduler_run(pid, ok):
    jobs = get_scheduler()
    for j in jobs:
        if j.get("project_id") == pid:
            j["last_status"] = "done" if ok else "failed"
            j["last_run"] = now_iso()
            save_scheduler(jobs)


# ---------- Scheduler ----------
def run_job(job):
    pid = job.get("project_id")
    proj = get_project(pid)
    if not proj:
        return
    settings_dict = job.get("settings") or {}
    text = settings_dict.get("text") or ""
    voice = settings_dict.get("voice", "female")
    preset = settings_dict.get("preset", "1080x1920")
    duration = settings_dict.get("duration_sec") or None
    session = job.get("session")
    try:
        res = video_core.generate(pid, text=text, image_path=settings_dict.get("image_path"),
                                audio_path=settings_dict.get("audio_path"), voice=voice,
                                preset=preset, duration_sec=duration,
                                settings=video_core._load_settings(session) if session else None)
        _finish_project_generation(pid, res)
    except Exception as e:
        _finish_project_generation(pid, {"ok": False, "error": str(e), "log": [str(e)]})


def scheduler_loop():
    while True:
        try:
            jobs = get_scheduler()
            now = datetime.now()
            for job in jobs:
                if job.get("enabled", True) is False:
                    continue
                schedule = job.get("schedule", {})  # {"cron": "0 9 * * *", "at": "2026-12-22T09:00:00"}
                last = job.get("last_run")
                if job.get("type") == "once":
                    if last is None:
                        run_job(job)
                        job["last_run"] = now_iso()
                        job["enabled"] = False
                        save_scheduler(get_scheduler())
                else:
                    cron = schedule.get("cron")
                    if cron:
                        # Sederhana: cron minute/hour/day/month/dow
                        parts = cron.split()
                        if len(parts) == 5:
                            minute, hour, dom, month, dow = parts
                            if (minute == "*" or now.minute == int(minute)) and \
                               (hour == "*" or now.hour == int(hour)) and \
                               (dom == "*" or now.day == int(dom)) and \
                               (month == "*" or now.month == int(month)) and \
                               (dow == "*" or now.weekday() == int(dow)):
                                if last is None or now.strftime("%Y-%m-%d %H") > str(last)[:13]:
                                    run_job(job)
                                    job["last_run"] = now_iso()
                                    save_scheduler(get_scheduler())
                    at = schedule.get("at")
                    if at:
                        if last is None or at > str(last or ""):
                            run_job(job)
                            job["last_run"] = now_iso()
                            job["enabled"] = False
                            save_scheduler(get_scheduler())
        except Exception as e:
            print("scheduler error:", e)
        import time
        time.sleep(30)


def start_scheduler():
    global SCHEDULER_THREAD
    if SCHEDULER_THREAD is None or not SCHEDULER_THREAD.is_alive():
        SCHEDULER_THREAD = threading.Thread(target=scheduler_loop, daemon=True)
        SCHEDULER_THREAD.start()


# ---------- Routes ----------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/settings", methods=["GET"])
def api_settings_get():
    return jsonify(public_settings(_session_token()))


@app.route("/api/settings", methods=["POST"])
def api_settings_save():
    data = request.get_json(force=True, silent=True) or {}
    token = _session_token()
    set_settings(data, token)
    return jsonify({"ok": True, "settings": public_settings(token)})


@app.route("/api/settings/test", methods=["POST"])
def api_settings_test():
    data = request.get_json(force=True, silent=True) or {}
    provider = (data.get("provider") or "").strip().lower()
    s = settings(_session_token())
    key = (data.get("key") or "").strip()
    endpoint = (data.get("endpoint") or "").strip()
    model = (data.get("model") or "").strip()

    saved_key = {
        "mistral": "api_key_mistral",
        "openai": "api_key_openai",
        "huggingface": "api_key_huggingface",
        "elevenlabs": "api_key_elevenlabs",
        "wav2lip": "api_key_wav2lip",
        "custom": "api_key_custom",
        "sync": "api_key_sync",
        "video": "api_key_video",
    }.get(provider)
    if not key and saved_key:
        key = s.get(saved_key) or ""
    if provider == "sync" and not key:
        key = os.getenv("SYNC_SO_API_KEY") or ""

    def fail(message):
        return _chat_result(False, message)

    if not key and provider not in ("wav2lip", "video"):
        return fail("API Key kosong. Masukkan key atau simpan dulu di Settings.")

    try:
        if provider == "mistral":
            url = (endpoint or s.get("chat_endpoint") or "https://api.mistral.ai/v1").rstrip("/") + "/chat/completions"
            model = model or s.get("chat_model") or "mistral-small-latest"
            r = requests.post(url, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                              json={"model": model, "messages": [{"role": "user", "content": "ping"}],
                                    "max_tokens": 1}, timeout=25)
            if r.status_code == 200:
                return _chat_result(True, "Kunci Mistral terbaca dan chat berhasil.")
            return fail(f"Mistral menolak permintaan (HTTP {r.status_code}): {_redact(r.text, key)}")

        if provider == "openai":
            base = (endpoint or "https://api.openai.com/v1").rstrip("/")
            r = requests.get(base + "/models", headers={"Authorization": f"Bearer {key}"}, timeout=20)
            if r.status_code == 200:
                return _chat_result(True, "Kunci OpenAI terbaca dan endpoint model terjangkau.")
            return fail(f"OpenAI menolak permintaan (HTTP {r.status_code}): {_redact(r.text, key)}")

        if provider == "huggingface":
            r = requests.get("https://huggingface.co/api/whoami-v2",
                             headers={"Authorization": f"Bearer {key}"}, timeout=20)
            if r.status_code == 200:
                return _chat_result(True, "Token Hugging Face terbaca.")
            return fail(f"Hugging Face menolak token (HTTP {r.status_code}): {_redact(r.text, key)}")

        if provider == "elevenlabs":
            r = requests.get("https://api.elevenlabs.io/v1/user",
                             headers={"xi-api-key": key}, timeout=20)
            if r.status_code == 200:
                return _chat_result(True, "Kunci ElevenLabs terbaca.")
            return fail(f"ElevenLabs menolak kunci (HTTP {r.status_code}): {_redact(r.text, key)}")

        if provider == "wav2lip":
            url = endpoint or s.get("api_endpoint") or "https://manavisrani07-gradio-lipsync-wav2lip.hf.space"
            r = requests.get(url, timeout=20)
            if r.status_code < 500:
                return _chat_result(True, "Endpoint Space/Wav2Lip dapat diakses.")
            return fail(f"Space/Wav2Lip merespons HTTP {r.status_code}.")

        if provider == "custom":
            url = (endpoint or s.get("chat_endpoint") or "https://api.openai.com/v1").rstrip("/") + "/chat/completions"
            model = model or s.get("chat_model") or "gpt-4o-mini"
            r = requests.post(url, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                              json={"model": model, "messages": [{"role": "user", "content": "ping"}],
                                    "max_tokens": 1}, timeout=25)
            if r.status_code == 200:
                return _chat_result(True, "Kunci Custom dan endpoint chat terbaca.")
            return fail(f"Custom chat menolak permintaan (HTTP {r.status_code}): {_redact(r.text, key)}")

        if provider == "video":
            url = endpoint or s.get("api_endpoint") or "https://manavisrani07-gradio-lipsync-wav2lip.hf.space"
            r = requests.get(url, headers={"Authorization": f"Bearer {key}"}, timeout=20)
            if r.status_code == 200:
                return _chat_result(True, "Endpoint video dapat diakses.")
            if r.status_code in (401, 403):
                return fail(f"Endpoint video menolak key (HTTP {r.status_code}); cek kunci/akses provider.")
            return fail(f"Endpoint video merespons HTTP {r.status_code}.")

        if provider == "sync":
            r = requests.get("https://api.sync.so/v2/models",
                             headers={"x-api-key": key}, timeout=20)
            if r.status_code == 200:
                return _chat_result(True, "Kunci Sync.so terbaca dan model tersedia.")
            return fail(f"Sync.so menolak kunci (HTTP {r.status_code}).")

        return fail("Provider tidak dikenal. Pilih Mistral, OpenAI, Hugging Face, ElevenLabs, Wav2Lip, Custom, Video, atau Sync.so.")
    except Exception as e:
        return fail("Uji gagal: " + _redact(str(e), key))


@app.route("/api/presets")
def api_presets():
    return jsonify(video_core.PRESETS)


@app.route("/api/voices")
def api_voices():
    return jsonify(video_core.VOICES)


# ---------- Projects ----------
@app.route("/api/projects", methods=["GET"])
def api_projects_list():
    return jsonify(get_projects())


@app.route("/api/projects", methods=["POST"])
def api_projects_create():
    data = request.get_json(force=True, silent=True) or {}
    name = data.get("name") or "Proyek Tanpa Nama"
    proj = {
        "id": safe_uid(),
        "name": name,
        "status": "idle",
        "created": now_iso(),
        "last_run": None,
        "log": [],
        "output": None,
        "error": None,
    }
    save_project(proj)
    return jsonify({"ok": True, "project": proj})


@app.route("/api/projects/<pid>", methods=["GET"])
def api_projects_get(pid):
    p = get_project(pid)
    if not p:
        return jsonify({"ok": False, "error": "Proyek tidak ditemukan"}), 404
    # Pastikan file output ada
    if p.get("output"):
        op = OUTPUT_DIR / p["output"]
        if not op.exists():
            p["output"] = None
            save_project(p)
    return jsonify({"ok": True, "project": p})


@app.route("/api/projects/<pid>/generate", methods=["POST"])
def api_generate(pid):
    proj = get_project(pid)
    if not proj:
        return jsonify({"ok": False, "error": "Proyek tidak ditemukan"}), 404

    data = request.get_json(force=True, silent=True) or {}

    # Load saved inputs from multipart upload if any
    input_file = PROJECTS_DIR / f"_{pid}_inputs.json"
    saved_inputs = load_json(input_file, {})

    text = data.get("text") or saved_inputs.get("text") or ""
    voice = data.get("voice") or saved_inputs.get("voice") or "female"
    preset = data.get("preset") or saved_inputs.get("preset") or "1080x1920"
    duration = data.get("duration_sec") or saved_inputs.get("duration_sec") or None
    quality = data.get("quality", "720p")
    custom_w = data.get("custom_w")
    custom_h = data.get("custom_h")

    image_path = saved_inputs.get("image_path")
    if data.get("image_base64"):
        try:
            raw = base64.b64decode(data.get("image_base64"))
            name = f"img_{safe_uid()}.png"
            p = UPLOAD_DIR / name
            p.write_bytes(raw)
            image_path = str(p.resolve())
        except Exception as e:
            return jsonify({"ok": False, "error": f"Gambar invalid: {e}"}), 400

    audio_path = saved_inputs.get("audio_path")
    if data.get("audio_base64"):
        try:
            raw = base64.b64decode(data.get("audio_base64"))
            name = f"aud_{safe_uid()}.wav"
            p = UPLOAD_DIR / name
            p.write_bytes(raw)
            audio_path = str(p.resolve())
        except Exception as e:
            return jsonify({"ok": False, "error": f"Audio invalid: {e}"}), 400

    # Sesuaikan file yang diupload ke nama yang diharapkan oleh core (absolut)
    def _abs(p):
        return str(Path(p).resolve()) if p else None

    gen_settings = video_core._load_settings(_session_token()) if _session_token() else None
    try:
        result = video_core.generate(
            pid,
            text=text,
            image_path=_abs(image_path),
            audio_path=_abs(audio_path),
            voice=voice,
            preset=preset,
            duration_sec=duration,
            quality=quality,
            custom_w=custom_w,
            custom_h=custom_h,
            settings=gen_settings,
            on_progress=lambda m: print(f"[{pid}] {m}"),
        )
    except Exception as e:
        result = {"ok": False, "error": str(e), "log": [str(e)]}

    _finish_project_generation(pid, result)
    # Hapus input file setelah berhasil/gagal agar tidak nyangkut di run berikutnya
    if input_file.exists():
        try: input_file.unlink()
        except: pass
    if not result.get("ok"):
        return jsonify(result), 500
    return jsonify({"ok": True, "output_name": result["output_name"],
                    "video_url": url_for("serve_video", filename=result["output_name"])})


@app.route("/api/projects/<pid>/regenerate", methods=["POST"])
def api_regenerate(pid):
    return api_generate(pid)


@app.route("/api/projects/<pid>/inputs", methods=["POST"])
def api_upload_inputs(pid):
    """Terima image/audio/brief text via multipart untuk dipakai generate."""
    if not get_project(pid):
        return jsonify({"ok": False, "error": "Proyek tidak ditemukan"}), 404
    files_data = {}
    image_file = request.files.get("image")
    audio_file = request.files.get("audio")
    if image_file and image_file.filename:
        p = UPLOAD_DIR / f"img_{safe_uid()}.png"
        image_file.save(p)
        files_data["image_path"] = str(p.resolve())
    if audio_file and audio_file.filename:
        p = UPLOAD_DIR / f"aud_{safe_uid()}.wav"
        audio_file.save(p)
        files_data["audio_path"] = str(p.resolve())
    files_data["text"] = request.form.get("text", "")
    save_json(PROJECTS_DIR / f"_{pid}_inputs.json", files_data)
    return jsonify({"ok": True, "saved": list(files_data.keys())})


@app.route("/api/projects/<pid>/history")
def api_history(pid):
    p = get_project(pid)
    if not p:
        return jsonify({"ok": False, "error": "Proyek tidak ditemukan"}), 404
    return jsonify({"ok": True, "history": p.get("log", [])})


# ---------- Video ----------
@app.route("/video/<path:filename>")
def serve_video(filename):
    return send_file(OUTPUT_DIR / filename, mimetype="video/mp4")


@app.route("/api/download/<pid>")
def api_download(pid):
    p = get_project(pid)
    if not p or not p.get("output"):
        return jsonify({"ok": False, "error": "Output tidak tersedia"}), 404
    return send_file(OUTPUT_DIR / p["output"], as_attachment=True)


# ---------- Scheduler API ----------
@app.route("/api/scheduler", methods=["GET"])
def api_scheduler_get():
    return jsonify(get_scheduler())


@app.route("/api/scheduler", methods=["POST"])
def api_scheduler_post():
    data = request.get_json(force=True, silent=True) or {}
    jobs = get_scheduler()
    job = {
        "id": safe_uid(),
        "type": data.get("type", "cron"),
        "schedule": data.get("schedule", {"cron": "0 9 * * *"}),
        "project_id": data.get("project_id"),
        "settings": data.get("settings", {}),
        "enabled": data.get("enabled", True),
        "last_run": None,
        "last_status": None,
        "created": now_iso(),
        "session": _session_token(),
    }
    jobs.append(job)
    save_scheduler(jobs)
    start_scheduler()
    return jsonify({"ok": True, "job": job})


@app.route("/api/scheduler/<jid>/delete", methods=["DELETE"])
def api_scheduler_delete(jid):
    jobs = [j for j in get_scheduler() if j.get("id") != jid]
    save_scheduler(jobs)
    return jsonify({"ok": True})


@app.route("/api/scheduler/<jid>/run", methods=["POST"])
def api_scheduler_run(jid):
    jobs = get_scheduler()
    for j in jobs:
        if j.get("id") == jid:
            run_job(j)
            return jsonify({"ok": True, "status": j.get("last_status")})
    return jsonify({"ok": False, "error": "Job tidak ditemukan"}), 404


@app.route("/api/scheduler/<jid>/toggle", methods=["POST"])
def api_scheduler_toggle(jid):
    jobs = get_scheduler()
    for j in jobs:
        if j.get("id") == jid:
            j["enabled"] = not j.get("enabled", True)
            save_scheduler(jobs)
            return jsonify({"ok": True, "enabled": j["enabled"]})
    return jsonify({"ok": False, "error": "Job tidak ditemukan"}), 404


# ---------- Chat ----------
def _chat_with_llm(message, token=None):
    s = settings(token)
    provider = (s.get("chat_provider") or "offline").strip().lower()
    if provider not in ("mistral", "openai", "custom"):
        return None
    key_field = {
        "mistral": "api_key_mistral",
        "openai": "api_key_openai",
        "custom": "api_key_custom",
    }.get(provider)
    key = s.get(key_field) or ""
    if not key:
        return None
    endpoint = (s.get("chat_endpoint") or "https://api.mistral.ai/v1").rstrip("/")
    model = s.get("chat_model") or "mistral-small-latest"
    try:
        r = requests.post(endpoint + "/chat/completions",
                          headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                          json={"model": model, "messages": [{"role": "user", "content": message[:2000]}],
                                "max_tokens": 500}, timeout=30)
        if r.status_code == 200:
            data = r.json()
            content = data["choices"][0]["message"]["content"]
            return str(content)[:2000]
    except Exception:
        return None
    return None


@app.route("/api/chat", methods=["POST"])
def api_chat():
    """Chat: pakai LLM kalau provider/key tersedia, kalau tidak pakai saran preset."""
    data = request.get_json(force=True, silent=True) or {}
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"ok": False, "error": "Pesan kosong"})
    preset = "1080x1920"
    lowered = message.lower()
    if "tik tok" in lowered or "tiktok" in lowered:
        preset = "1080x1920"
    elif "instagram" in lowered or "ig" == lowered:
        preset = "1080x1080"
    elif "youtube" in lowered:
        preset = "1920x1080"
    elif "threads" in lowered or "facebook" in lowered:
        preset = "1080x1350"

    reply = _chat_with_llm(message, _session_token())
    if reply:
        return jsonify({"ok": True, "reply": reply, "preset": preset, "source": "llm"})

    presets_list = list(video_core.PRESETS.keys())
    return jsonify({
        "ok": True,
        "reply": (
            f"Siap! Saya sarankan preset **{preset}**. "
            f"Ukuran lain yang tersedia: {', '.join(presets_list)}. "
            "Kirim teks video (dan opsional gambar/audio) di tab Buat Video, atau beri tahu saya "
            "voice & durasi."
        ),
        "preset": preset,
        "suggestion": {"text": message[:200]},
        "source": "fallback",
    })


if __name__ == "__main__":
    start_scheduler()
    app.run(host="0.0.0.0", port=8085, debug=True)
