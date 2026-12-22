-- Query analisis SCM Jamu Madura (SQLite). Setiap blok "-- name:" dijalankan oleh analysis.py.
-- Tanggal acuan "hari ini" = 2026-12-21.

-- name: q01_monthly_production
SELECT strftime('%Y-%m', tanggal) AS bulan,
       COUNT(*)                                        AS batch,
       ROUND(SUM(rencana_liter), 0)                    AS rencana_liter,
       ROUND(SUM(hasil_liter), 0)                      AS hasil_liter,
       ROUND(100.0 * SUM(hasil_liter) / SUM(rencana_liter), 1) AS yield_pct,
       SUM(delay_hari > 0)                             AS batch_tertunda
FROM production_batches
WHERE status <> 'dibatalkan'
GROUP BY bulan ORDER BY bulan;

-- name: q02_stockout_by_material
SELECT m.nama AS bahan,
       SUM(s.stockout_flag)                              AS hari_stockout,
       ROUND(100.0 * SUM(s.stockout_flag) / COUNT(*), 1) AS persen_hari,
       m.stok_minimum
FROM stock_daily s JOIN raw_materials m ON m.id = s.material_id
GROUP BY m.id ORDER BY hari_stockout DESC;

-- name: q03_batch_delay_by_product
SELECT p.nama AS produk, COUNT(*) AS batch,
       SUM(b.delay_hari > 0) AS tertunda,
       ROUND(100.0 * SUM(b.delay_hari > 0) / COUNT(*), 1) AS persen_tertunda,
       ROUND(AVG(CASE WHEN b.delay_hari > 0 THEN b.delay_hari END), 1) AS rata_hari_tunda
FROM production_batches b JOIN products p ON p.id = b.product_id
GROUP BY p.id ORDER BY persen_tertunda DESC;

-- name: q04_supplier_scorecard
WITH avg_price AS (            -- harga rata-rata per bahan sebagai pembanding
  SELECT material_id, AVG(harga_satuan) AS p FROM purchase_orders GROUP BY material_id)
SELECT s.nama AS supplier, COUNT(*) AS jumlah_po,
       ROUND(AVG(julianday(po.tgl_terima) - julianday(po.tgl_pesan)), 2)  AS lead_time_aktual,
       ROUND(AVG(julianday(po.tgl_janji)  - julianday(po.tgl_pesan)), 2)  AS lead_time_janji,
       ROUND(100.0 * AVG(po.tgl_terima <= po.tgl_janji), 1)               AS tepat_waktu_pct,
       ROUND(100.0 * (1 - SUM(po.qty_diterima) / SUM(po.qty_pesan)), 2)   AS reject_pct,
       ROUND(AVG(po.skor_kualitas), 1)                                    AS skor_kualitas,
       ROUND(AVG(po.harga_satuan / ap.p), 3)                              AS indeks_harga
FROM purchase_orders po
JOIN suppliers s ON s.id = po.supplier_id
JOIN avg_price ap ON ap.material_id = po.material_id
GROUP BY s.id ORDER BY tepat_waktu_pct DESC;

-- name: q05_supplier_wsm
-- Weighted Sum Method (SRS F-26) dihitung dari data transaksi nyata, bobot dari tabel evaluation_criteria.
WITH base AS (
  SELECT po.supplier_id,
         AVG(po.harga_satuan / ap.p)                                  AS harga,
         AVG(po.skor_kualitas)                                        AS kualitas,
         AVG(julianday(po.tgl_terima) - julianday(po.tgl_pesan))      AS lead_time,
         AVG(po.tgl_terima <= po.tgl_janji)                           AS ketepatan_kirim
  FROM purchase_orders po
  JOIN (SELECT material_id, AVG(harga_satuan) p FROM purchase_orders GROUP BY material_id) ap
    ON ap.material_id = po.material_id
  GROUP BY po.supplier_id),
norm AS (
  SELECT supplier_id,
         MIN(harga) OVER ()           / harga           AS n_harga,            -- cost
         kualitas / MAX(kualitas) OVER ()               AS n_kualitas,         -- benefit
         MIN(lead_time) OVER ()       / lead_time       AS n_lead_time,        -- cost
         ketepatan_kirim / MAX(ketepatan_kirim) OVER () AS n_ketepatan_kirim   -- benefit
  FROM base),
w AS (
  SELECT MAX(CASE WHEN nama_kriteria='harga'           THEN bobot END) AS wh,
         MAX(CASE WHEN nama_kriteria='kualitas'        THEN bobot END) AS wk,
         MAX(CASE WHEN nama_kriteria='lead_time'       THEN bobot END) AS wl,
         MAX(CASE WHEN nama_kriteria='ketepatan_kirim' THEN bobot END) AS wt
  FROM evaluation_criteria)
SELECT RANK() OVER (ORDER BY wh*n_harga + wk*n_kualitas + wl*n_lead_time + wt*n_ketepatan_kirim DESC) AS peringkat,
       s.nama AS supplier,
       ROUND(wh*n_harga + wk*n_kualitas + wl*n_lead_time + wt*n_ketepatan_kirim, 3) AS skor_wsm
FROM norm n JOIN suppliers s ON s.id = n.supplier_id, w
ORDER BY peringkat;

-- name: q06_material_price_trend
SELECT strftime('%Y-%m', po.tgl_pesan) AS bulan, m.nama AS bahan,
       ROUND(AVG(po.harga_satuan), 0) AS harga_rata2
FROM purchase_orders po JOIN raw_materials m ON m.id = po.material_id
GROUP BY bulan, m.id ORDER BY m.id, bulan;

-- name: q07_weekly_demand
SELECT strftime('%Y-%W', tgl_kirim) AS minggu, MIN(tgl_kirim) AS mulai,
       SUM(qty_botol) AS botol,
       ROUND(SUM(qty_botol * harga_satuan) / 1e6, 2) AS omzet_juta
FROM shipments GROUP BY minggu ORDER BY minggu;

-- name: q08_product_margin
-- Margin bahan baku per botol: harga jual dikurangi biaya bahan (harga PO rata-rata x resep).
WITH mat_price AS (SELECT material_id, AVG(harga_satuan) AS hrg FROM purchase_orders GROUP BY material_id),
cost AS (
  SELECT r.product_id, SUM(r.kg_per_liter * mp.hrg) * 0.25 AS biaya_bahan_per_botol
  FROM recipes r JOIN mat_price mp ON mp.material_id = r.material_id GROUP BY r.product_id)
SELECT p.nama AS produk, p.harga_jual,
       ROUND(c.biaya_bahan_per_botol, 0) AS biaya_bahan,
       ROUND(100.0 * (p.harga_jual - c.biaya_bahan_per_botol) / p.harga_jual, 1) AS margin_bahan_pct,
       SUM(s.qty_botol) AS botol_terkirim,
       ROUND(SUM(s.qty_botol * s.harga_satuan) / 1e6, 1) AS omzet_juta
FROM products p JOIN cost c ON c.product_id = p.id
JOIN shipments s ON s.product_id = p.id
GROUP BY p.id ORDER BY margin_bahan_pct DESC;

-- name: q09_distributor_pareto
WITH rev AS (
  SELECT d.nama AS distributor, d.kota, SUM(s.qty_botol * s.harga_satuan) AS omzet
  FROM shipments s JOIN distributors d ON d.id = s.distributor_id GROUP BY d.id)
SELECT distributor, kota, ROUND(omzet / 1e6, 1) AS omzet_juta,
       ROUND(100.0 * omzet / SUM(omzet) OVER (), 1) AS porsi_pct,
       ROUND(100.0 * SUM(omzet) OVER (ORDER BY omzet DESC) / SUM(omzet) OVER (), 1) AS kumulatif_pct
FROM rev ORDER BY omzet DESC;

-- name: q10_distributor_payment
SELECT d.nama AS distributor, d.kota, d.termin_hari,
       COUNT(*) AS pengiriman_lunas,
       ROUND(AVG(julianday(s.tgl_bayar) - julianday(s.tgl_terima)), 1) AS rata_hari_bayar,
       ROUND(100.0 * AVG(s.tgl_bayar > s.jatuh_tempo), 1) AS telat_pct
FROM shipments s JOIN distributors d ON d.id = s.distributor_id
WHERE s.tgl_bayar IS NOT NULL
GROUP BY d.id ORDER BY telat_pct DESC;

-- name: q11_receivable_aging
WITH open_inv AS (
  SELECT s.id, d.nama AS distributor,
         s.qty_botol * s.harga_satuan - s.jumlah_dibayar AS sisa,
         julianday('2026-12-21') - julianday(s.jatuh_tempo) AS hari_lewat
  FROM shipments s JOIN distributors d ON d.id = s.distributor_id
  WHERE s.tgl_terima IS NOT NULL AND s.tgl_bayar IS NULL)
SELECT CASE WHEN hari_lewat <= 0  THEN '1. Belum jatuh tempo'
            WHEN hari_lewat <= 30 THEN '2. Lewat 1-30 hari'
            WHEN hari_lewat <= 60 THEN '3. Lewat 31-60 hari'
            ELSE '4. Lewat >60 hari' END AS umur_piutang,
       COUNT(*) AS invoice, ROUND(SUM(sisa) / 1e6, 2) AS sisa_juta
FROM open_inv GROUP BY umur_piutang ORDER BY umur_piutang;

-- name: q12_receivable_by_distributor
SELECT d.nama AS distributor, d.kota, COUNT(*) AS invoice_terbuka,
       ROUND(SUM(s.qty_botol * s.harga_satuan - s.jumlah_dibayar) / 1e6, 2) AS sisa_juta
FROM shipments s JOIN distributors d ON d.id = s.distributor_id
WHERE s.tgl_terima IS NOT NULL AND s.tgl_bayar IS NULL
GROUP BY d.id ORDER BY sisa_juta DESC LIMIT 5;

-- name: q13_delivery_by_city
SELECT d.kota, COUNT(*) AS pengiriman,
       ROUND(AVG(julianday(s.tgl_terima) - julianday(s.tgl_kirim)), 2) AS rata_hari_transit,
       ROUND(100.0 * AVG(s.status = 'tertunda'), 1) AS tertunda_pct
FROM shipments s JOIN distributors d ON d.id = s.distributor_id
WHERE s.tgl_terima IS NOT NULL GROUP BY d.kota ORDER BY rata_hari_transit DESC;

-- name: q14_kpi
SELECT (SELECT ROUND(SUM(qty_botol * harga_satuan) / 1e6, 1) FROM shipments)         AS omzet_juta,
       (SELECT SUM(qty_botol) FROM shipments)                                         AS botol_terkirim,
       (SELECT COUNT(*) FROM production_batches WHERE status <> 'dibatalkan')         AS batch_selesai,
       (SELECT ROUND(SUM(hasil_liter), 0) FROM production_batches)                    AS total_liter,
       (SELECT SUM(stockout_flag) FROM stock_daily)                                   AS hari_stockout_total,
       (SELECT COUNT(*) FROM purchase_orders)                                         AS total_po;
