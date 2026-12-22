"""
Generator data simulasi SCM Jamu Madura (Januari - Desember 2026).

Skema mengikuti PDM pada SRS Team 6 dan menambah tabel transaksi yang dibutuhkan
untuk analisis (recipes, batch_materials, purchase_orders, stock_daily).
Semua angka adalah SIMULASI. Pola yang disisipkan (musim Ramadan, supplier lambat,
distributor telat bayar) bersifat sengaja agar ada hal untuk ditemukan analisis.

Jalankan: python generate_data.py
Hasil: data/*.csv dan scm_jamu.sqlite
"""
import random, sqlite3
from datetime import date, timedelta
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
random.seed(SEED); np.random.seed(SEED)
ROOT = Path(__file__).parent
START, END = date(2026, 1, 1), date(2026, 12, 20)
TODAY = date(2026, 12, 21)
BOTTLE_L = 0.25

# ---------------------------------------------------------------- master data
materials = [  # id, nama, stok_minimum, qty_pesan, harga_dasar/kg
    (1, "Jahe", 10, 20, 18000), (2, "Kunyit", 55, 130, 12000), (3, "Temulawak", 30, 70, 14000),
    (4, "Kencur", 25, 60, 30000), (5, "Sereh", 10, 22, 9000), (6, "Gula aren", 70, 160, 22000),
    (7, "Asam jawa", 35, 80, 16000), (8, "Jahe merah", 20, 48, 35000)]
materials = [(m[0], m[1], round(m[2] * 1.9), round(m[3] * 1.6), m[4]) for m in materials]
mat = {m[0]: dict(nama=m[1], min=m[2], qty=m[3], price=m[4]) for m in materials}

# id, nama, kota, lead_mean, lead_sd, kualitas, reject, faktor_harga
suppliers = [
    (1, "Koperasi Pamekasan", "Pamekasan", 2.5, 0.8, 93, 0.02, 1.08),
    (2, "CV Tani Sumenep", "Sumenep", 3.5, 1.2, 88, 0.03, 1.00),
    (3, "UD Madura Rempah", "Bangkalan", 5.5, 2.5, 82, 0.06, 0.92),
    (4, "UD Sampang Jaya", "Sampang", 4.0, 1.5, 85, 0.04, 0.97),
    (5, "Tani Makmur Bangkalan", "Bangkalan", 6.0, 3.0, 79, 0.08, 0.90),
    (6, "Toko Rempah Surabaya", "Surabaya", 2.0, 0.7, 90, 0.025, 1.15)]
sup = {s[0]: dict(nama=s[1], lm=s[3], ls=s[4], q=s[5], rej=s[6], f=s[7]) for s in suppliers}

catalog_map = {1: [1, 2, 4, 6], 2: [1, 2, 3, 5], 3: [2, 3, 4, 5], 4: [1, 3, 4, 6],
               5: [2, 3, 5, 6], 6: [1, 2, 3, 5], 7: [1, 4, 6], 8: [1, 3, 5]}
catalog_map = {m: s for m, s in catalog_map.items()}  # material -> suppliers

# id, nama, harga_jual/botol, bobot_permintaan
products = [(1, "Kunyit Asam", 5000, .30), (2, "Beras Kencur", 6000, .25), (3, "Temulawak", 5500, .15),
            (4, "Jahe Merah", 7500, .15), (5, "Sinom", 5000, .15)]
recipes = {1: {2: .25, 7: .12, 6: .10}, 2: {4: .15, 6: .12, 1: .05}, 3: {3: .30, 6: .08, 5: .03},
           4: {8: .20, 6: .10, 5: .04}, 5: {7: .10, 2: .05, 6: .10, 5: .02}}

# id, nama, kota, bobot, termin_hari, rata2 bayar (hari setelah terima), peluang telat besar, jarak transit
distributors = [
    (1, "Toko Jamu Sehat", "Pamekasan", 3.0, 14, 11, .05, (1, 2)),
    (2, "Agen Barokah", "Pamekasan", 2.5, 14, 13, .08, (1, 2)),
    (3, "UD Sumber Waras", "Sumenep", 2.5, 14, 15, .15, (2, 3)),
    (4, "Warung Jamu Bu Siti", "Sumenep", 1.5, 14, 12, .10, (2, 3)),
    (5, "CV Madura Herbal", "Bangkalan", 2.5, 21, 24, .30, (2, 3)),
    (6, "Toko Sari Rempah", "Bangkalan", 1.2, 14, 20, .25, (2, 3)),
    (7, "Agen Sampang Jaya", "Sampang", 2.0, 14, 14, .12, (1, 3)),
    (8, "Toko Bahagia", "Sampang", 1.0, 14, 17, .20, (1, 3)),
    (9, "Surabaya Jamu Center", "Surabaya", 4.0, 30, 33, .35, (2, 4)),
    (10, "Minimarket Nusantara", "Surabaya", 3.5, 30, 28, .20, (2, 4)),
    (11, "Kios Jamu Maju", "Pamekasan", 0.8, 7, 6, .02, (1, 2)),
    (12, "Reseller Online Madura", "Sumenep", 1.3, 7, 9, .10, (2, 3))]
dist = {d[0]: d for d in distributors}

RAMADAN_START, IDUL_FITRI = date(2026, 2, 18), date(2026, 3, 20)


def season(d):
    """Faktor permintaan: tren naik sepanjang tahun, lonjakan Ramadan, turun setelah Lebaran."""
    f = 1.0 + 0.25 * (d - START).days / 365
    if RAMADAN_START <= d < IDUL_FITRI:
        ramp = (d - RAMADAN_START).days / 30
        f *= 1.25 + 0.45 * ramp
    elif IDUL_FITRI <= d < IDUL_FITRI + timedelta(days=14):
        f *= 0.7
    if d.month in (10, 11, 12):
        f *= 1.12
    return f


def price_index(material_id, d):
    """Indeks harga bulanan: random walk kecil, kencur melonjak Juni-Agustus."""
    rng = np.random.RandomState(material_id * 100 + d.month)
    base = 1 + 0.015 * (d.month - 1) + rng.normal(0, 0.015)
    if material_id == 4 and d.month in (6, 7, 8):
        base *= 1.28
    if material_id == 2 and d.month in (2, 3):  # kunyit naik saat Ramadan
        base *= 1.12
    return base


# ---------------------------------------------------------------- simulasi harian
days = [START + timedelta(days=i) for i in range((END - START).days + 1)]
stock = {m: mat[m]["min"] * 2.0 for m in mat}
on_order = []  # (tgl_terima, po_index)
pos_rows, batch_rows, bm_rows, stock_rows = [], [], [], []
pending = []   # batch tertunda karena bahan kurang
batch_id = po_id = bm_id = 0
prod_w = [p[3] for p in products]

for d in days:
    # 1. penerimaan PO
    for arr, i in [x for x in on_order if x[0] == d]:
        stock[pos_rows[i]["material_id"]] += pos_rows[i]["qty_diterima"]
    on_order = [x for x in on_order if x[0] != d]

    # 2. produksi: batch baru hari ini + batch tertunda
    queue = list(pending); pending = []
    if d.weekday() != 6:  # libur hari Minggu
        n = np.random.poisson(1.25 * season(d))
        for _ in range(n):
            pid = random.choices([p[0] for p in products], weights=prod_w)[0]
            queue.append(dict(product_id=pid, rencana=int(np.random.uniform(70, 170)),
                              tgl_rencana=d, delay=0))
    blocked = set()
    for b in queue:
        need = {m: q * b["rencana"] * np.random.uniform(.97, 1.04) for m, q in recipes[b["product_id"]].items()}
        short = [m for m, q in need.items() if stock[m] < q]
        if short:
            b["delay"] += 1
            blocked.update(short)
            if b["delay"] <= 14:
                pending.append(b); continue
            # setelah 14 hari batch dibatalkan
            batch_id += 1
            batch_rows.append(dict(id=batch_id, tanggal=b["tgl_rencana"], product_id=b["product_id"],
                                   rencana_liter=b["rencana"], hasil_liter=0, status="dibatalkan", delay_hari=b["delay"]))
            continue
        batch_id += 1
        yld = np.clip(np.random.normal(.93 + (.015 if d.month >= 7 else 0), .025), .82, .99)
        hasil = round(b["rencana"] * yld, 1)
        batch_rows.append(dict(id=batch_id, tanggal=d, product_id=b["product_id"], rencana_liter=b["rencana"],
                               hasil_liter=hasil, status="selesai" if b["delay"] == 0 else "selesai_tertunda",
                               delay_hari=b["delay"], tgl_rencana=b["tgl_rencana"]))
        for m, q in need.items():
            stock[m] -= q; bm_id += 1
            bm_rows.append(dict(id=bm_id, batch_id=batch_id, material_id=m, qty_kg=round(q, 2)))

    # 3. pemesanan ulang: titik pesan = stok minimum (kebijakan manual saat ini)
    for m in mat:
        pipeline = sum(pos_rows[i]["qty_diterima"] for a, i in on_order if pos_rows[i]["material_id"] == m)
        if stock[m] + pipeline < mat[m]["min"]:
            cands = catalog_map[m]
            prices = [mat[m]["price"] * sup[s]["f"] for s in cands]
            # pemilik cenderung memilih yang termurah (65%), sisanya acak
            s = cands[int(np.argmin(prices))] if random.random() < .65 else random.choice(cands)
            lead = max(1, int(round(np.random.normal(sup[s]["lm"], sup[s]["ls"]))))
            qty = mat[m]["qty"]
            rej = np.clip(np.random.normal(sup[s]["rej"], .01), 0, .2)
            price = round(mat[m]["price"] * sup[s]["f"] * price_index(m, d) * np.random.uniform(.98, 1.02), -1)
            po_id += 1
            promised = d + timedelta(days=int(round(sup[s]["lm"])))
            pos_rows.append(dict(id=po_id, supplier_id=s, material_id=m, tgl_pesan=d, tgl_janji=promised,
                                 tgl_terima=d + timedelta(days=lead), qty_pesan=qty,
                                 qty_diterima=round(qty * (1 - rej), 1), harga_satuan=price,
                                 skor_kualitas=round(float(np.clip(np.random.normal(sup[s]["q"], 3), 55, 100)), 1)))
            on_order.append((d + timedelta(days=lead), len(pos_rows) - 1))

    for m in mat:
        stock_rows.append(dict(tanggal=d, material_id=m, stok_akhir=round(stock[m], 1),
                               stockout_flag=int(m in blocked or stock[m] < 3)))

# ---------------------------------------------------------------- pengiriman
ship_rows, sid = [], 0
dw = [x[3] for x in distributors]
prod_price = {p[0]: p[2] for p in products}
for b in batch_rows:
    if b["hasil_liter"] <= 0:
        continue
    bottles = int(b["hasil_liter"] / BOTTLE_L)
    parts = random.randint(2, 5)
    cuts = sorted(random.sample(range(1, bottles), parts - 1))
    qtys = [c - p for p, c in zip([0] + cuts, cuts + [bottles])]
    for q in qtys:
        did = random.choices([x[0] for x in distributors], weights=dw)[0]
        d_ = dist[did]
        ship = b["tanggal"] + timedelta(days=random.randint(1, 6))
        if ship > TODAY:
            continue
        transit = random.randint(*d_[7])
        late = random.random() < .08
        if late:
            transit += random.randint(3, 7)
        recv = ship + timedelta(days=transit)
        price = prod_price[b["product_id"]]
        amount = q * price
        due = recv + timedelta(days=d_[4])
        # perilaku bayar
        mean_pay = d_[5]
        pay_days = max(1, int(np.random.normal(mean_pay, 4)))
        if random.random() < d_[6]:
            pay_days += random.randint(15, 45)
        paid_date = recv + timedelta(days=pay_days)
        sid += 1
        if recv > TODAY:
            status = "dalam_perjalanan" if ship < TODAY else "disiapkan"
            recv_out, paid_date, paid_amt = None, None, 0
        else:
            status = "tertunda" if late else "terkirim"
            recv_out = recv
            if paid_date > TODAY:
                paid_date = None
                paid_amt = int(amount * .5) if random.random() < .12 else 0
            else:
                paid_amt = amount
        ship_rows.append(dict(id=sid, distributor_id=did, product_id=b["product_id"], batch_id=b["id"],
                              qty_botol=q, harga_satuan=price, tgl_kirim=ship, tgl_terima=recv_out, status=status,
                              jatuh_tempo=due if recv_out else None, tgl_bayar=paid_date, jumlah_dibayar=paid_amt))

# ---------------------------------------------------------------- tabel & kotoran data
po = pd.DataFrame(pos_rows)
batches = pd.DataFrame(batch_rows).drop(columns=["tgl_rencana"], errors="ignore")
batches["tanggal"] = pd.to_datetime(batches["tanggal"])
# masalah kualitas data yang disengaja (dibersihkan di analysis.py)
po.loc[po.sample(frac=.03, random_state=1).index, "skor_kualitas"] = np.nan
po = pd.concat([po, po.sample(6, random_state=2)], ignore_index=True)  # 6 baris duplikat

tables = {
    "suppliers": pd.DataFrame([dict(id=s[0], nama=s[1], kota=s[2]) for s in suppliers]),
    "raw_materials": pd.DataFrame([dict(id=m[0], nama=m[1], satuan="kg", stok_minimum=m[2], qty_pesan_standar=m[3])
                                   for m in materials]),
    "material_supplier_catalog": pd.DataFrame([
        dict(supplier_id=s, material_id=m, harga_satuan=round(mat[m]["price"] * sup[s]["f"], -1),
             lead_time=int(round(sup[s]["lm"])), status_preferred=int(s == min(c, key=lambda x: sup[x]["lm"])))
        for m, c in catalog_map.items() for s in c]),
    "products": pd.DataFrame([dict(id=p[0], nama=p[1], harga_jual=p[2]) for p in products]),
    "recipes": pd.DataFrame([dict(product_id=p, material_id=m, kg_per_liter=q) for p, r in recipes.items() for m, q in r.items()]),
    "production_batches": batches,
    "batch_materials": pd.DataFrame(bm_rows),
    "purchase_orders": po,
    "stock_daily": pd.DataFrame(stock_rows),
    "distributors": pd.DataFrame([dict(id=d[0], nama=d[1], kota=d[2], termin_hari=d[4]) for d in distributors]),
    "shipments": pd.DataFrame(ship_rows),
    "evaluation_criteria": pd.DataFrame([
        dict(id=1, nama_kriteria="harga", tipe="cost", bobot=.30), dict(id=2, nama_kriteria="kualitas", tipe="benefit", bobot=.35),
        dict(id=3, nama_kriteria="lead_time", tipe="cost", bobot=.15), dict(id=4, nama_kriteria="ketepatan_kirim", tipe="benefit", bobot=.20)]),
}
tables["material_supplier_catalog"].insert(0, "id", range(1, len(tables["material_supplier_catalog"]) + 1))

(ROOT / "data").mkdir(exist_ok=True)
for name, df in tables.items():
    df.to_csv(ROOT / "data" / f"{name}.csv", index=False)

# ---------------------------------------------------------------- SQLite dengan skema + FK
db = ROOT / "scm_jamu.sqlite"
db.unlink(missing_ok=True)
con = sqlite3.connect(db)
con.executescript((ROOT / "sql" / "01_schema.sql").read_text())
for name, df in tables.items():
    out = df.copy()
    for c in out.columns:
        if str(out[c].dtype).startswith("datetime") or c.startswith("tgl_") or c in ("tanggal", "jatuh_tempo"):
            out[c] = pd.to_datetime(out[c]).dt.strftime("%Y-%m-%d")
    # hilangkan duplikat PK pada purchase_orders saat memuat ke DB; duplikat tetap ada di CSV
    if name == "purchase_orders":
        out = out.drop_duplicates(subset="id")
    out.to_sql(name, con, if_exists="append", index=False)
con.commit(); con.close()
print({k: len(v) for k, v in tables.items()})
