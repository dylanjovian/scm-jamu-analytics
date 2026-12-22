-- Skema SQLite SCM Jamu Madura.
-- Dasarnya PDM pada SRS Team 6 (bab 5.2). Ditambah: recipes, batch_materials, purchase_orders,
-- stock_daily untuk kebutuhan analisis, dan FK shipments -> distributors/products yang belum ada di PDM.
PRAGMA foreign_keys = ON;

CREATE TABLE suppliers (
  id INTEGER PRIMARY KEY, nama TEXT NOT NULL, kota TEXT);

CREATE TABLE raw_materials (
  id INTEGER PRIMARY KEY, nama TEXT NOT NULL, satuan TEXT, stok_minimum REAL, qty_pesan_standar REAL);

CREATE TABLE material_supplier_catalog (
  id INTEGER PRIMARY KEY,
  supplier_id INTEGER NOT NULL REFERENCES suppliers(id),
  material_id INTEGER NOT NULL REFERENCES raw_materials(id),
  harga_satuan REAL NOT NULL, lead_time INTEGER, status_preferred INTEGER DEFAULT 0,
  UNIQUE (supplier_id, material_id));

CREATE TABLE products (
  id INTEGER PRIMARY KEY, nama TEXT NOT NULL, harga_jual REAL);

CREATE TABLE recipes (
  product_id INTEGER NOT NULL REFERENCES products(id),
  material_id INTEGER NOT NULL REFERENCES raw_materials(id),
  kg_per_liter REAL NOT NULL, PRIMARY KEY (product_id, material_id));

CREATE TABLE production_batches (
  id INTEGER PRIMARY KEY, tanggal DATE NOT NULL,
  product_id INTEGER NOT NULL REFERENCES products(id),
  rencana_liter REAL NOT NULL, hasil_liter REAL, status TEXT, delay_hari INTEGER DEFAULT 0);

CREATE TABLE batch_materials (
  id INTEGER PRIMARY KEY,
  batch_id INTEGER NOT NULL REFERENCES production_batches(id),
  material_id INTEGER NOT NULL REFERENCES raw_materials(id), qty_kg REAL NOT NULL);

CREATE TABLE purchase_orders (
  id INTEGER PRIMARY KEY,
  supplier_id INTEGER NOT NULL REFERENCES suppliers(id),
  material_id INTEGER NOT NULL REFERENCES raw_materials(id),
  tgl_pesan DATE NOT NULL, tgl_janji DATE, tgl_terima DATE,
  qty_pesan REAL, qty_diterima REAL, harga_satuan REAL, skor_kualitas REAL);

CREATE TABLE stock_daily (
  tanggal DATE NOT NULL, material_id INTEGER NOT NULL REFERENCES raw_materials(id),
  stok_akhir REAL, stockout_flag INTEGER DEFAULT 0, PRIMARY KEY (tanggal, material_id));

CREATE TABLE distributors (
  id INTEGER PRIMARY KEY, nama TEXT NOT NULL, kota TEXT, termin_hari INTEGER);

CREATE TABLE shipments (
  id INTEGER PRIMARY KEY,
  distributor_id INTEGER NOT NULL REFERENCES distributors(id),
  product_id INTEGER NOT NULL REFERENCES products(id),
  batch_id INTEGER REFERENCES production_batches(id),
  qty_botol INTEGER NOT NULL, harga_satuan REAL NOT NULL,
  tgl_kirim DATE NOT NULL, tgl_terima DATE, status TEXT,
  jatuh_tempo DATE, tgl_bayar DATE, jumlah_dibayar REAL DEFAULT 0);

CREATE TABLE evaluation_criteria (
  id INTEGER PRIMARY KEY, nama_kriteria TEXT NOT NULL, tipe TEXT CHECK (tipe IN ('cost','benefit')), bobot REAL NOT NULL);

CREATE INDEX idx_ship_dist ON shipments(distributor_id, tgl_kirim);
CREATE INDEX idx_po_sup ON purchase_orders(supplier_id, material_id);
CREATE INDEX idx_stock_mat ON stock_daily(material_id, tanggal);
