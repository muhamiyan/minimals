# Minimals

> Aplikasi web kecil yang bisa dimiliki dan dijalankan sendiri, untuk tim kecil dengan cPanel/VPS seadanya.

Minimals adalah titik awal aplikasi web yang siap dipakai: sudah ada login & pendaftaran,
manajemen pengguna dan peran, kunci API, serta identitas/brand milik sendiri. Satu service,
satu database, satu container — tanpa gateway, microservice, atau platform tambahan. "Minimals"
hanyalah nama default; di production, brand-nya milikmu.

**Status: open alpha** — dipakai sungguhan, tapi skema dan kontrak masih bisa berubah.

## Fitur

- **Login & akun** — pendaftaran, masuk, ganti kata sandi, dan sesi login; pendaftaran bisa
  ditutup kapan saja oleh admin untuk deployment invite-only.
- **Pengguna & peran** — admin bisa menambah, mengubah, dan menghapus pengguna serta mengatur
  perannya; pengguna bisa mengatur kata sandi dan susunan menu sendiri.
- **Kunci API** — pengguna bisa membuat dan mencabut kunci API untuk membaca data lewat API.
- **Brand milik sendiri** — nama, tagline, deskripsi, situs, dan bahasa diatur sekali saat setup;
  logo diunggah dari Pengaturan. Semuanya otomatis dipakai di judul halaman, deskripsi, favicon,
  dan tampilan saat tautan dibagikan.
- **Setup pertama yang membimbing** — pilih database, uji koneksi, isi brand & bahasa, lalu buat
  akun administrator. Hanya bisa dijalankan dari server sendiri.
- **Dua bahasa** — antarmuka tersedia dalam Bahasa Inggris dan Indonesia.

## Cara Pakai

1. Siapkan `.env` dengan `SECRET_KEY` (minimal 32 karakter, acak).
2. Jalankan aplikasi, lalu buka `http://127.0.0.1:8000/setup` dari server (atau lewat SSH tunnel
   `ssh -L 8000:localhost:8000 server`).
3. Ikuti wizard: pilih database, isi brand & bahasa, lalu buat akun administrator.
4. Selesai — masuk dengan akun admin yang baru dibuat, dan ganti logo dari Pengaturan bila perlu.

Untuk deploy ke cPanel, VPS, Docker, atau setup lewat terminal, lihat panduan di [`docs/`](docs/).

## Dokumentasi

Detail teknis, arsitektur, konvensi kode, deployment, dan keamanan ada di:

- [`AGENTS.md`](AGENTS.md) — arsitektur, konvensi, dan panduan pengembangan
- [`docs/deploy-cpanel.md`](docs/deploy-cpanel.md) — deploy ke cPanel
- [`docs/setup-cli.md`](docs/setup-cli.md) — setup pertama lewat terminal
- [`framework/README.md`](framework/README.md) — lapisan bersama

## Kontribusi

Selama open alpha, kontribusi hanya untuk perbaikan bug.

## Lisensi

[MIT](LICENSE) — © 2026 Apriliansyah Idris.
