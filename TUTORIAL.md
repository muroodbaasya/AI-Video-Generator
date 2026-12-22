# Panduan Lengkap: Claude Code Toolkit

Daftar isi:
1. Apa ini?
2. Instalasi (sekali saja)
3. Cara otomatis tanpa perintah
4. Cara manual: satu modul per modul (dengan contoh & contoh salah)
5. Membuat project baru dan pakai toolkit
6. Troubleshooting

---

## 1. Apa ini?

Kelima "fitur" yang kamu minta diwakili sebagai satu package Python bernama **`claude_toolkit`**:

| Modul | File | Fungsi inti |
|---|---|---|
| OmniRoute! | `claude_toolkit/omniroute.py` | Router (CLI + Web simulasi) + `type_something` |
| SuperPowers! | `claude_toolkit/superpowers.py` | Aktifkan power: speed/strength/wisdom |
| Caveman! | `claude_toolkit/caveman.py` | Game/object simulasi: hunt, cook, hitung |
| Claude Code Setup! | `claude_toolkit/claude_code_setup.py` | Tampilkan & ubah konfigurasi |
| Claude Security! | `claude_toolkit/claude_security.py` | Sanitasi input, cek path traversal, deteksi secret |

Kuncinya: semuanya adalah **class Python biasa**. Kalau kamu import & buat instance (contoh: `OmniRoute()`), fungsinya jalan. Tidak ada background process, tidak ada server.

Kenapa otomatis yang "tanpa perintah" masih perlu dijelaskan: modul Python **tidak jalan sendiri** hanya karena ada di disk. Ia jalan kalau di-import/dipanggil, atau lewat trick auto-import (lihat bagian 3 — dan itu hack, saya sarankan jangan).

---

## 2. Instalasi (sekali saja)

Di folder ini (`/home/muroodb/coba-claude`) saya sudah:

1. Memindahkan file modul ke folder package `claude_toolkit/` (dengan `__init__.py` yang merapikan import).
2. Menambahkan `pyproject.toml`.
3. Memasang paketnya **editable** (`pip install -e .`), sehingga perubahan file di folder ini langsung ikut dipakai di project mana pun.

Cek status:

```bash
pip show claude-toolkit
```

Kalau nanti project lain butuh versi yang sama di environment lain, jalankan sekali di project itu:

```bash
pip install -e /path/to/claude_toolkit_folder
```

atau tanpa folder:

```bash
pip install claude-toolkit   # hanya bisa kalau di-PyPI / registry; untuk sekarang pakai -e
```

Catatan: perintah `pip install` ini memakai flag `--break-system-packages` karena sistem Python ini dikelola sistem. Kalau nanti di project kamu pakai venv, tidak perlu flag itu.

---

## 3. Cara "otomatis" tanpa perintah

Jujur: Python tidak punya mekanisme resmi untuk "modul jalan sendiri saat kamu buka project". Yang bisa kita lakukan:

### 3a. Auto-import lewat `sitecustomize` / `.pth` (hack — resekomendasi minimal)

Trick ini membuat *setiap* interpreter Python di komputer kamu auto-import toolkit (tapi tidak auto-print, hanya siap dipakai).

Cara aman: buat satu file `.pth` di site-packages yang menambahkan folder ini ke `sys.path`, lalu `sitecustomize.py` yang import toolkit. Ini mengubah semua Python — **bisa bengkokkan** aplikasi lain. Jadi:

```python
# 1) cari lokasi site-packages
python3 -c "import site; print(site.getsitepackages())"
```

Kalau tetap mau, langkahnya (contoh untuk sistem Linux):

```bash
SP=$(python3 -c "import site; print(site.getsitepackages()[0])")
echo "/home/muroodb/coba-claude" > "$SP/claude_toolkit_path.pth"
cat > "$SP/sitecustomize.py" <<'EOF'
try:
    import claude_toolkit  # noqa: F401
except Exception:
    pass
EOF
```

**Risk**: setiap `python3` (termasuk skrip sistem) akan mencoba import toolkit. Kalau toolkit error, program lain bisa ikut gagal. Saya sarankan hanya untuk lingkungan pribadi yang kamu kendalikan sepenuhnya, atau lebih baik **tidak dipakai**.

### 3b. Auto-run di sesi Claude Code (paling masuk akal)

Kalau maksud "tanpa aku perintah" adalah "saya nggak mau urus import di setiap file", caranya:

- Gunakan `claude_toolkit` di file yang kamu buat (import sekali di top file).
- Kalau ingin setiap percakapan Claude Code punya toolkit, tambahkan `CLAUDE.md` di project yang berisi: "Gunakan `claude_toolkit` untuk ...", atau `.claude/settings.json` dengan hook. Itu "otomatis di konteks asisten", bukan otomatis di proses Python.

Contoh isi `CLAUDE.md`:

```markdown
# Toolkit
Project ini memakai `claude_toolkit` (terpasang via pip editable).
Fungsi: OmniRoute (router), SuperPowers, Caveman, Setup, Security.
Bisa lihat `TUTORIAL.md`.
```

Itu cara paling rapi: tidak ada magic, tapi asisten tahu.

### 3c. Auto-print saat startup (khusus demo)

Kalau kamu mau "setiap kali python3 jalan, semua tampil", itu hanya lewat `sitecustomize` yang melakukan `python -m claude_toolkit`. Ini sangat berisiko dan **tidak saya sarankan** (print di semua proses Python bikin output berantakan, termasuk skrip sistem).

**Kesimpulan**: otomatis "ada" = pasang paket (sudah). Otomatis "jalan & tampil tanpa perintah" = hack (3a/3c) atau konteks asisten (3b). Saya sarankan 3b + import manual singkat.

---

## 4. Cara manual: satu per satu

Semua contoh di bawah dijalankan dari terminal (di folder project apa pun, karena paket sudah terpasang). Contoh interaktif: `python3` lalu ketik kode, atau buat file `demo.py`.

### 4.1 OmniRoute!

Kegunaan: memetakan path (atau method+path) ke fungsi respons. Cocok untuk simulasi routing, bukan server web sungguhan.

```python
from claude_toolkit import OmniRoute

router = OmniRoute()

# route CLI: path -> fungsi tanpa argumen
router.add_route("home", lambda: "Welcome to OmniRoute Home!")
router.add_route("status", lambda: "OmniRoute is fully operational.")

# route web: (method, path) -> fungsi
router.add_web_route("GET", "/api/v1/users", lambda: {"status": "success", "data": ["Alice", "Bob"]})
router.add_web_route("POST", "/api/v1/submit", lambda: "Data received successfully")

print(router.dispatch("home"))
print(router.dispatch_web("GET", "/api/v1/users"))
print(router.dispatch_web("GET", "/api/v1/unknown"))  # -> 404 Not Found
print(router.type_something("halo"))                    # -> Typed: halo (Processed length: 4)
```

Logika: `dispatch` mencari di `self.routes`; `dispatch_web` mencari di `self.web_routes` dengan kunci `(METHOD, path)` (method di-uppercase). Kalau tidak ketemu, pesan error/404.

Contoh salah: route CLI dengan argumen — `dispatch` meneruskan `*args` ke handler, jadi bisa:

```python
router.add_route("greet", lambda name: f"Halo, {name}!")
print(router.dispatch("greet", "Budi"))  # Halo, Budi!
```

### 4.2 SuperPowers!

```python
from claude_toolkit import SuperPowers

hero = SuperPowers("SuperClaude")
print(hero.list_powers())          # ['speed', 'strength', 'wisdom']
print(hero.activate("speed", 200)) # [SuperClaude] Speed boosted by 200%!
print(hero.activate("strength", 150))
print(hero.activate("wisdom", 90))
for r in hero.activate_all(100):   # semua power
    print(r)
print(hero.activate("fly"))        # Unknown power: fly
```

Logika: `powers` dict memetakan nama -> method internal; `activate` memanggil method tersebut dengan `value`; `activate_all` loop semua.

### 4.3 Caveman!

```python
from claude_toolkit import Caveman

guy = Caveman("Ug")
print(guy.list_tools())            # ['stone_axe', 'fire_stick', 'digging_club']
print(guy.make_tool("wood"))       # Ug made a wood tool!
print(guy.hunt("bison"))
print(guy.cook("meat"))
print(guy.simple_calculate(15, 7, "add"))   # 22
print(guy.simple_calculate(15, 7, "sub"))   # 8
print(guy.simple_calculate(15, 7, "mul"))   # 105
print(guy.simple_calculate(15, 0, "div"))   # Whaa? Divide by zero?!
print(guy.simple_calculate(1, 1, "pow"))    # Unknown operation...
```

Logika: `simple_calculate` mendukung add/sub/mul/div; div integer floor; b=0 pesan aman; operator lain pesan unknown. `make_tool` menambah ke list.

### 4.4 Claude Code Setup!

```python
from claude_toolkit import ClaudeCodeSetup

setup = ClaudeCodeSetup()   # optional: workspace="..."
print(setup.show_setup())
print(setup.get_config())
print(setup.set_config("model", "claude-sonnet-4"))  # ubah key yang ada
print(setup.set_config("unknown_key", 1))            # pesan key tidak dikenal
print(setup.check_environment())                     # dict: version/platform/shell/git_repo
```

Logika: config awal hardcoded (model, permission_mode, max_context_tokens, auto_summary). `set_config` hanya ubah key yang ada. `check_environment` cek `.git` di current working directory, bukan folder workspace. Catatan: `workspace` hanya ditampilkan, tidak dipakai untuk paths.

Kalau mau `git_repo` True, jalankan dari folder yang ada `.git`.

### 4.5 Claude Security!

```python
from claude_toolkit import ClaudeSecurity

sec = ClaudeSecurity(strict_mode=False)
print(sec.sanitize_input("<b>hello</b> & 'x'"))  # buang <> dan '"
print(sec.validate_path("/home/user/file.txt"))  # True
print(sec.validate_path("../etc/passwd"))         # False + catat violation
print(sec.check_secret("password=123"))           # True
print(sec.scan_for_issues("api_key=sk_live_123"))
print(sec.get_security_report())
```

Logika:
- `sanitize_input`: mode normal buang `< > ' "`; mode `strict_mode=True` juga buang `;|&`${}()[]`.
- `validate_path`: cocokkan substring berbahaya (`../`, `..\`, `/etc/`, `/root/`, `~`); kalau ketemu, tambah ke `violations` dan return False.
- `check_secret`: cek kata kunci (password, secret, key, token, api_key) lowercase di string.
- `scan_for_issues`: gabung hasil secret + path.
- `get_security_report`: ringkasan mode, violations, status ("secure" / "issues_found").

Catatan: ini deteksi pola sederhana, bukan engine keamanan serius; tapi cukup untuk demo/edukasi.

---

## 5. Membuat project baru dan pakai toolkit

Setelah paket terpasang, di folder project baru (di terminal):

1. Buat file `main.py`:

```python
from claude_toolkit import OmniRoute, SuperPowers, Caveman, ClaudeCodeSetup, ClaudeSecurity

def main():
    router = OmniRoute()
    router.add_route("ping", lambda: "pong")
    print(router.dispatch("ping"))

    hero = SuperPowers("Aku")
    print(hero.activate("strength", 50))

    guy = Caveman("Coba")
    print(guy.simple_calculate(10, 5, "add"))

    setup = ClaudeCodeSetup()
    print(setup.get_config()["model"])

    sec = ClaudeSecurity()
    print(sec.sanitize_input("<i>ok</i>"))

if __name__ == "__main__":
    main()
```

2. Jalankan:

```bash
python3 main.py
```

Pastikan kamu bukan di dalam venv yang belum menginstal paket; kalau pakai venv, aktifkan dulu.

Satu file demo gabungan juga ada di package: `python3 -m claude_toolkit` menampilkan kelima demo sekaligus.

### 5.1 CLI: jalankan satu modul saja

```bash
python3 -m claude_toolkit omniroute
python3 -m claude_toolkit superpowers
python3 -m claude_toolkit caveman
python3 -m claude_toolkit setup
python3 -m claude_toolkit security
```

Alias: `route`, `super`, `powers`, `cave`, `sec`, `claude-setup`. `all` (atau tanpa argumen) menjalankan semuanya.

Flag:
- `--model <nama>` (setup): ubah config `model` sebelum menampilkan.
- `--strict` (security): mode sanitasi ketat.

Contoh:

```bash
python3 -m claude_toolkit security --strict
python3 -m claude_toolkit setup --model claude-sonnet-4
python3 -m claude_toolkit route      # alias omniroute
```

Flag hanya relevan untuk modul tertentu; flag lain diabaikan. Modul tak dikenal akan error dengan daftar pilihan.

---

## 6. Troubleshooting

- **`ModuleNotFoundError: No module named 'claude_toolkit'`**  
  Kemungkinan: paket belum terpasang di Python yang kamu pakai. Cek `python3 -m pip show claude-toolkit`. Kalau berbeda interpreter (mis. venv), pasang ulang di venv itu: `python3 -m pip install -e /home/muroodb/coba-claude`.

- **Tampil beda setelah edit file**  
  Karena editable install, perubahan di `claude_toolkit/` langsung berlaku; tapi `python -m claude_toolkit` dengan `__main__.py` perlu re-run, tidak perlu reinstall.

- **`git_repo: False` di Setup**  
  Kamu di folder tanpa `.git` (current working directory). Masuk ke repo git atau terima False.

- **Security terlalu agresif / terasa tidak akurat**  
  Itu sifat deteksi substring; `strict_mode` membuat sanitasi lebih banyak menghapus simbol. Sesuaikan kebutuhan.

- **Ingin install di venv**  
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  python -m pip install -e /home/muroodb/coba-claude
  ```

---

## Ringkasan logic singkat

- Modul = class; pemakaian = import + buat instance + panggil method.
- `OmniRoute` menyimpan dua tabel route (CLI dan web) dan meneruskan args ke handler.
- `SuperPowers` memetakan nama power ke method; `activate` memanggil; `activate_all` loop.
- `Caveman` menyimpan state (tools) dan metode simulasi/kalkulasi sederhana.
- `ClaudeCodeSetup` menyimpan config dict & cek environment (working dir).
- `ClaudeSecurity` melakukan pembersihan/pengecekan pola dan merekam violation.

Kalau kamu mau, saya bisa tambahkan: (a) argumen per modul di `python -m claude_toolkit` (mis. `security --strict`), (b) contoh test dengan `pytest`, atau (c) versi auto-run yang lebih aman (hanya di satu venv, bukan semua Python).
