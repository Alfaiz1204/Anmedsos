"""Gambar 4.2 sampai 4.5 laporan, dibuat dari tabel di folder hasil/.

    python 3_analisis_jaringan/buat_gambar.py   ->  hasil/gambar/gambar_4_2 ... gambar_4_5

Skrip ini hanya membaca tabel keluaran B_analisis.ipynb, sehingga dapat dijalankan
ulang tanpa data mentah:
    hasil/derajat_unggahan.csv       Gambar 4.2, 4.3, 4.4
    hasil/derajat_akun_bipartit.csv  Gambar 4.2
    hasil/sentralitas_akun.csv       Gambar 4.5

Gambar 4.1 (jaringan balasan) dibuat di Gephi dari hasil/graf_balasan_gephi.gexf,
lihat README.md di folder akar proyek. Judul gambar ditulis sebagai keterangan di
laporan, jadi gambar di sini tidak diberi judul.
"""
import os
import sys

FOLDER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, FOLDER)
import konfig as K  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

DPI = 300
WARNA_SENTIMEN = {"negatif": "#c62828", "positif": "#2e7d32"}
NAMA_KATEGORI = {
    "Emiten_Bluechip": "Emiten\nBluechip",
    "Emiten_Volatil": "Emiten\nVolatil",
    "Makro_Pasar": "Makro\nPasar",
    "Geopolitik_Ekonomi": "Geopolitik\nEkonomi",
    "Slang_Sentimen": "Slang\nSentimen",
}


def angka(x, desimal=0):
    """Format angka Indonesia: titik untuk ribuan, koma untuk desimal."""
    teks = f"{x:,.{desimal}f}"
    return teks.replace(",", "_").replace(".", ",").replace("_", ".")


def baca(nama):
    return pd.read_csv(os.path.join(K.HASIL, nama), encoding="utf-8-sig")


def simpan(fig, nama):
    os.makedirs(K.GAMBAR, exist_ok=True)
    path = os.path.join(K.GAMBAR, nama)
    fig.savefig(path, dpi=DPI, bbox_inches="tight", pad_inches=0.1, facecolor="white")
    plt.close(fig)
    print("tersimpan:", os.path.relpath(path, K.ROOT))


def atur_gaya():
    plt.rcParams.update({
        "font.size": 9,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "axes.spines.top": False,
        "axes.spines.right": False,
    })


def gambar_4_2(unggahan, akun):
    """Sebaran derajat simpul unggahan dan simpul akun pada skala log-log (RQ1)."""
    fig, sumbu = plt.subplots(1, 2, figsize=(9, 3.6))
    for ax, (judul, derajat, warna) in zip(sumbu, [
            ("Simpul unggahan", unggahan["derajat"], "#1565c0"),
            ("Simpul akun", akun["derajat"], "#ef6c00")]):
        nilai, cacah = np.unique(derajat.values, return_counts=True)
        ax.scatter(nilai, cacah / cacah.sum(), s=14, color=warna, alpha=0.75)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("Derajat")
        ax.set_ylabel("Proporsi simpul")
        ax.set_title(f"{judul} (n = {angka(len(derajat))})", fontsize=9)
    fig.tight_layout(w_pad=3)
    simpan(fig, "gambar_4_2_distribusi_derajat.png")


def gambar_4_3(unggahan):
    """Sebaran derajat unggahan per kategori konten (RQ2)."""
    rng = np.random.default_rng(K.SEED)
    ada = [k for k in K.KATEGORI if (unggahan["kategori"] == k).sum() >= 3]
    data = [unggahan.loc[unggahan["kategori"] == k, "derajat"].values for k in ada]

    fig, ax = plt.subplots(figsize=(7, 4))
    kotak = ax.boxplot(data, patch_artist=True, showfliers=False,
                       medianprops=dict(color="#111111", lw=1.3))
    for badan, warna in zip(kotak["boxes"], plt.cm.Set2(np.linspace(0, 1, len(ada)))):
        badan.set_facecolor(warna)
        badan.set_alpha(0.8)
    for i, d in enumerate(data, start=1):
        ax.scatter(rng.normal(i, 0.055, len(d)), d, s=5, alpha=0.3, color="#333333")
    ax.set_xticks(range(1, len(ada) + 1))
    ax.set_xticklabels([f"{NAMA_KATEGORI.get(k, k)}\n(n = {len(d)})" for k, d in zip(ada, data)],
                       fontsize=8)
    ax.set_ylabel("Derajat unggahan (akun pembalas unik)")
    fig.tight_layout()
    simpan(fig, "gambar_4_3_derajat_per_kategori.png")


def gambar_4_4(unggahan):
    """Jumlah penayangan terhadap jumlah akun pembalas unik, skala log-log (RQ3)."""
    view = pd.to_numeric(unggahan["view_count"], errors="coerce").fillna(0)
    pembalas = pd.to_numeric(unggahan["peserta_unik"], errors="coerce").fillna(0)
    pakai = (view > 0) & (pembalas > 0)
    x, y = view[pakai], pembalas[pakai]

    fig, ax = plt.subplots(figsize=(5.6, 4.2))
    ax.scatter(x, y, s=12, alpha=0.4, color="#1565c0", edgecolors="none")
    koef = np.polyfit(np.log10(x), np.log10(y), 1)
    xs = np.logspace(np.log10(x.min()), np.log10(x.max()), 50)
    ax.plot(xs, 10 ** (koef[1] + koef[0] * np.log10(xs)), color="#c62828", lw=1.4,
            label=f"garis tren log-log (kemiringan {angka(koef[0], 2)})")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Jumlah penayangan")
    ax.set_ylabel("Jumlah akun pembalas unik")
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    fig.tight_layout()
    simpan(fig, "gambar_4_4_penayangan_pembalas.png")
    print(f"   n = {int(pakai.sum())}, kemiringan log-log = {koef[0]:.3f}")


def gambar_4_5(sentralitas, n_aktor=20):
    """Komposisi sentimen teks berpolaritas 20 aktor paling sentral (RQ4)."""
    atas = sentralitas.head(n_aktor).iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 5.6))
    kiri = np.zeros(len(atas))
    for kolom in ["prop_negatif", "prop_positif"]:
        label = kolom.replace("prop_", "")
        nilai = atas[kolom].astype(float).fillna(0).values * 100
        ax.barh(atas["akun"], nilai, left=kiri, color=WARNA_SENTIMEN[label], label=label)
        kiri += nilai
    for i, (n_polar, n_teks) in enumerate(zip(atas["n_polar"], atas["n_teks"])):
        teks = f"{n_polar}/{n_teks}" if n_polar else f"0/{n_teks} (netral)"
        ax.text(102, i, teks, va="center", fontsize=7, color="#444444")
    ax.text(102, len(atas) - 0.2, "berpolaritas/\nsemua teks", va="bottom", fontsize=7,
            color="#444444")
    ax.set_xlim(0, 100)
    ax.set_xlabel("Komposisi teks berpolaritas (persen)")
    ax.tick_params(axis="y", labelsize=7.5)
    ax.grid(axis="y", visible=False)
    ax.legend(ncol=2, fontsize=8, frameon=False, loc="upper center",
              bbox_to_anchor=(0.5, -0.1))
    fig.tight_layout()
    simpan(fig, "gambar_4_5_sentimen_aktor_sentral.png")


def semua():
    atur_gaya()
    unggahan = baca("derajat_unggahan.csv")
    akun = baca("derajat_akun_bipartit.csv")
    sentralitas = baca("sentralitas_akun.csv")
    gambar_4_2(unggahan, akun)
    gambar_4_3(unggahan)
    gambar_4_4(unggahan)
    gambar_4_5(sentralitas)


if __name__ == "__main__":
    semua()
