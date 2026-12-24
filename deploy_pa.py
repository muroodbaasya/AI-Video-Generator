#!/usr/bin/env python3
"""Kirim file project ke PythonAnywhere (akun syafiidata1) lalu reload web app.

Token dibaca dari .env lokal (PYTHONANYWHERE_API_TOKEN), tidak disimpan di sini.
Pemakaian:  ./deploy_pa.py            (upload + reload)
            ./deploy_pa.py --no-reload (upload saja)
"""
import os
import secrets
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
USER = "syafiidata1"
REMOTE = f"/home/{USER}/coba-claude"

# File yang perlu ikut ter-upload (relatif terhadap ROOT)
FILES = [
    "api/__init__.py",
    "api/core.py",
    "api/app.py",
    "app.py",
    "templates/index.html",
    "static/app.js",
    "static/style.css",
    "requirements.txt",
    ".env.pa",
]

WSGI_PATH = f"/var/www/{USER}_pythonanywhere_com_wsgi.py"


def token():
    env = ROOT / ".env"
    for line in env.read_text().splitlines():
        if line.startswith("PYTHONANYWHERE_API_TOKEN="):
            return line.split("=", 1)[1].strip()
    sys.exit("PYTHONANYWHERE_API_TOKEN tidak ada di .env")


def main():
    tok = token()
    h = {"Authorization": f"Token {tok}"}
    base = f"https://www.pythonanywhere.com/api/v0/user/{USER}"

    # Buat .env.pa dari .env lokal: token HF, key Sync.so (opsional), dan secret Flask
    src_env = (ROOT / ".env").read_text()
    hf = ""
    sync_key = ""
    for line in src_env.splitlines():
        if line.startswith("HUGGINGFACE_TOKEN="):
            hf = line.split("=", 1)[1].strip()
        if line.startswith("SYNC_SO_API_KEY="):
            sync_key = line.split("=", 1)[1].strip()
    secret = os.environ.get("FLASK_SECRET_PA") or secrets.token_urlsafe(32)
    lines = [f"HUGGINGFACE_TOKEN={hf}"]
    if sync_key:
        lines.append(f"SYNC_SO_API_KEY={sync_key}")
    lines.append(f"FLASK_SECRET={secret}")
    (ROOT / ".env.pa").write_text("\n".join(lines) + "\n")
    print("  ok .env.pa (HUGGINGFACE_TOKEN" + (", SYNC_SO_API_KEY" if sync_key else "") + " + FLASK_SECRET)")

    for rel in FILES:
        src = ROOT / rel
        if not src.exists():
            print(f"  skip (tidak ada) {rel}")
            continue
        url = f"{base}/files/path{REMOTE}/{rel}"
        with src.open("rb") as fh:
            r = requests.post(url, headers=h, files={"content": fh}, timeout=60)
        if r.status_code >= 300:
            print(f"  GAGAL {rel}: {r.status_code} {r.text[:200]}")
            sys.exit(1)
        print(f"  ok {rel}")

    if "--no-reload" not in sys.argv:
        r = requests.post(f"{base}/webapps/{USER}.pythonanywhere.com/reload/", headers=h, timeout=60)
        print(f"reload: HTTP {r.status_code} {r.text[:200]}")
        if r.status_code >= 300:
            sys.exit(1)
        print("Selesai. Cek https://syafiidata1.pythonanywhere.com/")


if __name__ == "__main__":
    main()