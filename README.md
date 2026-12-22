# Claude Code Toolkit

Satu package `claude_toolkit` berisi 5 modul:
- `OmniRoute` — router (CLI + web simulasi) dan `type_something`
- `SuperPowers` — aktifkan power speed/strength/wisdom
- `Caveman` — simulasi prasejarah + kalkulasi sederhana
- `ClaudeCodeSetup` — konfigurasi & cek environment
- `ClaudeSecurity` — sanitasi input, cek path traversal, deteksi secret

## Instalasi (sekali)

```bash
cd /home/muroodb/coba-claude
python3 -m pip install -e . --break-system-packages
```

(Pakai venv di project lain jika tidak mau `--break-system-packages`.)

## Pakai otomatis (tanpa perintah di kode)

Paket sudah terpasang, jadi `from claude_toolkit import ...` bisa dipakai dari project mana pun.

Contoh manual singkat:

```python
from claude_toolkit import OmniRoute

router = OmniRoute()
router.add_route("home", lambda: "Hi!")
print(router.dispatch("home"))
```

Demo tunggal: `python3 -m claude_toolkit`.

"Auto tanpa perintah sama sekali" tidak ada di Python tanpa hack (auto-import global via sitecustomize) — lihat TUTORIAL.md bagian 3 untuk penjelasan+risikonya.

## Lihat detail

Buka `TUTORIAL.md` untuk panduan lengkap per modul + contoh + troubleshooting.