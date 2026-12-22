# Analisis Rantai Pasok UMKM Jamu Madura (Data Analyst)

Analisis atas data operasional simulasi Sistem SCM Jamu Madura: pengadaan bahan baku, produksi batch, stok,
distribusi, dan piutang. Skema mengikuti SRS dan RFP Team 6 (mata kuliah Penjaminan Mutu Perangkat Lunak).

**Penting:** data dibuat dengan simulasi (`generate_data.py`, seed 42), bukan data UMKM sebenarnya.
Pola seperti musim Ramadan, supplier lambat, dan distributor telat bayar ditanam sengaja.
Nilai proyek ini ada pada alur analisisnya, dan akan lebih kuat bila nanti dijalankan ulang di data nyata.

## Pertanyaan bisnis
1. Mengapa produksi sering tertunda, dan bahan apa penyebabnya?
2. Supplier mana yang paling layak diprioritaskan?
3. Distributor mana yang menyumbang omzet dan mana yang menahan kas?
4. Produk mana yang paling menguntungkan?

Jawaban lengkap ada di [FINDINGS.md](FINDINGS.md).

## Isi proyek
| Berkas | Fungsi |
|---|---|
| `generate_data.py` | Simulasi satu tahun operasional dan penulisan CSV serta SQLite |
| `sql/01_schema.sql` | Skema dengan primary key, foreign key, dan indeks |
| `sql/02_analysis.sql` | 14 query bernama (CTE, window function, WSM di SQL) |
| `analysis.py` | Cek kualitas data, menjalankan query, membuat grafik |
| `data/*.csv` | 12 tabel hasil simulasi |
| `results/*.csv`, `charts/*.png` | Keluaran analisis |

## Cara menjalankan
```bash
pip install pandas numpy matplotlib
python generate_data.py   # membuat data/ dan scm_jamu.sqlite
python analysis.py        # membuat results/ dan charts/
```

## Model data
Dasarnya PDM pada SRS bab 5.2. Tabel tambahan untuk analisis: `recipes`, `batch_materials`, `purchase_orders`, `stock_daily`.
Pada PDM SRS, `shipments` belum punya foreign key ke `distributors` dan `products`. Di sini kolom itu ditambahkan
karena tanpa itu piutang per distributor tidak bisa dianalisis.

## Asumsi dan keterbatasan
- Kebijakan pemesanan: titik pesan sama dengan stok minimum, supplier termurah dipilih 65% dari waktu.
- Margin produk hanya margin bahan baku, tanpa tenaga kerja, kemasan, dan distribusi.
- Beberapa supplier hanya punya 5 sampai 6 PO, jadi skor WSM-nya belum stabil.
- Tanggal acuan "hari ini" adalah 21 Desember 2026.

## Keterampilan yang ditunjukkan
SQL (CTE, window function, agregasi bersyarat), Python (pandas, matplotlib), pemodelan data relasional,
pembersihan data, analisis piutang dan rantai pasok, serta penyajian rekomendasi dari temuan.
