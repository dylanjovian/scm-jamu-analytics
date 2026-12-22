"""
Analisis data SCM Jamu Madura: pemeriksaan kualitas data, menjalankan query SQL,
membuat grafik, dan menyimpan hasil ke results/*.csv.

Jalankan setelah generate_data.py:  python analysis.py
"""
import re, sqlite3
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent
(ROOT / "results").mkdir(exist_ok=True); (ROOT / "charts").mkdir(exist_ok=True)
con = sqlite3.connect(ROOT / "scm_jamu.sqlite")

# ---------------------------------------------------------------- 1. kualitas data (dari CSV mentah)
po = pd.read_csv(ROOT / "data" / "purchase_orders.csv")
dq = pd.DataFrame([
    ("purchase_orders", "baris duplikat (id sama)", int(po.duplicated(subset="id").sum())),
    ("purchase_orders", "skor_kualitas kosong", int(po["skor_kualitas"].isna().sum())),
    ("purchase_orders", "tgl_terima < tgl_pesan", int((pd.to_datetime(po.tgl_terima) < pd.to_datetime(po.tgl_pesan)).sum())),
    ("purchase_orders", "qty_diterima > qty_pesan", int((po.qty_diterima > po.qty_pesan).sum())),
], columns=["tabel", "pemeriksaan", "jumlah"])
dq.to_csv(ROOT / "results" / "data_quality.csv", index=False)
print("== Kualitas data ==\n", dq.to_string(index=False))
# Perlakuan: duplikat dibuang saat memuat ke SQLite (PRIMARY KEY). Skor kosong diabaikan oleh AVG().

# ---------------------------------------------------------------- 2. jalankan query
sql = (ROOT / "sql" / "02_analysis.sql").read_text()
queries = dict(re.findall(r"-- name: (\w+)\n(.*?)(?=\n-- name:|\Z)", sql, flags=re.S))
R = {}
for name, q in queries.items():
    R[name] = pd.read_sql_query(q, con)
    R[name].to_csv(ROOT / "results" / f"{name}.csv", index=False)
    print(f"\n== {name} ==\n", R[name].head(14).to_string(index=False))

# ---------------------------------------------------------------- 3. grafik
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": .25, "axes.axisbelow": True, "figure.dpi": 130})
G, A, B, P, RED = "#1B6B4A", "#C98200", "#2F6DB5", "#8B4D80", "#B42318"
def save(fig, n): fig.tight_layout(); fig.savefig(ROOT / "charts" / n, dpi=130); plt.close(fig)

# 3.1 produksi bulanan
d = R["q01_monthly_production"]
fig, ax = plt.subplots(figsize=(8, 4))
ax.bar(d.bulan.str[5:], d.hasil_liter, color=G)
ax.set_ylabel("Hasil produksi (liter)"); ax.set_title("Produksi bulanan 2026 dan yield")
ax2 = ax.twinx(); ax2.plot(d.bulan.str[5:], d.yield_pct, color=A, marker="o"); ax2.set_ylim(85, 100)
ax2.set_ylabel("Yield (%)"); ax2.grid(False); ax2.spines["right"].set_visible(True)
save(fig, "01_produksi_bulanan.png")

# 3.2 stockout
d = R["q02_stockout_by_material"].sort_values("hari_stockout")
fig, ax = plt.subplots(figsize=(7, 4))
ax.barh(d.bahan, d.hari_stockout, color=[RED if v >= d.hari_stockout.median() * 1.5 else G for v in d.hari_stockout])
for i, v in enumerate(d.hari_stockout): ax.text(v + 1, i, f"{v} hari", va="center", fontsize=9)
ax.set_title("Hari terjadi kekurangan bahan baku (2026)"); ax.set_xlabel("Hari"); ax.grid(axis="y", alpha=0)
save(fig, "02_stockout_bahan.png")

# 3.3 supplier
s = R["q04_supplier_scorecard"].merge(R["q05_supplier_wsm"], on="supplier").sort_values("skor_wsm")
fig, axs = plt.subplots(1, 2, figsize=(11, 4))
axs[0].barh(s.supplier, s.tepat_waktu_pct, color=B); axs[0].set_title("Pengiriman tepat waktu (%)"); axs[0].set_xlim(0, 100)
for i, v in enumerate(s.tepat_waktu_pct): axs[0].text(v + 1, i, f"{v:.0f}%", va="center", fontsize=9)
axs[1].barh(s.supplier, s.skor_wsm, color=G); axs[1].set_title("Skor WSM (bobot dari evaluation_criteria)"); axs[1].set_xlim(.5, 1)
for i, v in enumerate(s.skor_wsm): axs[1].text(v + .005, i, f"{v:.3f}", va="center", fontsize=9)
axs[1].set_yticklabels([])
for a in axs: a.grid(axis="y", alpha=0)
save(fig, "03_supplier.png")

# 3.4 permintaan mingguan + Ramadan
d = R["q07_weekly_demand"]; d["mulai"] = pd.to_datetime(d["mulai"])
d = d.iloc[1:-1]  # buang minggu parsial
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(d.mulai, d.botol / 1000, color=G, lw=2)
ax.axvspan(pd.Timestamp("2026-02-18"), pd.Timestamp("2026-03-19"), color=A, alpha=.2, label="Ramadan")
ax.set_ylabel("Botol terkirim per minggu (ribu)"); ax.set_title("Permintaan mingguan"); ax.legend(frameon=False)
save(fig, "04_permintaan_mingguan.png")

# 3.5 pareto distributor
d = R["q09_distributor_pareto"]
fig, ax = plt.subplots(figsize=(9, 4))
ax.bar(range(len(d)), d.omzet_juta, color=B); ax.set_xticks(range(len(d))); ax.set_xticklabels(d.distributor, rotation=35, ha="right", fontsize=8)
ax.set_ylabel("Omzet (juta Rp)"); ax2 = ax.twinx(); ax2.plot(range(len(d)), d.kumulatif_pct, color=A, marker="o")
ax2.axhline(80, ls="--", color="grey", lw=1); ax2.set_ylim(0, 105); ax2.set_ylabel("Kumulatif (%)"); ax2.grid(False)
ax.set_title("Omzet per distributor (Pareto)")
save(fig, "05_pareto_distributor.png")

# 3.6 pembayaran: rata-rata hari bayar vs termin
d = R["q10_distributor_payment"].sort_values("rata_hari_bayar")
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.scatter(d.termin_hari, d.distributor, marker="|", s=250, color="grey", label="Termin")
ax.scatter(d.rata_hari_bayar, d.distributor, color=[RED if r > t else G for r, t in zip(d.rata_hari_bayar, d.termin_hari)], label="Rata-rata hari bayar", zorder=3)
for _, r in d.iterrows(): ax.plot([r.termin_hari, r.rata_hari_bayar], [r.distributor] * 2, color="lightgrey", zorder=1)
ax.set_xlabel("Hari setelah barang diterima"); ax.set_title("Rata-rata hari bayar vs termin (merah = melewati termin)"); ax.legend(frameon=False, loc="lower right")
save(fig, "06_hari_bayar.png")

# 3.7 umur piutang
d = R["q11_receivable_aging"]
fig, ax = plt.subplots(figsize=(7, 3.8))
ax.bar(d.umur_piutang.str[3:], d.sisa_juta, color=[G, A, RED, RED][:len(d)])
for i, v in enumerate(d.sisa_juta): ax.text(i, v, f"Rp {v:.1f} jt", ha="center", va="bottom", fontsize=9)
ax.set_title("Piutang berjalan per umur (per 21 Des 2026)"); ax.set_ylabel("Juta Rp"); ax.grid(axis="x", alpha=0)
plt.setp(ax.get_xticklabels(), fontsize=8)
save(fig, "07_umur_piutang.png")
print("\nSelesai. Grafik di charts/, hasil di results/")
