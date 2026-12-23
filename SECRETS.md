# Rahasia dan file konfigurasi

File-file ini tidak ikut commit. Tujuannya supaya jelas mana yang isinya,
mana yang dipakai, dan mana yang sengaja tidak dibagikan.

| File | Isi | Dipakai oleh | Ikut git? | Catatan |
|---|---|---|---|---|
| `.env` | Token HuggingFace, GitHub, Cloudflare, PythonAnywhere | Deploy manual, skrip `deploy_pa.py`, push git | Tidak (gitignore) | Permission 600 |
| `.env.pa` | `HUGGINGFACE_TOKEN` + `FLASK_SECRET` (acak) | `deploy_pa.py` saat mengupload ke PythonAnywhere | Tidak | Dibuat ulang otomatis tiap deploy; salinan lokal ini masih ada, salinan di server sudah dihapus |
| `.dev.vars` | Token Cloudflare untuk pengembangan lokal | wrangler/dev lokal | Tidak | Permission 600 |
| `wrangler.toml` | Nama project dan account Cloudflare | Deploy Cloudflare | Masih untracked | Bukan rahasia, tapi belum dikomitekan |

Catatan:

- Aplikasi saat runtime tidak membaca `.env.pa`; ia membaca `.env`. Jadi
  `.env.pa` lebih mirip file tempah yang di-upload ke server, bukan konfigurasi
  yang dipakai aplikasi.
- `deploy_pa.py` membuat `.env.pa` di setiap deploy (token HF dari `.env`
  plus `FLASK_SECRET` acak), jadi kalau dihapus, deploy berikutnya membuatkan
  lagi.
- Tidak ada file rahasia yang ikut git (dicek dengan `git ls-files`).
- Ada baris `env` di baris 2 `.env` yang tampak seperti sisa edit. Belum saya
  hapus sesuai permintaan; bilang kalau mau dibersihkan.