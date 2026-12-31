# Accounting

> Aplikasi akuntansi self-hosted untuk tim kecil dengan cPanel/VPS seadanya.

**Accounting** adalah aplikasi akuntansi lengkap dalam satu service: autentikasi dan
manajemen pengguna, perusahaan dan periode fiskal, bagan akun, template jurnal,
transaksi dan jurnal, laporan keuangan, impor, cetak, serta brand milik
sendiri. Satu service, satu database, satu container — tanpa gateway, microservice,
atau platform tambahan. **Accounting** adalah nama brand default; di production,
brand-nya milikmu. Nama paket/CLI internal tetap `minimals`.

**Status: open alpha** — dipakai sungguhan, tapi skema dan kontrak masih bisa berubah.

## Fitur

- **Login & akun** — pendaftaran, masuk, ganti kata sandi, dan sesi login;
  pendaftaran bisa ditutup kapan saja oleh admin untuk deployment invite-only.
- **Pengguna, peran & menu** — admin mengelola pengguna, role fungsional, kunci API,
  dan pengguna bisa mengatur urutan/visibilitas menu sendiri.
- **Brand & setup pertama** — wizard memilih database, menguji koneksi, mengisi
  brand/bahasa, lalu membuat administrator. Logo dan meta brand diatur dari
  Pengaturan dan dipakai di halaman, SEO, serta tampilan cetak.
- **Perusahaan & periode fiskal** — profil perusahaan, bridge akun akuntansi,
  tahun fiskal, periode buka/tutup, dan closing entry.
- **Bagan akun (COA)** — pohon akun dengan kode, tipe, saldo normal, header,
  akun permanen, saldo berjalan, serta seed **Balaka**, **ERPNext Standard**, dan
  **ERPNext Indonesia**.
- **Template jurnal** — template sistem/kustom dengan baris debit-kredit, formula,
  variabel, kategori, arus kas, tag, favorit, dan seed Balaka/ERPNext. Akun default
  setiap baris sudah terpetakan ke COA seed pasangannya.
- **Transaksi & jurnal** — alur DRAFT → POSTED → VOID dengan reversal, jurnal
  manual, formula per baris, multi-mata uang, periode fiskal, dan audit trail.
- **Laporan** — general ledger, neraca saldo, laba rugi multi-periode, neraca,
  filter lanjutan, ekspor CSV/JSON, dan tampilan cetak.
- **Import Wizard** — impor bagan akun dan template jurnal lewat CSV, pemetaan
  kolom, validasi baris, laporan kegagalan, dan perbaikan baris gagal.
- **Dua bahasa** — antarmuka tersedia dalam Bahasa Inggris dan Indonesia.

## Domain Aplikasi

| Domain | Backend | Frontend | Tanggung jawab |
|---|---|---|---|
| Auth | `app/auth` | `features/auth` | Login, register, logout, perubahan kata sandi, sesi |
| Account | `app/account` | `features/account` | Pengguna, role, kunci API, preferensi menu |
| Company | `app/company` | `features/settings` | Profil perusahaan, bridge akun, periode fiskal, closing |
| COA | `app/coa` | `features/coa` | Bagan akun, hierarki, saldo, seed COA |
| Templates | `app/templates` | `features/templates`, `features/import` | Template jurnal, seed template, impor |
| Transactions | `app/transactions` | `features/transactions`, `features/print` | Transaksi, jurnal, GL, jurnal manual, cetak |
| Reports | `app/reports` | `features/reports` | General ledger, laba rugi, neraca, neraca saldo |
| Infra | `app/infra` | `app/`, `shared/` | Setup, brand/SEO, CSRF, audit, rate limit, API key, read API |

## Cara Pakai

1. Siapkan `.env` dengan `SECRET_KEY` (minimal 32 karakter, acak).
2. Jalankan aplikasi, lalu buka `http://127.0.0.1:8000/setup` dari server (atau lewat SSH tunnel
   `ssh -L 8000:localhost:8000 server`).
3. Ikuti wizard: pilih database, isi brand & bahasa, lalu buat akun administrator.
4. Selesai — masuk dengan akun admin yang baru dibuat, lalu siapkan perusahaan,
   periode fiskal, dan bagan akun dari menu Setup.

Untuk deploy ke cPanel, VPS, Docker, atau setup lewat terminal, lihat panduan di [`docs/`](docs/).

## Dokumentasi

Detail teknis, arsitektur, konvensi kode, deployment, dan keamanan ada di:

- [`AGENTS.md`](AGENTS.md) — arsitektur, domain, konvensi, dan panduan pengembangan
- [`docs/deploy-cpanel.md`](docs/deploy-cpanel.md) — deploy ke cPanel
- [`docs/setup-cli.md`](docs/setup-cli.md) — setup pertama lewat terminal
- [`framework/README.md`](framework/README.md) — lapisan bersama

## Kontribusi

Selama open alpha, kontribusi hanya untuk perbaikan bug.

## Lisensi

[MIT](LICENSE) — © 2026 Apriliansyah Idris.
