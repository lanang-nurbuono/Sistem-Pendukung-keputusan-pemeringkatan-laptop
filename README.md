# SPK Pemeringkatan Laptop (Flask + TOPSIS)

## Struktur folder
    spk_laptop/
    ├── app.py              rute web
    ├── requirements.txt
    ├── modules/
    │   ├── dataset.py      impor Excel, penyimpanan, deteksi duplikat
    │   ├── transform.py    aturan transformasi dan validasi
    │   ├── topsis.py       rumus TOPSIS (berdiri sendiri)
    │   └── export.py       Excel, CSV, PDF
    ├── templates/          halaman HTML (base, 7 menu, form, detail, tabel, macro)
    ├── static/             style.css, app.js (grafik Chart.js, konfirmasi)
    └── data/               dibuat otomatis: asli.xlsx, dataset.json, config.json

## Instalasi (Python 3.10+)
Buka folder `spk_laptop` di VS Code, lalu buka Terminal.

Windows (PowerShell):

    py -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python app.py

macOS / Linux:

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python app.py

Buka http://127.0.0.1:5000. Hentikan dengan Ctrl+C.
Internet diperlukan untuk memuat Bootstrap dan Chart.js dari CDN.

## Urutan pemakaian
1. **Dataset Laptop**: impor .xlsx (sheet pertama, judul kolom di baris 1).
2. **Pengaturan**: pilih kolom nama laptop dan format angka.
3. **Kriteria dan Bobot**: tambahkan kriteria satu per satu.
4. **Transformasi Atribut**: tentukan aturan tiap kriteria.
5. **Perhitungan TOPSIS** dan **Hasil Ranking**: periksa lalu ekspor.

## Aturan data
- File asli disimpan utuh; tambah, edit, dan hapus hanya mengubah data kerja.
- Baris dengan data kosong atau tidak valid tidak dihitung dan tidak diisi otomatis.
- Duplikat (nama dan kolom kriteria sama) dilewati, kecuali diaktifkan di Pengaturan.
- "Ambil angka" menolak teks berisi lebih dari satu angka kecuali satuannya ditentukan.
  Untuk prosesor atau GPU (mis. i5-1235U), gunakan "Peta teks ke nilai".

## Verifikasi manual
r = x / √Σx², y = w·r, D± = √Σ(y − A±)², V = D⁻ / (D⁺ + D⁻).
Halaman Detail menampilkan substitusi angkanya. Ekspor Excel memuat nilai tiap tahap tanpa pembulatan.
