# Parameter terpusat untuk analisis jaringan; nilainya dilaporkan di Bab III.

import os
import sys

# Wajib sebelum transformers diimpor di mana pun: TensorFlow yang terpasang rusak,
# dan transformers ikut gagal kalau mencoba mengimpornya. Proyek ini hanya PyTorch.
os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("USE_FLAX", "0")
os.environ.setdefault("USE_JAX", "0")
os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")

FOLDER = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(FOLDER)
HASIL = os.path.join(FOLDER, "hasil")

# Data mentah; dipakai hanya bila hasil/*_sentimen.csv belum ada (graf tanpa sentimen).
FILE_POSTS = os.path.join(ROOT, "x_saham_posts_3months.csv")
FILE_REPLIES = os.path.join(ROOT, "x_saham_replies_3months.csv")

POSTS_SENTIMEN = os.path.join(HASIL, "posts_sentimen.csv")
REPLIES_SENTIMEN = os.path.join(HASIL, "replies_sentimen.csv")

# Model pembanding mdhugol memakai label generik LABEL_0/1/2; pemetaannya diverifikasi
# dengan kalimat uji bersentimen jelas.
PETA_LABEL = {
    "LABEL_0": "positif",
    "LABEL_1": "netral",
    "LABEL_2": "negatif",
    "POSITIVE": "positif", "NEUTRAL": "netral", "NEGATIVE": "negatif",
    "positive": "positif", "neutral": "netral", "negative": "negatif",
    "positif": "positif", "netral": "netral", "negatif": "negatif",
}

SEED = 1                        # seed Louvain, agar partisi komunitas dapat direproduksi
MIN_PROYEKSI = 2                # ambang 1 menghasilkan 328.891 sisi proyeksi kebetulan
SISI_KOMENTAR_KE_PEMILIK = True  # komentar tingkat 0 = sisi ke pemilik unggahan
BUANG_LINGKAR_DIRI = True       # balasan ke diri sendiri bukan relasi sosial

BETWEENNESS_EKSAK = True        # False = sampel BETWEENNESS_K simpul (hampiran)
BETWEENNESS_K = 500
TOP_AKTOR = 50                  # akun teratas yang diklasifikasi tipe aktornya (RQ4)

# 44,7% baris balasan berada di unggahan akun ini; sentralitas juga dihitung tanpanya.
# Kosongkan ("") untuk mematikan versi kedua.
AKUN_DOMINAN = "@LambeSahamjja"

ALFA = 0.05
KATEGORI = ["Emiten_Bluechip", "Emiten_Volatil", "Makro_Pasar",
            "Geopolitik_Ekonomi", "Slang_Sentimen"]


def siapkan_folder():
    os.makedirs(HASIL, exist_ok=True)
    return HASIL


def cek_lingkungan(butuh_torch=False):
    """Gagal lebih awal dengan pesan jelas bila kernel yang dipakai salah."""
    print("interpreter :", sys.executable)
    print("Python      :", sys.version.split()[0])

    if sys.version_info < (3, 8):
        raise RuntimeError(
            "Kernel ini Python {}, terlalu lama. Pakai tf-gpu-38 atau Python310.".format(
                ".".join(map(str, sys.version_info[:3]))))

    kurang = []
    for modul in ["pandas", "numpy", "networkx", "scipy"]:
        try:
            __import__(modul)
        except ImportError:
            kurang.append(modul)
    if kurang:
        raise RuntimeError(
            "Kernel salah: {} tidak ada. Pilih kernel tf-gpu-38 atau Python310.".format(
                ", ".join(kurang)))

    import networkx as nx
    if not hasattr(nx.community, "louvain_communities"):
        raise RuntimeError("networkx {} terlalu lama, butuh >= 2.8 untuk Louvain.".format(
            nx.__version__))

    if butuh_torch:
        import torch
        import transformers
        print("torch       :", torch.__version__)
        print("transformers:", transformers.__version__)
        print("CUDA        :", torch.cuda.is_available(),
              torch.cuda.get_device_name(0) if torch.cuda.is_available() else "(CPU)")
        return "cuda" if torch.cuda.is_available() else "cpu"
    return None
