"""Parameter analisis jaringan dan lokasi berkas."""

import os
import sys

# hanya PyTorch; TensorFlow di lingkungan ini rusak dan ikut dimuat transformers
os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("USE_FLAX", "0")
os.environ.setdefault("USE_JAX", "0")
os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")

FOLDER = os.path.dirname(os.path.abspath(__file__))   # 3_analisis_jaringan/
ROOT = os.path.dirname(FOLDER)                         # folder akar proyek
HASIL = os.path.join(ROOT, "hasil")
GAMBAR = os.path.join(HASIL, "gambar")
DATA_MENTAH = os.path.join(ROOT, "data_mentah")
LABEL_FINAL = os.path.join(ROOT, "2_pelabelan_sentimen", "label_final")

FILE_POSTS = os.path.join(DATA_MENTAH, "x_saham_posts_3months.csv")
FILE_REPLIES = os.path.join(DATA_MENTAH, "x_saham_replies_3months.csv")
POSTS_SENTIMEN = os.path.join(HASIL, "posts_sentimen.csv")
REPLIES_SENTIMEN = os.path.join(HASIL, "replies_sentimen.csv")

# label keluaran model pembanding mdhugol
PETA_LABEL = {
    "LABEL_0": "positif",
    "LABEL_1": "netral",
    "LABEL_2": "negatif",
    "POSITIVE": "positif", "NEUTRAL": "netral", "NEGATIVE": "negatif",
    "positive": "positif", "neutral": "netral", "negative": "negatif",
    "positif": "positif", "netral": "netral", "negatif": "negatif",
}

SEED = 1                         # Louvain dan tata letak gambar
MIN_PROYEKSI = 2                 # ambang 1 menghasilkan 485.831 sisi proyeksi
SISI_KOMENTAR_KE_PEMILIK = True  # komentar tingkat 0 menjadi sisi ke pemilik unggahan
BUANG_LINGKAR_DIRI = True

BETWEENNESS_EKSAK = True
BETWEENNESS_K = 500              # jumlah sampel simpul bila tidak eksak
TOP_AKTOR = 50                   # 70,7% derajat masuk; frekuensi harapan khi-kuadrat >= 5

# 44,7% baris balasan ada di unggahan akun ini; sentralitas juga dihitung tanpanya
AKUN_DOMINAN = "@LambeSahamjja"

ALFA = 0.05
KATEGORI = ["Emiten_Bluechip", "Emiten_Volatil", "Makro_Pasar",
            "Geopolitik_Ekonomi", "Slang_Sentimen"]


def siapkan_folder():
    os.makedirs(GAMBAR, exist_ok=True)
    return HASIL


def cek_lingkungan(butuh_torch=False):
    print("interpreter :", sys.executable)
    print("Python      :", sys.version.split()[0])

    if sys.version_info < (3, 8):
        raise RuntimeError("Python {} terlalu lama, pakai kernel tf-gpu-38.".format(
            ".".join(map(str, sys.version_info[:3]))))

    kurang = []
    for modul in ["pandas", "numpy", "networkx", "scipy"]:
        try:
            __import__(modul)
        except ImportError:
            kurang.append(modul)
    if kurang:
        raise RuntimeError("Modul tidak ada: {}. Pakai kernel tf-gpu-38.".format(
            ", ".join(kurang)))

    import networkx as nx
    if not hasattr(nx.community, "louvain_communities"):
        raise RuntimeError("networkx {} terlalu lama, butuh >= 2.8.".format(nx.__version__))

    if butuh_torch:
        import torch
        import transformers
        print("torch       :", torch.__version__)
        print("transformers:", transformers.__version__)
        print("CUDA        :", torch.cuda.is_available(),
              torch.cuda.get_device_name(0) if torch.cuda.is_available() else "(CPU)")
        return "cuda" if torch.cuda.is_available() else "cpu"
    return None
