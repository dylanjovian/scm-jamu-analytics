# Temuan analisis: SCM Jamu Madura, Januari sampai Desember 2026

> Semua angka berasal dari data simulasi (`generate_data.py`). Pola di bawah memang sengaja ditanam di generator,
> jadi nilai latihan ini ada pada cara menemukannya dan merumuskan rekomendasinya, bukan pada angkanya.

**Gambaran umum:** omzet Rp 1.145,3 juta, 200.447 botol terkirim, 453 batch selesai (50.708 liter), 182 PO bahan baku.

## 1. Kekurangan bahan baku tidak acak, dan memburuk di akhir tahun

- Total 260 hari-bahan mengalami stockout. Puncaknya Februari (45), Agustus (34), November (43), dan Desember (40).
- Rata-rata stok bahan turun dari sekitar 93 kg (September) menjadi 47 kg (Desember).
- Titik pemesanan ulang sama dengan stok minimum yang tetap, padahal permintaan naik sepanjang tahun.
- **Rekomendasi:** ganti titik pesan menjadi dinamis, yaitu rata-rata pemakaian harian dikali (lead time + stok pengaman), dihitung ulang tiap bulan.
- **Dampak ke produksi:** 24,3% batch tertunda, dan Desember paling parah (32 dari 36 batch).

## 2. Jahe merah: satu bahan, satu supplier lambat

- Jahe merah stockout 70 hari (19,8% hari), tertinggi di antara semua bahan. Sebanyak 39,4% batch Jahe Merah tertunda.
- Dari 24 PO jahe merah, 20 jatuh ke Tani Makmur Bangkalan dengan lead time rata-rata 6,5 hari.

## 3. Pemilihan supplier berdasarkan harga termurah merugikan

| Supplier | Porsi PO | Tepat waktu | Reject | Peringkat WSM |
|---|---|---|---|---|
| Tani Makmur Bangkalan | 47,3% | 59% | 8,0% | 6 (terakhir) |
| CV Tani Sumenep | 6,6% | 75% | 3,2% | 1 |

- Supplier termurah menerima hampir separuh PO, padahal peringkat WSM-nya paling bawah.
- Skor WSM dihitung dari data transaksi dengan bobot di tabel `evaluation_criteria` (SRS F-26).
- **Catatan:** Koperasi Pamekasan hanya punya 6 PO dan Toko Rempah Surabaya 5 PO. Skor mereka belum bisa dianggap stabil.
- **Rekomendasi:** bagi pesanan antara 2 supplier teratas berdasarkan WSM, dan hitung ulang skor tiap kuartal.

## 4. Piutang: separuh pembayaran telat, dan yang telat justru pelanggan terbesar

- 51,1% pembayaran lunas melewati jatuh tempo.
- Surabaya Jamu Center (distributor terbesar, 15,1% omzet) rata-rata membayar 41,5 hari padahal termin 30 hari, dengan 77,7% pembayaran telat.
- CV Madura Herbal membayar rata-rata 31 hari untuk termin 21 hari. Toko Sari Rempah 26,8 hari untuk termin 14 hari.
- Piutang terbuka Rp 64,7 juta. Rp 16,0 juta (23 invoice) sudah lewat jatuh tempo. Tiga distributor teratas memegang Rp 39,2 juta (61%).
- **Rekomendasi:** pengingat otomatis H-3 jatuh tempo untuk distributor dengan riwayat telat di atas 50%, dan tinjau ulang termin 30 hari.

## 5. Omzet terkonsentrasi

- 7 dari 12 distributor menyumbang 79,7% omzet. Dua distributor Surabaya saja 29,2%.
- Pengiriman ke Surabaya paling lama (rata-rata 3,3 hari, Pamekasan 1,95 hari).

## 6. Produk terlaris bukan yang paling menguntungkan

- Beras Kencur dan Kunyit Asam adalah 50,3% volume dan omzet terbesar (Rp 282,1 juta dan Rp 268,8 juta).
- Margin bahan baku keduanya paling rendah (63,3% dan 63,7%), dibanding Sinom 76,6%.
- Ini margin bahan saja, belum termasuk tenaga kerja, kemasan, dan distribusi.
- **Rekomendasi:** uji kenaikan harga kecil pada dua produk itu, karena harga bahan (kencur, kunyit) paling fluktuatif.

## 7. Permintaan dan efisiensi

- Permintaan mingguan memuncak sekitar 5.500 botol saat Ramadan, lalu turun ke sekitar 2.700 setelah Lebaran. Penurunan ini harus diantisipasi dalam rencana stok.
- Rata-rata yield produksi naik dari 93,3% (Januari-Juni) menjadi 94,2% (Juli-Desember), selisih 0,9 poin. Perhitungan sederhana dari rata-rata bulanan.

## Kualitas data yang dibersihkan

6 baris duplikat PO dibuang dan 5 skor kualitas kosong diabaikan saat rata-rata dihitung (lihat `results/data_quality.csv`).
