---
name: polish
description: >-
  Kanon cosmetics & presentasi untuk UI Minimals (Vue 3 + frappe-ui
  1.0.0-rc.2). Pakai saat bikin, styling, atau me-review UI frontend — view
  baru, komponen, dialog/toast/form/selection — biar tidak drift dari design
  system. Berisi token cheat-sheet (tipografi, radius, focus, warna), pola
  pemakaian komponen kanonik (termasuk list pages), dan drift checklist.
---

# Polish — Kanon Cosmetics & Presentasi

Skill ini merangkum design system yang benar-benar terpasang:
`frappe-ui@1.0.0-rc.2` + Tailwind preset-nya. Token di bawah ini dibaca dari
`frontend/node_modules/frappe-ui/tailwind/tokens/` dan
`tailwind/tokens/provenance.json`.

**Kalau ada yang beda dari kode existing, itu drift** — atau code-only
extension yang disengaja. Tidak ada kategori ketiga.

## Kapan pakai

- **Pakai** saat: bikin view/komponen Vue baru, styling (class Tailwind),
  memasang Dialog/Toast/Form/Select, atau me-review UI dari sisi tampilan.
- **Jangan pakai** untuk: logika backend, migrasi DB, business rules, atau
  data layer (pakai `wiring`).

---

## 1. Token

### Tipografi

Font **Inter Variable**. Regular weight = **420** (bukan 400) — sudah
built-in, jadi `font-normal` bahkan tidak ada di preset.

**Dua keluarga, dibedakan line-height:**

- **UI / heading / label** → `text-<size>` — LH **1.35**. Untuk judul, label,
  chip, teks kompak.
- **Paragraf / body** → `text-p-<size>` — LH **1.5–1.6**. Untuk teks mengalir
  yang dibaca.

Ukuran (px) sama, LH beda: `text-base` (14/1.35) vs `text-p-base` (14/1.5).
Pilih sesuai peran teks, bukan asal ukuran.

**Skala `text-*`:** `2xs` 11 · `xs` 12 · `sm` 13 · `base` 14 · `md` 15 ·
`lg` 16 · `xl` 17 · `2xl` 18 · `3xl` 20 · `4xl` 24 · `5xl` 26 · `6xl` 28 ·
`7xl` 32 · `8xl` 40 · `9xl` 44 · `10xl` 48 · `11xl` 52 · `12xl` 56

**Skala `text-p-*`** (LH dijaga longgar): `2xs` 1.6 · `xs` 1.6 · `sm` 1.5 ·
`base` 1.5 · `md` 1.5 · `lg` 1.5 · `xl` 1.5 · `2xl` 1.5 · `3xl` 1.48 ·
`4xl` 1.4

**Weight variant** — `WEIGHT_VARIANTS = medium (500) · semibold (600) ·
bold (700)`. Semua size punya ketiga varian; `regular` (420) tetap bare
`text-<size>` / `text-p-<size>`.

- Medium/semibold → token gabung: `text-base-medium`, `text-2xl-semibold`,
  `text-p-sm-medium`. **Bukan** `text-base font-medium` — letter-spacing
  di-track terpisah per (size, weight) dan tidak bisa mengikuti `font-weight`.
- `black` **tidak** di-emit (sudah di-drop dari library).

**Pemakaian di repo ini**: judul halaman tanpa shell = `text-2xl-semibold`
(Login, Register). Halaman di bawah shell memakai judul header (§2b).
Body/deskripsi = `text-p-sm`. Label field = `text-base-medium`. Sub-judul kartu
= `text-xl-semibold`.

### Radius

Nomor = canonical. Alias bernama sudah tidak ada di rc.2 — jangan pakai
`rounded`, `rounded-sm/md/lg/xl/2xl`.

| Canonical | px | | Canonical | px |
|---|---|---|---|---|
| `rounded-0` | 0 | | `rounded-5` | 10 |
| `rounded-1` | 4 | | `rounded-6` | 12 |
| `rounded-2` | 5 | | `rounded-7` | 16 |
| `rounded-3` | 6 | | `rounded-8` | 20 |
| `rounded-4` | 8 | | `rounded-9` | 100 |

Plus `rounded-none` (=0) dan `rounded-full` (9999px, untuk avatar/ikon chip).

Kanity yang dipakai repo: `rounded-6` untuk panel/kartu, `rounded-4` untuk
elemen kecil, `rounded-full` untuk avatar.

### Focus ring

Focus indicator **default sudah global** di base layer:

```
:focus-visible { outline: var(--focus-outline-default); outline-offset: 0 }
```

2px light / 3px dark. Elemen interaktif baru otomatis dapat ring.

- **Jangan** tambah `focus:ring-2` / `focus-visible:ring` per komponen —
  bentrok dengan `shadow-*`, dan lebar default Tailwind bukan token yang benar.
- Suppress: `focus-visible:outline-none` (panel dialog, ghost input).
- Retheme: `focus-visible:focus-ring-<color>` — color tersedia: `red`, `green`,
  `amber`, `blue`, `violet` (plus `.focus-ring` untuk default).
- Non-focus state (mis. menu terbuka): `data-[state=open]:focus-ring`.

### Warna

Dua sumbu semantik — `variant` + `theme` (lihat Button/Badge). Jangan bikin sumbu
ketiga.

Ramp warna: `gray`, `blue`, `green`, `red`, `amber`, `violet`, `yellow`,
`orange`, `teal`, `cyan`, `purple`, `pink`.

Tiga keluarga semantik (semua theme-aware, light & dark):

| Keluarga | Isi | Pakai untuk |
|---|---|---|
| `surface-*` | `base`, `sidebar`, `elevation-1/2/3`, `gray-1…10`, + 13 ramp warna `1…10` | latar |
| `ink-*` | `base`, `gray-1…9`, + 13 ramp `1…9`, `blue-link` | teks |
| `outline-*` | `base`, `gray-1…9`, + 13 ramp `1…10`, `elevation-1/2`, `outline-alpha` | border |

- Skala **makin besar = makin kuat** (surface-10 paling pekat, ink-9 paling
  gelap). Ikuti ramp yang ada; jangan warna arbitrer (`text-[#...]`).
- Teks butuh perhatian (error, required): `text-ink-red-6`.
- Link: `text-ink-blue-link`.

### Ikon

- String `lucide-<name>` (mis. `icon-left="lucide-log-in"`, atau
  `<span class="lucide-package size-6" />`) — dirender via plugin, tanpa
  import. Default size `size-4`.
- Bisa juga pass Vue `Component` untuk ikon non-Lucide.
- Konstruksi dinamis `` `lucide-${x}` `` **tidak** ke-scan JIT → class tidak
  ter-emit. Pakai literal atau whitelist.

### Spacing & breakpoint

- Spacing: semua integer 0.5–128 (step 0.25rem) — `h-17` valid di preset
  ini, bukan seperti stock Tailwind.
- Breakpoint: `sm` 640 · `md` 768 · `lg` 1024 · `xl` 1280.

---

## 2. Pola pemakaian komponen

### Aturan #0 — native HTML interaktif → komponen frappe

Setiap elemen HTML **interaktif / form** pakai komponen frappe-ui, bukan tag
native. Native `<button>`/`<input>`/dst kehilangan token tema, focus ring
global, dan a11y.

```bash
grep -rnE "<(input|button|select|textarea|label|dialog|table)\b" src/
```

| ❌ Native | ✅ Komponen | Catatan |
|---|---|---|
| `<button>` | `<Button>` | prop `label` = nama a11y (jadi `aria-label`); **jangan** attr `aria-label` — ketimpa. Icon-only: `icon` / slot `#icon`. Link internal: `route`; eksternal: `href` |
| `<input type=text\|email\|search\|tel\|url\|number>` | `<TextInput>` | `type` diteruskan |
| `<input type=password>` | `<Password>` atau `TextInput type=password` | |
| `<input type=checkbox>` | `<Checkbox>` (kontrol) / `<Switch>` (toggle on-off) | `v-model` |
| `<input type=radio>` | `<Radio>` | |
| `<input type=range>` | `<Slider>` | |
| `<textarea>` | `<Textarea>` | |
| `<select>` | `<Select>` (statis) / `<Combobox>` (searchable) / `<MultiSelect>` (banyak) | lihat Selection |
| `<label>` manual | prop `label` di input | |
| modal manual | `<Dialog>` atau `dialog.*` | |
| `<a>` yang "kelihatan tombol" | `<Button :route>` / `<Button :href>` | |

**Native yang DIBIARKAN:**

- `<form>` + `@submit.prevent` — tidak ada `<Form>` pengganti, ini pola benar.
- Elemen **struktur/teks non-interaktif**: `<div>`, `<span>`, `<p>`, `<h1..6>`,
  `<ul>/<li>`, `<header>/<main>/<section>`, dll.
- `<a>` / `<router-link>` untuk navigasi teks biasa.
- Elemen tanpa padanan frappe — boleh native, tapi styling tetap pakai token
  (`bg-surface-*` / `text-ink-*`) supaya theme-aware.

**Import eksplisit wajib.** frappe-ui rc.2 tidak mendaftarkan komponen apa pun
secara global (plugin `FrappeUI` hanya resources; `FrappeUIProvider` hanya host
toast/dialog; vite plugin tanpa auto-import). Setiap komponen yang dipakai wajib
`import { ... } from 'frappe-ui'` — komponen tanpa import tidak ter-render diam-diam
dan `vue-tsc` tidak menangkapnya.

### Dialog

Satu komponen `<Dialog>`; `role="dialog"` selalu.

- Visibility: **`v-model:open`**.
- Prop **flat**: `open`, `title`, `message`, `icon`, `theme`, `size`, `position`,
  `actions`, `dismissible`, `showCloseButton`, `bare`.
- `theme`: `amber` · `blue` · `red` · `green` — Abandon pada header icon badge.
- Slot: `#default` (expose `{ close }`), `#title`, `#actions` (expose
  `{ close, actions }`).
- `DialogAction.onClick` menerima `{ close }` dan **return `void`** — pakai
  block body, bukan expression yang mengembalikan nilai.
- **Imperative** (confirm/alert/prompt dari non-komponen):
  - `dialog.confirm({ title, message, onConfirm })`
  - `dialog.danger({...})` — preset merah + label "Delete" + alert-triangle
  - `dialog.prompt({ fields, onConfirm })`
  - Lifecycle: `onConfirm` **resolve → auto-close**; **throw → tetap terbuka**
    + pesan error inline. `ctx.setError()` tanpa throw **tidak** mencegah
    auto-close.
- Butuh `<FrappeUIProvider>` membungkus app (sudah ada di `App.vue`; plugin
  `app.use(FrappeUI)` di `main.ts` ikut di-`install`).
- **Hierarki tombol (variant) adalah aturan sistem, bukan per tombol:**
  submit/create = `solid` gray; aksi sekunder/navigasi = `outline` (header
  halaman) atau `ghost` (baris list, slot `#title` dialog); dismiss dialog
  preview = `subtle`. Jangan campur bobot untuk aksi yang sama antar permukaan
  (mis. Simpan solid di dialog tapi outline di halaman).
- **Aksi lanjut di title dialog:** slot `#title` boleh berisi `flex` teks title
  (`text-2xl-semibold leading-6`) + tombol `ghost` size `sm` di sampingnya —
  dipakai untuk aksi navigasi keluar dialog ("Detail lengkap"/"Edit lengkap").
  Bila slot `#title` dipakai, jangan pasang prop `:title`.

### Toast

- Imperatif: `toast.success/error/info/warning/message/loading/promise`.
- **`duration` dalam MILIDETIK**. Default **4000ms**.
- Pola loading→hasil (reuse `id`):

```ts
const id = toast.loading('Menyimpan…')
try {
  await save()
  toast.success('Tersimpan', { id })
} catch (e) {
  toast.error(getErrorMessage(e), { id })
}
```

- Message dirender sebagai **teks polos**.

### Inputs / Form

Pakai `TextInput`, `Textarea`, `Password`, `Checkbox`, `Switch`, `Rating`,
`Slider`, atau `FormControl` (dispatcher by `type`).

- Shared labeling props di semua input: **`label`, `description`, `error`,
  `required`**. `id` auto.
- `error` (string | Error | Error[]) → `text-ink-red-6`, set `aria-invalid`,
  dan **menyembunyikan `description`**.
- Variant text-input: **`subtle` | `outline` | `ghost`**. Size:
  `xs` 24 · `sm` 28 · `md` 32 · `lg` 40.
- `v-model` via `defineModel`.
- `FormControl` = dispatcher tipis; set `type` dan ia me-forward
  `label`/`description`/`error`/`required`/`size`/`variant` + attrs ke child.
  Untuk yang butuh prop khusus (`options`, `min`/`max`), pakai komponen
  langsung.

### Selection (Dropdown / Select / Combobox / MultiSelect)

| Kebutuhan | Komponen |
|---|---|
| Menu **aksi** (rename/delete/submenu/switch) | `Dropdown` |
| Pilih 1 nilai, list statis kecil | `Select` |
| Pilih 1 nilai, **searchable** / create-new | `Combobox` |
| Pilih **banyak** nilai | `MultiSelect` |

Aturan bersama:

- Value: `v-model`; visibility: **`v-model:open`**.
- Opsi: `string` atau `{ label, value, disabled?, icon?, description? }`.
  `value` = `string | number`; `''` sah sebagai nilai "none".
- Slot item: **`#item-prefix`, `#item-label`, `#item-suffix`**. Untuk opsi
  yang dibangun di JS: `item.slots.{prefix,label,suffix}`.
- Positioning: **`side`** (`top|right|bottom|left`) + **`align`**
  (`start|center|end`) + `offset` (px) + `portalTo`.
- Grouping menu (`Dropdown`): **`{ group, options }`**.
- `Dropdown` = menu button semantics, `selected` cuma visual (tidak ada
  checkmark). `Select`/`Combobox`/`MultiSelect` = listbox, checkmark built-in.
- Opsi `disabled`: skip keyboard, tak bisa diklik, tak emit.

### Popover

Floating panel umum (filter, color picker, chrome custom) — **bukan** untuk
picker nilai (pakai Select/Combobox), menu aksi (Dropdown), atau hover
(HoverCard).

- `#trigger` sudah as-child (click/keyboard/aria otomatis) — **jangan**
  hand-wire `@click`. Content di `#default`, atau `bare` untuk tanpa shell.
- Visibility `v-model:open`. Props: `side`, `align`, `offset`, `dismissible`,
  `autoFocus`, `trigger` (`click` | `manual`), `reference`, `matchTriggerWidth`.
- `trigger="manual"` = tidak ada `aria-expanded`/`aria-controls`; hanya
  `v-model:open` yang buka/tutup.
- Styling lewat hook `data-slot="content"` dll. — **bukan** prop
  class-injection.

### Provider

`<FrappeUIProvider>` membungkus app sekali (sudah di `App.vue`) — menyediakan
shared components + host `<Toaster>` + `<Dialogs/>`. Wajib untuk `toast.*` dan
`dialog.*`. `app.use(FrappeUI)` di `main.ts` hanya memasang plugin-nya.

---

## 2a. List pages — presentasi (kanonik)

Halaman list di repo ini (`shared/components/List*` + `useListControls`) punya
geometri tetap. Yang dilanggar di sini yang paling cepat terlihat "kurang rapi":

- **Satu wrapper `<div>` polos** untuk `List` + `ListPaginator`. Jangan biarkan
  `space-y-4` container memisahkan baris terakhir dari pagination.
- **Footer = `ListPaginator`.** Range kiri (`1 - 20`), kontrol halaman di tengah
  (prev / input nomor / max), dan `TabButtons` jumlah per halaman di kanan.
  Tab jumlah hanya muncul saat `total >= count`. Per-page TIDAK di header/toolbar.
- **Footer menempel ke bawah tanpa mematikan scroll.** Container halaman list:
  `flex min-h-[calc(100dvh-7rem)] flex-col px-5 sm:min-h-[calc(100dvh-3rem)]`
  (mobile dikurangi header + bottom nav), area list `flex-1`, paginator
  `shrink-0`, tanpa padding bawah. `meta.scroll` route tetap `true`.
- **Tidak ada toolbar search terpisah.** Search list memakai command palette di
  header shell (`ShellSearch`), bukan `TextInput` di atas list. Filter, export,
  dan aksi utama juga di header (§2b). Chip filter aktif tampil di baris
  terpisah di atas list.
- **Empty state = `ListState`.** Ikon di lingkaran
  (`rounded-full bg-surface-gray-2 p-3 text-ink-gray-5`, ikon `size-6`), judul
  `text-base text-ink-gray-7`, deskripsi `text-sm text-ink-gray-5`, aksi `mt-2`.
  Ikon `lucide-search-x` saat filtered, ikon domain saat kosong. Saat
  `isFiltered`: tombol `Clear filters`; selain itu aksi create utama (`solid`).
  Gunakan slot `#action` milik `ListState`.
- **Index column kanan.** Label header `#` (bukan `No`) dan angka index memakai
  `justify-end pe-2` (`ListIndexCell`), warna angka `text-ink-gray-4
  tabular-nums`. Kolom terakhir (Aksi) juga `justify-end` — header cell dan cell
  tombol, header aksi `sr-only`.
- **Header sticky & transparan.** `ListHead` = `sticky top-0 z-10 bg-surface-base`
  (border-b datang dari `ListHeader` frappe-ui). Jangan pakai blok abu-abu
  `rounded-t-6`.
- **`list-gap` > 0 bisa memotong track pertama.** Header list adalah subgrid;
  dengan `--list-gap` aktif, lebar item menyusut sebesar gap sehingga teks `#`
  terpotong. Pakai `list-gap-0` (atau tanpa gap) kecuali sudah diverifikasi
  lewat matriks track di DevTools.
- **Kolom sortable = `ListHeaderCellSort`.** State `{ fieldname, direction }`
  disimpan di view; klik men-toggle asc→desc (asc dulu), reset halaman ke 1,
  lalu fetch ulang. Backend menerima `sort` + `order` (`asc`/`desc`) dan
  memvalidasi field terhadap whitelist. Semua kolom data sortable agar bobot
  teks dan ruang ikon seragam; hanya index (`#`) dan aksi (sr-only) yang
  `ListHeaderCell` polos.
- **Kolom teks pakai min width, bukan `minmax(0, …)`.** Track yang boleh
  menyusut sampai 0 membuat label header remuk dan terpotong. Viewport desktop
  di-override `overflow-x: auto` supaya tabel lebar bisa digeser horizontal
  tanpa mematikan sticky header (satu scrollport).
- **Halaman aktif paginasi = `subtle` gray + `data-state="active"`** (fill
  `bg-surface-gray-4`, teks `ink-gray-8`) — pressed-look resmi frappe-ui, tetap
  keluarga grey. Bukan `solid` dark dan bukan theme warna (`blue`/`green`/`red`):
  paginasi adalah penanda posisi, bukan primary action.
- **`class="list-row-px-3"` wajib di `<List>`** — satu nilai mengalir ke
  header & semua baris lewat `--list-row-padding-x`; baris & header tidak bisa
  drift. Jangan `px-3` langsung di header/row.
- **Sel vertikal `items-center`**, bukan `items-baseline` — teks dengan ukuran
  berbeda (`text-base-medium` vs `text-p-sm`) terlihat melayang kalau di-baseline.
- **Nama + pelengkap** (kode/email) dalam satu flex `gap-2`: nama
  `text-base-medium text-ink-gray-8`, pelengkap `<code class="shrink-0 text-p-xs text-ink-gray-5">`
  atau `text-p-sm text-ink-gray-5`. Truncate keduanya.
- **Aksi baris = satu ghost icon-only `<Button>`** (`variant="ghost" theme="gray"`,
  `:label` wajib untuk a11y, icon `lucide-pencil` / `lucide-more-horizontal`).
  Badge status dan tombol aksi bisa satu sel atau dipisah kolom —
  pilih satu per page, jangan campur.
- **Badge**: `variant="subtle"` — aktif `green`, nonaktif `gray`; `appRole` admin
  `blue`, user `gray`. Label `appRole` **terlokalisasi** (`account.roleAdmin` /
  `account.roleUser`), bukan nilai mentah API (`admin`/`user`).
- **Klik baris → halaman detail (langsung editable).** Tidak ada dialog preview
  atau tombol aksi edit di baris; baris adalah satu-satunya jalan masuk.
- **Grid `columns`**: `base` harus menampung **semua sel yang tampil** di mobile
  (sel yang `max-md:hidden` tidak dihitung). Jumlah track = jumlah sel visible.
  `md` menyertakan sel yang tampil mulai breakpoint `md`.
- **`list-row-px-3` + row-height 48** untuk list admin; jangan
  icon-size lebih besar dari `size-8` di sel baris.
- Chain `loading → error → empty → List` dan gate `v-else` = kontrak data —
  lihat skill **`wiring`** §7a. Polish hanya memegang tampilannya.

## 2b. Judul halaman & header

- Judul halaman visible **hanya** di header shell. `AppPageHeader` me-render
  desktop:
  `<h1 class="min-w-0"><span class="block select-none truncate text-lg-semibold text-ink-gray-9">…</span></h1>`
  (pola header standar), dan `PageHeaderMobile` menangani judul mobile. View dilarang
  me-render `<h1>` visible berisi judul route yang sama.
- **Tidak ada breadcrumb visible di halaman list.** `pageTitleMap` hanya fallback
  label judul bila route belum punya `route.<Name>.title`. Halaman detail boleh
  menampilkan satu parent crumb `Parent / Title` lewat prop `parent`.
- Urutan header desktop: nav group (search, back, forward) → judul → slot
  `left`; aksi di sisi kanan.
- **Tanpa paragraf deskripsi** di bawah header pada halaman list. Halaman tanpa
  shell (Login/Register/Setup) tetap memakai `<h1 class="text-2xl-semibold">`
  sebagai judul satu-satunya.
- **Konten menempel di bawah header.** Container halaman list tidak memakai
  `pt-*`; header list mulai tepat di bawah header shell. Jangan set
  `meta.scroll = false` untuk memaksa footer ke bawah.
- **Action header: desktop berlabel, mobile icon-only.** Urutan mengikuti
  aksi header: `Export` (subtle) → `Filter` (subtle) → aksi utama
  (`solid` + `icon-left` + `label`). Di slot `#suffix` `AppPageHeader` (mobile)
  render versi icon-only: `variant="ghost"` + prop `icon` (bukan `icon-left`)
  dan `label` yang menjadi `aria-label`. Jangan hanya menaruh action di slot
  default (hilang di mobile), dan jangan tampilkan teks label di mobile.
- Tombol icon-only wajib memakai prop `label`, bukan attr `aria-label`.

## 2c. Detail page (langsung editable)

Pola user: list → klik baris → **halaman detail yang langsung editable**. Tidak
ada dialog preview read-only dan tidak ada toggle lihat/edit.

- **Tanpa mode lihat/edit.** Field selalu kontrol aktif; perubahan tertahan di
  form sampai `Save`. Tombol Save di header, `disabled` sampai form dirty.
- **Header detail:**
  - Kiri: nav group (search/back/forward) → parent crumb `Parent / Title`
    (prop `parent` di `AppPageHeader`: `RouterLink` parent + `h1` current) →
    status pill di slot `leading`.
  - Kanan desktop: `Print` (subtle, icon-only), `View` dropdown (subtle),
    `Actions` dropdown (subtle, ellipsis), lalu `Save` (solid).
  - Mobile `#suffix`: satu dropdown ellipsis berisi semua aksi + `Save`
    icon-only.
  - `View` = toggle `Full width`/`Form width`. `Actions` = aksi nyata dokumen
    (activate/deactivate, reset password, copy email/ID). Jangan render menu
    kosong atau aksi palsu.
- **Body:** container `mx-auto w-full max-w-[940px] px-3 sm:px-5`; section
  dibungkus `divide-y divide-outline-gray-1`; tiap `FormSection` 2 kolom
  (`items-start`, `[&>*]:min-w-0`). `Full width` menghapus `max-w` (dan padding
  horizontal di mobile).
- **Section Keamanan satu kolom:** input sandi `size="md" variant="outline"`,
  checklist aturan, tombol reset `justify-self-start`.
- **Navigasi induk tetap aktif di halaman anak.** `NavItem.activeNames`
  mencantumkan nama route anak; `AppShell` menghitung aktif dari key maupun
  `activeNames`. `meta` route tetap `requiresAdmin` mengikuti halaman induk.
- **Field wajib bertanda `*`.** Prop `required` pada input me-render asterisk
  otomatis via `RequiredIndicator` frappe-ui — pasang di field yang wajib
  (nama lengkap; email/username/password pada create), jangan hardcode `*`.

## 2d. Filter panel, chip, & export

- **Filter panel = `Popover`** (pakai `Dialog` hanya bila memang
  butuh modal): header `Filters` (`text-base-semibold`), body scrollable dengan
  empty state `px-3 py-10 text-center text-p-sm text-ink-gray-4`, footer
  `border-t p-3` berisi `Add a filter` (ghost) di kiri dan `Clear` + `Apply`
  (solid) di kanan saat ada baris.
- **Jebakan nested floating UI:** `Select`/`Combobox` di dalam `Popover`
  di-portal ke `body`, jadi popover menganggap interaksi itu "outside" dan
  menutup diri sebelum nilainya terpakai. Set `:dismissible="false"` lalu
  sediakan jalur tutup eksplisit (tombol X, trigger, `Apply`, `Clear`). Kalau
  butuh tutup saat klik luar, pilih `Dialog`.
- **Panel membuka dalam keadaan kosong** (`No filters selected`), bukan dengan
  baris default; `Add a filter` membuat baris pertama. Trigger menampilkan
  jumlah filter aktif dan tooltip-nya.
- **Chip filter aktif** tampil di baris terpisah di atas list (bukan di dalam
  toolbar) sebagai `inline-flex` dengan tombol X ghost. Chip memakai label field
  + label opsi (terlokalisasi), bukan nilai mentah API.
- **Export = `Dialog`** dengan pilihan kolom (`Checkbox`), format (`Select`
  CSV/JSON), dan tombol Export `solid`. Data di-generate client-side dari baris
  yang diberikan — jangan tambah endpoint hanya untuk export.

## 2e. Edit panel & form sections

- **Panel edit** (`EditPanel`) = `aside` di desktop (`sticky top-0`, `border-s`,
  lebar ~`28rem`, header judul/subjudul + prev/next + X, body `ScrollArea`,
  footer sticky) dan `BottomSheet` di mobile. Satu jalur tutup: watcher `open`
  meng-emit `close` untuk X, Escape, overlay, atau host yang mengosongkan
  `open`.
- **`FormSection`** mengelompokkan field: judul `text-base-medium`, deskripsi
  `text-p-sm`, grid 1–3 kolom (`md:grid-cols-2`, `lg:grid-cols-3`).
- Panel edit dan halaman detail memakai kontrol yang sama; jangan duplikasi
  daftar field antar permukaan.

## 2f. Tooltip

- **Setiap kontrol ikon-only, kontrol ambigu, badge status, dan teks yang
  ter-truncate punya tooltip penjelas.** Contoh: aksi header, badge app role,
  status akun, daftar grup, tombol edit baris, prev/next dan nomor halaman,
  trigger filter, reset password.
- `<Button>` memakai prop **`tooltip`** — jangan bungkus manual. Elemen lain
  dibungkus `<Tooltip :text="…">` dengan tepat satu child elemen.
- Teks tooltip lewat i18n (`tooltip.*`), bukan string literal.
- Tooltip **menjelaskan arti/konsekuensi** ("Akun ini diblokir dari masuk"),
  bukan sekadar mengulang label yang sudah terlihat.
- Tooltip tidak menggantikan a11y: kontrol ikon-only tetap wajib punya prop
  `label` (menjadi `aria-label`).

## 2g. Kanon tambahan (tabel, grid, form, navigasi)

Kanon berikut melengkapi pola di atas dan berlaku domain-umum — tidak terikat
fitur, route, atau istilah domain tertentu. Saat diminta polish, ikuti style
frappe-ui kanonik dan pola di skill ini; nama field/kolom pada contoh hanya
ilustrasi.

### Tabel, list, & scroll

- **Tabel lebar = `ScrollArea orientation="both"` + `min-w-fit`.** Viewport
  memakai satu scrollport (bukan `div.overflow-x-auto` native):
  `<ScrollArea orientation="both">` dengan pembungkus `<div class="min-w-fit">`
  (atau `-mx-3 min-w-fit` untuk baris ber-`list-row-px-3`). Scrollbar custom
  frappe-ui, bisa digeser dua sumbu. Supaya hover baris tidak terpotong di
  kiri: pindahkan padding horizontal ke `viewport-class` dan beri root
  ScrollArea margin negatif senilai padding halaman (mis. `-mx-5` +
  `viewport-class="px-5 pb-1"`, dalam `-mx-3 min-w-fit`, baris
  `list-row-px-3`).
- **List page tinggi penuh di atas paginator.** Di halaman list, `ScrollArea`
  memakai `h-full min-h-0` di dalam area `flex-1` (container
  `flex min-h-[calc(100dvh-...)] flex-col`), paginator `shrink-0` di bawah.
  Scrollbar/area scroll tetap di bawah, tepat di atas pagination, walau baris
  sedikit. Header list tetap `sticky top-0` di dalam scrollport.
- **List halaman tidak resizable.** Header kanonik `ListHeaderCell` polos
  (`relative` hanya dipakai saat ada handle), `list-gap-0 list-row-px-3`,
  `row-height 48`, kolom tetap `base/md/lg`. Drag-resize hanya untuk tabel
  laporan dan grid form.
- **Tabel laporan resizable.** `ColumnResizeHandle` + `ColumnWidths`, header
  sticky `bg-surface-base`, `row-height 40`, `list-gap-4 list-row-px-3`,
  `tabular-nums`, `ScrollArea both` + `min-w-fit`; scroll view `flex-1`
  sehingga scrollbar di atas pagination.
- **Grid form resizable.** Wrapper `rounded-6 border border-outline-gray-1`,
  `ScrollArea orientation="both"` + `min-w-fit`, `list-gap-2 list-row-px-0
  text-base`, sel header `relative min-w-0 items-center self-stretch px-3
  [&>span]:min-w-0`, sel baris `px-1 self-center`, `row-height 48`,
  `divider="full"`, `FormLabel` label tabel (required) di atas wrapper. Width
  per kolom via `ColumnWidths` per halaman.
- **Kolom nominal butuh ruang.** Track kolom angka minimal
  `minmax(8.5rem,1fr)` (tabel detail/laporan) atau `minmax(7.5rem,1fr)` (grid
  form); box angka memakai `whitespace-nowrap overflow-hidden tabular-nums`
  agar nominal tidak keluar kotak. Hindari `minmax(0,...)` pada kolom angka.
- **Total tabel.** Jangan tampilkan total satu sisi saja. Bila ada total,
  tampilkan pasangannya sebagai stack vertikal (label kecil `text-p-xs
  text-ink-gray-5`, nominal `text-p-sm-medium text-ink-gray-8 tabular-nums`)
  sejajar di bawah kolom angka masing-masing, di dalam area `min-w-fit` yang
  ikut scroll. Bila tidak perlu, hilangkan total dari list.
- **Tipografi judul list.** `shared/components/ListHead.vue` memasang
  `text-sm-medium` pada sel header (13px/500, `text-ink-gray-5`);
  `ListHeaderCellSort` tetap dipakai untuk kolom sortable resmi.
- **Teks baris tidak semuanya bold.** Judul utama cukup
  `<span class="truncate">` yang mewarisi warna row; kolom sekunder memakai
  `truncate text-p-sm text-ink-gray-5`. Hindari
  `text-base-medium text-ink-gray-8` di sel list.
- **Label status berulang.** Jangan menambah label "normal" untuk setiap baris;
  tampilkan penanda hanya untuk kondisi khusus (mis. warna warning pada nomor +
  tooltip arti), baris biasa tampil tanpa label tambahan.
- **Tabel detail memakai gaya input read-only** (lihat bawah), bukan span polos.

### Sel editable vs readable

- **Kotak read-only (disabled input):** `flex h-8 w-full min-w-0 items-center
  rounded-4 border border-transparent bg-surface-gray-1 px-2.5 text-base
  leading-tighter text-ink-gray-5`; angka `justify-end tabular-nums
  whitespace-nowrap overflow-hidden`. Untuk penanda readable tambah
  `transition-colors hover:bg-surface-gray-2`.
- **Input editable dalam grid:** `TextInput`/`Select`/`Combobox`
  `variant="ghost" size="md"` (tinggi 32px, latar transparan). Angka:
  `type="text" inputmode="decimal"`, placeholder = nama kolom, sanitasi hanya
  digit + satu titik, blokir huruf non-numeric, `select()` saat focus, rata
  kanan `tabular-nums`.
- **Nilai sisi/enum ditampilkan teks penuh** (terlokalisasi) di kotak
  read-only, bukan badge singkatan berwarna.
- **Detail read-only memakai komponen form create/edit** dalam keadaan
  `disabled` (`FormControl`, `Select`, `DatePicker`, `FormLabel`) di dalam
  `FormSection`, lengkap dengan tanda `*` untuk field yang wajib saat
  create/edit. Hindari `<dl>`/card ringkasan.
- **Label DatePicker wajib `FormLabel`** (13px `text-ink-gray-6`), bukan
  `FieldLabel` manual di `div.space-y-1.5` (mewarisi 16px, tidak simetris).
- **FormSection collapsible.** Section bertitle memakai `Accordion`
  (`frappe-ui/experimental`) ? header jadi trigger dengan chevron, default
  terbuka; section tanpa title / dengan `#actions` tetap header biasa.
- **Panel samping kontekstual (bukan overlay).** Route memakai
  `meta.scroll = false`, root `flex min-h-0 flex-1`: konten utama
  `ScrollArea flex-1`, panel `aside w-[380px] shrink-0 border-s
  border-outline-gray-1 bg-surface-base` (mobile boleh fixed full-screen).
  Header panel `h-12` + tombol tutup; isi grup `Accordion` + `List` rows +
  `Badge` ringkasan.
- **Tooltip wajib import eksplisit.** `Tooltip` dari `frappe-ui` tidak global;
  lupa import membuat `<tooltip>` mentah tanpa fungsi.

### Form & konfirmasi

- **Field turunan/read-only.** Nilai turunan ditampilkan read-only; hanya nilai
  yang memang diinput user yang editable (`ghost md`, label required). Jangan
  sediakan tambah/hapus manual untuk identifier yang diturunkan dari aturan
  otomatis; `canSave` menunggu semua nilai wajib terisi.
- **Mode ringkas vs rinci.** Mode ringkas menyembunyikan kolom turunan lanjutan
  dan menormalkan nilai default; mode rinci menampilkan kolom turunan + detail
  field terkait. Grid berpasangan default minimal 2 baris (`min-rows=2`).
- **Grid entri berbasis pilihan awal.** Setelah pilihan awal dipilih, baris
  muncul otomatis dengan referensi terisi (Combobox hanya untuk yang belum
  terisi); input nilai ada di kolom yang sesuai dan terikat satu nilai;
  field turunan read-only; footer total di bawah tabel.
- **Ringkasan total berulang dihapus.** Bila validasi gagal saat simpan (mis.
  tidak balance), tampilkan error toast yang menjelaskan, bukan mengunci tombol
  tanpa pesan.
- **Semua aksi simpan/posting punya dialog konfirmasi** (`dialog.confirm`)
  memakai key i18n bersama untuk konfirmasi simpan/post (bukan string literal);
  tombol konfirmasi = label aksi. Aksi hapus/void tetap memakai dialog
  danger/confirm masing-masing.
- **Hint field:** "hint di dalam" = `placeholder` input; hint di bawah = prop
  `description`; penjelasan panjang = `FieldTooltip`. Hindari duplikasi teks
  yang sama di tooltip + description sekaligus.

### Laporan, filter, & navigasi

- **Filter segmented = `TabButtons`** (tipe field `tabs` pada filter laporan),
  ditempatkan **pertama** sebelum filter dasar (mis. basis laporan), di
  desktop dan sheet filter mobile. Chip filter memakai label opsi
  terlokalisasi.
- **Filter laporan lain tetap pill Select**, tanggal pakai
  `DatePicker`/`DateRangePicker`; chip filter aktif menampilkan label
  terlokalisasi.
- **Navigasi berkelompok (group).** Group adalah item `NavItem` dengan
  `children`; header group berupa tombol `h-7 w-full rounded-4 px-2
  hover:bg-surface-gray-2` berisi ikon group + label normal (`text-sm
  leading-tighter text-ink-gray-6`) + chevron. **Submenu tanpa ikon**, selebar
  item, teks sejajar judul group (`SidebarItem class="[&>a]:pl-6"` desktop,
  `ps-7` mobile). Filter role rekursif: child admin disaring, group kosong
  disembunyikan. Group laporan tetap group terpisah dari group operasional bila
  diminta.
- **Indikator nilai.** Nilai dapat diikuti penanda arah/status terlokalisasi
  sesuai konfigurasi; kolom nilai cukup lebar (`w-40` utuh), `tabular-nums`.
- **Checkbox/Switch vertikal.** Bila diminta label di atas kontrol: Checkbox
  `class="[&>div]:flex-col-reverse [&>div]:items-start [&>div]:gap-1"` (label
  atas, kotak bawah); Switch `class="[&>div]:flex-col [&>div]:items-start
  [&>div]:justify-start [&>div]:gap-y-1.5"`. Grup toggle sebaris memakai
  `flex flex-wrap items-start gap-6` atau grid 2 kolom untuk tiap kontrol.

## 3. Drift checklist (❌ → ✅)

| ❌ Anti-pattern | ✅ Kanon |
|---|---|
| native `<button>` / `<input>` / `<select>` / `<textarea>` / `<label>` interaktif | komponen frappe — lihat Aturan #0 |
| `aria-label` attr di `<Button>` | prop `label` (attr ditimpa `undefined`) |
| `rounded`, `rounded-sm/md/lg/xl/2xl` | `rounded-1…8` |
| `text-h1`…`text-h6` (tak ada di preset) | `text-<size>` / `text-<size>-<weight>` |
| `text-base font-medium` / `font-semibold` lepas | token gabung `text-base-medium` |
| weight `black` | di-drop dari library — jangan tulis |
| teks paragraf pakai `text-<size>` (LH 1.35) | `text-p-<size>` (LH 1.5–1.6) |
| `focus:ring-2` / `focus-visible:ring` per komponen | andalkan global outline; retheme via `focus-ring-<color>` |
| `toast.success('x', { duration: 5 })` | `{ duration: 5000 }` (default 4000) |
| `<Dialog v-model="show">` | `<Dialog v-model:open="show">` |
| `DialogAction.onClick: () => (x.open = false)` (return nilai) | block body → return `void` |
| `<label>` manual di sekitar input | props `label` / `description` / `error` / `required` |
| `placement` (selection/popover) | `side` + `align` |
| `{ group, items }` (menu) | `{ group, options }` |
| `icon: { name: 'trash-2', theme: 'red' }` (config blob) | `icon: 'lucide-trash-2'` (string) |
| `Popover` `#trigger` + `@click="toggle"` | `#trigger` as-child, tanpa `@click` |
| `triggerClass` / `popoverClass` (class-injection) | slot + hook `data-slot="…"` |
| warna arbitrer `text-[#...]` padahal ada token | ramp (`text-ink-*`, `bg-surface-*`, `border-outline-*`) |
| `` `lucide-${x}` `` (template literal) | literal string atau whitelist |
| `List` + paginator terpisah oleh `space-y-4` (pagination mengambang) | bungkus di **satu `<div>` polos** |
| per-page `Select` di toolbar | `ListPaginator` menangani jumlah per halaman |
| header list berupa blok abu-abu `rounded-t-6` | `ListHead` sticky transparan (`bg-surface-base`) |
| `list-gap-*` > 0 pada `List` (header subgrid menyusut, `#` terpotong) | `list-gap-0`, verifikasi lebar track di DevTools |
| kontrol ikon-only / status / teks ter-truncate tanpa tooltip | `Button` prop `tooltip`, elemen lain `<Tooltip :text>` dengan teks i18n |
| `pt-*` di container halaman list (list header tidak menempel ke shell header) | tanpa padding atas; list header flush |
| `meta.scroll = false` demi footer di bawah | container `min-h-[calc(100dvh-…)] flex flex-col`; scroll tetap `true` |
| panel filter membuka dengan baris default | keadaan awal kosong (`No filters selected`) |
| view me-render `<h1>` judul route lagi | judul hanya di `AppPageHeader` (h1 desktop + title mobile) |
| halaman aktif paginasi `solid` dark / theme warna (`blue` dsb) | `subtle` gray + `data-state="active"` |
| action header hanya di slot default (hilang di mobile) / label visible di mobile | desktop `Export` subtle → `Filter` subtle → primary `solid`; mobile icon-only `ghost` via `#suffix` |
| `Select`/`Combobox` di dalam `Popover` default (panel menutup saat menu dibuka) | `:dismissible="false"` + close eksplisit (X/trigger/Apply/Clear), atau pakai `Dialog` |
| filter/export/search di toolbar list | aksi di header halaman (§2b); search lewat command palette shell |
| chip filter di dalam toolbar | baris chip terpisah di atas list |
| komponen frappe dipakai tanpa import (mengandalkan registrasi global) | import eksplisit dari `frappe-ui` — tidak ada registrasi global di rc.2 |
| submit `outline` / aksi sekunder `solid` (bobot tombol tidak konsisten) | submit/create `solid`; sekunder `outline`/`ghost`; dismiss preview `subtle` |
| card wrapper (`PanelCard`) di halaman detail | konten langsung di container `max-w-[940px]` |
| halaman detail dengan toggle lihat/edit atau dialog preview dulu | klik baris → halaman detail langsung editable |
| section form bertumpuk tanpa pemisah | wrapper `divide-y divide-outline-gray-1` |
| input `Password` `sm`/`subtle` di antara field `md`/`outline` | `size="md" variant="outline"` |
| menu header kosong / aksi palsu | hanya aksi nyata (print, view, actions, save) |
| label badge `appRole` nilai mentah (`admin`/`user`) | label terlokalisasi `roleAdmin`/`roleUser` |
| nav item tidak aktif di halaman anak | `NavItem.activeNames` + helper `isNavActive` di shell |
| `items-baseline` di sel list (teks melayang) | `items-center` |
| sel `max-md:hidden` tapi `columns.base` masih menghitungnya (grid pecah di mobile) | jumlah track `base` = jumlah sel visible |
| `px-3` manual di `ListHead`/`ListRow` | `list-row-px-3` di `<List>` |
| loading list dengan card wrapper | `ListState` — Spinner `flex justify-center py-10` tanpa card |
| empty state hanya teks tanpa aksi/deskripsi | `ListState`: ikon lingkaran + deskripsi + aksi create/clear |
| tabel lebar pakai `div.overflow-x-auto` native / scrollbar tidak terlihat | `ScrollArea orientation="both"` + `min-w-fit`; list page `h-full min-h-0` agar scrollbar di atas paginator |
| list halaman diberi drag-resize | list tetap header polos non-resizable; resizable hanya laporan & grid form |
| total hanya satu sisi/kolom di list | hilangkan total list, atau tampilkan pasangannya vertikal di bawah kolom masing-masing |
| sel list pakai `text-base-medium text-ink-gray-8` | judul `<span class="truncate">`, kolom sekunder `text-p-sm text-ink-gray-5` |
| nilai read-only tabel berupa span polos | kotak disabled-input `h-8 rounded-4 bg-surface-gray-1 text-ink-gray-5`, hover `bg-surface-gray-2` |
| input angka grid `type="number"` tanpa sanitasi | `type="text" inputmode="decimal"`, sanitize digit/titik, right align `tabular-nums` |
| nilai enum/sisi ber-badge singkatan berwarna di grid | teks penuh terlokalisasi di kotak read-only |
| kolom nominal `minmax(0,...)` / teks meluber | track min width + `whitespace-nowrap overflow-hidden tabular-nums` |
| `FormSection` statis / judul tidak bisa ditutup | `Accordion` collapsible default terbuka untuk section bertitle |
| detail read-only memakai `<dl>`/card ringkasan | komponen form create/edit `disabled` + `FormSection` + bintang required |
| label DatePicker pakai `FieldLabel` manual | `FormLabel` frappe-ui (13px) |
| field turunan/variabel selalu tampil / nama bisa diedit | tampil hanya jika dipakai aturan; nama read-only, nilai wajib, tanpa add/remove |
| simpan/posting tanpa konfirmasi | `dialog.confirm` dengan key i18n konfirmasi simpan/post bersama |
| periodicity report berupa `Select` dan di bawah Based On | `TabButtons` segments, tampil pertama, mobile ikut |
| submenu sidebar memakai ikon / group tanpa ikon | ikon hanya di header group; child tanpa ikon + indent |
| panel kontekstual sebagai overlay/Teleport | side panel dalam layout halaman (`meta.scroll=false`, `ScrollArea flex-1` + `aside`) |
| checkbox/switch horizontal saat diminta vertikal | Checkbox `[&>div]:flex-col-reverse ...`, Switch `[&>div]:flex-col ...` (label di atas) |
| `Card` / `ListView` / `Input` / `Autocomplete` (tidak ada di rc.2) | komponen yang memang ada — cek `types.ts` |

---

## 4. Verifikasi visual

1. Jalankan `yarn dev` (`:5173`) di `frontend/`.
2. Cek dark mode juga — token semantic sudah theme-aware, jadi cukup cek
   `data-theme` dan pastikan teks tetap terbaca.
3. Untuk nilai yang presisi (letter-spacing, border-radius), pakai
   `getComputedStyle()` di DevTools — lebih akurat dari screenshot.

---

## Referensi

- Token: `frontend/node_modules/frappe-ui/tailwind/tokens/{typography,radius,effects,colors}.js`
- Utilitas Tailwind: `frontend/node_modules/frappe-ui/tailwind/plugin.js`
- Kontrak komponen: `frontend/node_modules/frappe-ui/src/components/<Name>/types.ts`
- Kode acuan repo: `frontend/src/features/auth/views/LoginView.vue` (form +
  layout), `frontend/src/features/dashboard/views/DashboardView.vue` (panel +
  badge),   `frontend/src/app/AppShell.vue` (shell, sidebar, dropdown menu),
  `frontend/src/features/account/views/UsersView.vue` + `frontend/src/shared/components/ListState.vue` (list kanonik),
  `frontend/src/shared/shell/search/SearchPalette.vue` (command palette),
  `frontend/src/shared/components/{FilterDropdown,ExportDialog,EditPanel,FormSection}.vue`
  (filter/export/panel edit), `frontend/src/features/account/views/UserDetailView.vue`
  (detail page langsung editable).
- Skill lain: `.claude/skills/wiring/SKILL.md`.
