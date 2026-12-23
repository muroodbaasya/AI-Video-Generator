# Deploy di Cloudflare Pages (syafiivideo-ai.pages.dev)

Aplikasi tetap berjalan di PythonAnywhere (`syafiidata1.pythonanywhere.com`).
Pages hanya menyajikan frontend statis dan meneruskan permintaan `/api/*`
serta `/video/*` ke PythonAnywhere lewat fungsi di folder `functions/`.

## Struktur deploy

- `dist/index.html` — salinan `templates/index.html` tanpa placeholder Jinja
- `dist/static/app.js`, `dist/static/style.css` — frontend
- `dist/functions/api/[[path]].js` — proxy `/api/*` ke PythonAnywhere
- `dist/functions/video/[[path]].js` — proxy `/video/*` ke PythonAnywhere

Kredensial password proteksi PythonAnywhere disimpan di fungsi yang terdeploy
(default `PA_USER`/`PA_PASS` dari environment), bukan di repo. Folder `functions/`
dan `dist/` sengaja tidak ikut di-commit.

## Cara deploy ulang

```bash
# 1. buat dist dari template + static
python3 - <<'PY'
from pathlib import Path
import shutil
t = Path("templates/index.html").read_text()
t = t.replace("{{ url_for('static', filename='style.css') }}", "/static/style.css")
t = t.replace("{{ url_for('static', filename='app.js') }}", "/static/app.js")
Path("dist/index.html").write_text(t)
shutil.copy("static/app.js", "dist/static/app.js")
shutil.copy("static/style.css", "dist/static/style.css")
PY

# 2. deploy (butuh login Cloudflare atau CLOUDFLARE_API_TOKEN + CLOUDFLARE_ACCOUNT_ID)
npx wrangler@3 pages deploy dist --project-name=syafiivideo-ai --branch=main --commit-dirty=true
```

Catatan: fungsi `functions/` harus ada di root proyek (bukan hanya di `dist/`)
supaya ikut dibundle saat deploy. Isi `functions/api/[[path]].js` dan
`functions/video/[[path]].js` sama dengan versi di `dist/functions/`.

## Keterbatasan

Fungsi Pages punya batas waktu permintaan. Pembuatan video tanpa gambar (animasi
teks) selesai beberapa detik dan sudah teruji. Pembuatan dengan gambar wajah
(wav2lip) bisa lebih lama dan berisiko melewati batas waktu itu; kalau begitu,
perlu diubah jadi proses async (kerja di latar, lalu dipoll) di PythonAnywhere.