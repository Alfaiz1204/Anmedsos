"""Fungsi untuk B_analisis.ipynb: data, graf, sentralitas, dan statistik."""

import os
from collections import Counter, defaultdict
from itertools import combinations

import networkx as nx
import numpy as np
import pandas as pd
from scipy import stats

import konfig as K

POLAR = ["positif", "negatif"]
DINILAI = POLAR + ["netral"]


# ===== DATA =====
def aktor(baris):
    """Penulis satu baris balasan: tingkat 1 pembalas, tingkat 0 pengomentar."""
    if baris["reply_level"] == "1":
        return baris["akun_reply"]
    return baris["nama_akun_komentar"]


def muat_data():
    ada = os.path.exists(K.POSTS_SENTIMEN) and os.path.exists(K.REPLIES_SENTIMEN)
    p = pd.read_csv(K.POSTS_SENTIMEN if ada else K.FILE_POSTS, dtype=str).fillna("")
    r = pd.read_csv(K.REPLIES_SENTIMEN if ada else K.FILE_REPLIES, dtype=str).fillna("")
    if not ada:
        p["sentimen"] = ""
        r["sentimen"] = ""
    return p, r, ada


def dominan(daftar):
    """Sentimen dominan dari label berpolaritas; netral bila tidak ada sama sekali."""
    c = Counter(s for s in daftar if s in POLAR)
    if not c:
        return "netral" if any(s == "netral" for s in daftar) else "tidak_dinilai"
    if c["negatif"] == c["positif"]:
        return "seimbang"
    return "negatif" if c["negatif"] > c["positif"] else "positif"


def rangkum_sentimen(daftar):
    dinilai = [s for s in daftar if s in DINILAI]
    polar = [s for s in dinilai if s in POLAR]
    c = Counter(polar)
    prop = {"prop_" + u: round(c[u] / len(polar), 4) if polar else 0.0 for u in POLAR}
    return dict(n_teks=len(dinilai), n_polar=len(polar),
                sentimen_dominan=dominan(dinilai), **prop)


# ===== GRAF =====
def bangun_graf(posts, reps):
    """
    Kembalikan (B, D, P, komunitas).

      B  bipartit  akun -> unggahan   RQ1, RQ3
      D  homogen   akun -> akun       RQ4
      P  homogen   akun -- akun       proyeksi, pendukung RQ2

    Semua akun tetap menjadi simpul, termasuk yang seluruh teksnya netral.
    """
    pemilik = dict(zip(posts["tweet_id"], posts["nama_akun"]))
    kategori = dict(zip(posts["tweet_id"], posts["keyword_group"]))
    judul = dict(zip(posts["tweet_id"], posts["judul_postingan"]))
    view = dict(zip(posts["tweet_id"], posts["view_count"]))
    sent_post = dict(zip(posts["tweet_id"], posts["sentimen"]))
    baris = reps.to_dict("records")

    penulis_komentar = {b["id_komentar"]: b["nama_akun_komentar"] for b in baris
                        if b["reply_level"] == "0" and b["id_komentar"]}

    teks_akun = defaultdict(list)
    for tid, s in zip(posts["tweet_id"], posts["sentimen"]):
        if pemilik.get(tid):
            teks_akun[pemilik[tid]].append(s)
    for b in baris:
        a = aktor(b)
        if a:
            teks_akun[a].append(b["sentimen"])

    B = nx.DiGraph()
    sisi_b = Counter()
    for b in baris:
        a = aktor(b)
        if a and b["tweet_id"]:
            sisi_b[(a, "POST_" + b["tweet_id"])] += 1
    for (a, p), w in sisi_b.items():
        B.add_node(a, Jenis="Akun", bipartite=0)
        B.add_node(p, Jenis="Unggahan", bipartite=1)
        B.add_edge(a, p, weight=w)
    for tid in posts["tweet_id"]:
        s = "POST_" + tid
        if s in B:
            B.nodes[s]["Label"] = str(judul.get(tid, ""))[:60]
            B.nodes[s]["Kategori"] = kategori.get(tid, "")
            B.nodes[s]["Pemilik"] = pemilik.get(tid, "")
            B.nodes[s]["ViewCount"] = int(float(view.get(tid) or 0))
            B.nodes[s]["Sentimen"] = sent_post.get(tid, "") or "tidak_dinilai"

    D = nx.DiGraph()
    sisi_d, sent_sisi = Counter(), defaultdict(list)
    for b in baris:
        sumber = aktor(b)
        if not sumber:
            continue
        if b["reply_level"] == "1":
            tujuan = b["parent_author"] or penulis_komentar.get(b["parent_comment_id"], "")
        elif K.SISI_KOMENTAR_KE_PEMILIK:
            tujuan = pemilik.get(b["tweet_id"], "")
        else:
            continue
        if not tujuan or (K.BUANG_LINGKAR_DIRI and sumber == tujuan):
            continue
        sisi_d[(sumber, tujuan)] += 1
        sent_sisi[(sumber, tujuan)].append(b["sentimen"])
    for (s, t), w in sisi_d.items():
        D.add_edge(s, t, weight=w, Sentimen=dominan(sent_sisi[(s, t)]))

    peserta = defaultdict(set)
    for b in baris:
        a = aktor(b)
        if a and b["tweet_id"]:
            peserta[b["tweet_id"]].add(a)
    pasangan = Counter()
    for akun_set in peserta.values():
        for a, b2 in combinations(sorted(akun_set), 2):
            pasangan[(a, b2)] += 1
    P = nx.Graph()
    for (a, b2), w in pasangan.items():
        if w >= K.MIN_PROYEKSI:
            P.add_edge(a, b2, weight=w)

    U = tak_berarah(D)
    komunitas = nx.community.louvain_communities(U, weight="weight", seed=K.SEED)
    peta = {n: i for i, g in enumerate(komunitas) for n in g}

    for G in (B, D, P):
        for n in list(G.nodes()):
            if G.nodes[n].get("Jenis") == "Unggahan":
                continue
            G.nodes[n]["Jenis"] = "Akun"
            G.nodes[n]["Label"] = n
            G.nodes[n].update(rangkum_sentimen(teks_akun.get(n, [])))
            G.nodes[n]["Komunitas"] = peta.get(n, -1)

    # skema atribut GEXF harus seragam untuk kedua jenis simpul
    for n in list(B.nodes()):
        if B.nodes[n].get("Jenis") == "Unggahan":
            B.nodes[n]["n_teks"] = 0
            B.nodes[n]["n_polar"] = 0
            B.nodes[n]["Komunitas"] = -1
            B.nodes[n]["sentimen_dominan"] = B.nodes[n].get("Sentimen", "")
            for u in POLAR:
                B.nodes[n]["prop_" + u] = 0.0
        else:
            B.nodes[n].setdefault("Kategori", "")
            B.nodes[n].setdefault("Pemilik", "")
            B.nodes[n].setdefault("ViewCount", 0)
            B.nodes[n].setdefault("Sentimen", B.nodes[n].get("sentimen_dominan", ""))

    return B, D, P, komunitas


def tak_berarah(D):
    """Sisi dua arah digabung menjadi satu sisi dengan bobot dijumlahkan."""
    U = nx.Graph()
    for s, t, d in D.edges(data=True):
        w = d.get("weight", 1)
        if U.has_edge(s, t):
            U[s][t]["weight"] += w
        else:
            U.add_edge(s, t, weight=w)
    return U


def simpan_graf(B, D, P):
    K.siapkan_folder()
    for nama, G in (("graf_komentar", B), ("graf_balasan", D), ("graf_proyeksi", P)):
        nx.write_gexf(G, os.path.join(K.HASIL, nama + ".gexf"))
    gabung = []
    for s, t, d in B.edges(data=True):
        gabung.append((s, t, "Comment", d["weight"], "Directed", "Yes", ""))
    for s, t, d in D.edges(data=True):
        gabung.append((s, t, "Reply", d["weight"], "Directed", "No", d.get("Sentimen", "")))
    for s, t, d in P.edges(data=True):
        gabung.append((s, t, "Projection", d["weight"], "Undirected", "No", ""))
    kolom = ["Source", "Target", "Dimensi", "Weight", "Direction", "Bipartite", "Sentimen"]
    df = pd.DataFrame(gabung, columns=kolom)
    df.to_csv(os.path.join(K.HASIL, "edgelist_gabungan.csv"), index=False,
              encoding="utf-8-sig")
    return df


# ===== SENTRALITAS =====
def betweenness(G):
    if K.BETWEENNESS_EKSAK:
        return nx.betweenness_centrality(G, weight=None, normalized=True)
    k = min(K.BETWEENNESS_K, G.number_of_nodes())
    return nx.betweenness_centrality(G, k=k, seed=K.SEED, normalized=True)


def eigenvector(G):
    """Dihitung pada komponen raksasa; simpul di luarnya bernilai nol."""
    if G.number_of_nodes() == 0:
        return {}
    S = G.subgraph(max(nx.connected_components(G), key=len))
    try:
        nilai = nx.eigenvector_centrality_numpy(S, weight="weight")
    except Exception:
        nilai = nx.eigenvector_centrality(S, max_iter=1000, tol=1e-6, weight="weight")
    return {n: nilai.get(n, 0.0) for n in G.nodes()}


def hitung_sentralitas(D):
    """Derajat dari graf berarah; betweenness, closeness, eigenvector dari tak berarah."""
    U = tak_berarah(D)
    bc = betweenness(U)
    cc = nx.closeness_centrality(U, wf_improved=True)
    ec = eigenvector(U)
    pembagi = max(U.number_of_nodes() - 1, 1)

    baris = []
    for n in D.nodes():
        a = D.nodes[n]
        baris.append({
            "akun": n,
            "derajat_total": D.in_degree(n) + D.out_degree(n),
            "derajat_masuk": D.in_degree(n),
            "derajat_keluar": D.out_degree(n),
            "kekuatan_masuk": D.in_degree(n, weight="weight"),
            "degree_centrality": round((U.degree(n) if n in U else 0) / pembagi, 6),
            "betweenness": round(bc.get(n, 0.0), 6),
            "closeness": round(cc.get(n, 0.0), 6),
            "eigenvector": round(ec.get(n, 0.0), 6),
            "komunitas": a.get("Komunitas", -1),
            "n_teks": a.get("n_teks", 0),
            "n_polar": a.get("n_polar", 0),
            "sentimen_dominan": a.get("sentimen_dominan", ""),
            **{"prop_" + u: a.get("prop_" + u, 0.0) for u in POLAR},
        })
    return (pd.DataFrame(baris).sort_values("derajat_total", ascending=False)
            .reset_index(drop=True))


def derajat_bipartit(B):
    pos, aku = [], []
    for n, a in B.nodes(data=True):
        if a.get("Jenis") == "Unggahan":
            pos.append({"node": n, "tweet_id": n.replace("POST_", ""),
                        "derajat": B.in_degree(n), "peserta_unik": B.in_degree(n),
                        "kategori": a.get("Kategori", ""), "pemilik": a.get("Pemilik", ""),
                        "view_count": a.get("ViewCount", 0),
                        "sentimen": a.get("Sentimen", ""), "label": a.get("Label", "")})
        else:
            aku.append({"akun": n, "derajat": B.out_degree(n),
                        "sentimen_dominan": a.get("sentimen_dominan", "")})

    def urut(d):
        return d.sort_values("derajat", ascending=False).reset_index(drop=True)
    return urut(pd.DataFrame(pos)), urut(pd.DataFrame(aku))


# ===== STATISTIK =====
def gini(x):
    x = np.sort(np.asarray(x, dtype=float))
    n = len(x)
    if n == 0 or x.sum() == 0:
        return float("nan")
    return float((2 * np.arange(1, n + 1) - n - 1).dot(x) / (n * x.sum()))


def metrik_proyeksi_unggahan(B, P):
    """
    Ciri audiens tiap unggahan dari graf proyeksi.

      kerapatan_audiens  porsi pasangan peserta yang juga bertemu di unggahan lain
      proyeksi_derajat   rata-rata derajat peserta pada graf proyeksi
    """
    baris = []
    for n, atr in B.nodes(data=True):
        if atr.get("Jenis") != "Unggahan":
            continue
        peserta = list(B.predecessors(n))
        k = len(peserta)
        if k < 2:
            baris.append({"node": n, "kerapatan_audiens": 0.0, "proyeksi_derajat": 0.0})
            continue
        ada = [p for p in peserta if p in P]
        pasangan = P.subgraph(ada).number_of_edges() if ada else 0
        baris.append({
            "node": n,
            "kerapatan_audiens": 2 * pasangan / (k * (k - 1)),
            "proyeksi_derajat": np.mean([P.degree(p) if p in P else 0 for p in peserta]),
        })
    return pd.DataFrame(baris)


def uji_powerlaw(x, x_min=1, n_boot=500, seed=None):
    """
    Uji kecocokan distribusi pangkat (Clauset dkk., 2009).

    p adalah porsi sampel sintetis yang jarak KS-nya lebih besar dari data.
    p >= 0,10 berarti hipotesis distribusi pangkat tidak dapat ditolak.
    Sampel sintetis memakai hampiran kontinu yang dibulatkan.
    """
    rng = np.random.default_rng(K.SEED if seed is None else seed)
    x = np.asarray([v for v in x if v >= x_min], dtype=float)
    n = len(x)
    if n < 10:
        return dict(alpha=float("nan"), ks=float("nan"), p=float("nan"), n=n,
                    x_min=x_min, cocok=False)

    def taksir(contoh):
        return 1 + len(contoh) / np.sum(np.log(contoh / (x_min - 0.5)))

    def jarak_ks(contoh, alpha):
        s = np.sort(contoh)
        teoretis = 1 - (s / (x_min - 0.5)) ** (1 - alpha)
        empiris = np.arange(1, len(s) + 1) / len(s)
        return float(np.max(np.abs(teoretis - empiris)))

    alpha = taksir(x)
    ks = jarak_ks(x, alpha)
    lebih_buruk = 0
    for _ in range(n_boot):
        u = rng.random(n)
        sintetis = np.round((x_min - 0.5) * (1 - u) ** (-1 / (alpha - 1)))
        sintetis = sintetis[sintetis >= x_min]
        if len(sintetis) < 10:
            continue
        if jarak_ks(sintetis, taksir(sintetis)) >= ks:
            lebih_buruk += 1
    p = lebih_buruk / n_boot
    return dict(alpha=float(alpha), ks=ks, p=p, n=n, x_min=x_min, cocok=p >= 0.10)


def jarak_global(S, maks_eksak=8000, k_sampel=1000, seed=None):
    """Jarak rata-rata dan diameter dari satu sapuan BFS; disampel bila graf besar."""
    simpul = list(S.nodes())
    eksak = len(simpul) <= maks_eksak
    if not eksak:
        rng = np.random.default_rng(K.SEED if seed is None else seed)
        simpul = list(rng.choice(simpul, size=min(k_sampel, len(simpul)), replace=False))

    total, cacah, diameter = 0, 0, 0
    for sumber in simpul:
        for tujuan, d in nx.single_source_shortest_path_length(S, sumber).items():
            if tujuan != sumber:
                total += d
                cacah += 1
                diameter = max(diameter, d)
    return {"jarak_rata2": total / cacah if cacah else float("nan"),
            "diameter": diameter, "eksak": eksak, "sumber_dipakai": len(simpul)}


def properti_global(D, komunitas=None, hitung_jarak=True):
    U = tak_berarah(D)
    komp = sorted(nx.connected_components(U), key=len, reverse=True)
    raksasa = U.subgraph(komp[0]) if komp else U

    hasil = {
        "simpul": D.number_of_nodes(),
        "sisi": D.number_of_edges(),
        "kepadatan": nx.density(D),
        "jumlah_komponen": len(komp),
        "komponen_terbesar": len(komp[0]) if komp else 0,
        "pangsa_komponen_terbesar": len(komp[0]) / D.number_of_nodes() if komp else 0.0,
        "derajat_rata2": sum(dict(U.degree()).values()) / max(U.number_of_nodes(), 1),
        "klasterisasi_rata2": nx.average_clustering(U),
        "resiprositas": nx.reciprocity(D),
    }
    try:
        hasil["asortativitas_derajat"] = nx.degree_assortativity_coefficient(U)
    except Exception:
        hasil["asortativitas_derajat"] = float("nan")
    if hitung_jarak:
        hasil.update(jarak_global(raksasa))
    if komunitas is not None:
        hasil["jumlah_komunitas"] = len(komunitas)
        hasil["modularitas_Q"] = nx.community.modularity(U, komunitas, weight="weight")
    return hasil


def indeks_ei(U, peta_komunitas):
    """(sisi antar-komunitas - sisi dalam-komunitas) / total sisi, dari -1 sampai +1."""
    dalam = luar = 0
    for a, b in U.edges():
        if peta_komunitas.get(a, -1) == peta_komunitas.get(b, -2):
            dalam += 1
        else:
            luar += 1
    total = dalam + luar
    return {"sisi_dalam_komunitas": dalam, "sisi_antar_komunitas": luar,
            "indeks_EI": (luar - dalam) / total if total else float("nan")}


def metrik_tipologi(D, sent, n_akun_dataset=None):
    """Metrik pembeda tipologi Himelboim dkk. (2017) dan satu dugaan tipe."""
    U = tak_berarah(D)
    peta = dict(zip(sent["akun"], sent["komunitas"]))
    derajat = dict(U.degree())
    n = max(len(derajat), 1)
    masuk = sorted((D.in_degree(x) for x in D.nodes()), reverse=True)
    total_masuk = sum(masuk) or 1

    m = {
        "porsi_berderajat_1": sum(1 for v in derajat.values() if v == 1) / n,
        "resiprositas": nx.reciprocity(D),
        "pangsa_derajat_masuk_teratas": masuk[0] / total_masuk if masuk else 0.0,
        "pangsa_10pct_teratas": sum(masuk[:max(len(masuk) // 10, 1)]) / total_masuk,
        "kepadatan": nx.density(D),
        "klasterisasi_rata2": nx.average_clustering(U),
    }
    m.update(indeks_ei(U, peta))
    if n_akun_dataset:
        m["porsi_terisolasi"] = max(n_akun_dataset - D.number_of_nodes(), 0) / n_akun_dataset

    if m["pangsa_derajat_masuk_teratas"] > 0.25 and m["resiprositas"] < 0.25:
        dugaan = ("Broadcast Network: satu akun menyerap sebagian besar derajat masuk "
                  "dengan resiprositas rendah (hub-and-spoke)")
    elif m["resiprositas"] > 0.4 and m["porsi_berderajat_1"] < 0.4:
        dugaan = "Tight Crowd: resiprositas tinggi dan sedikit simpul pinggiran"
    elif m["indeks_EI"] < -0.5 and m.get("jumlah_komunitas", 99) <= 3:
        dugaan = "Polarized Crowd: relasi menumpuk di dalam sedikit kelompok terpisah"
    else:
        dugaan = "Community Clusters: banyak kelompok sedang tanpa satu pusat mutlak"
    return m, dugaan


def dunn(kelompok, nama):
    """Uji lanjut Dunn dengan koreksi Bonferroni dan koreksi angka kembar."""
    semua = np.concatenate(kelompok)
    peringkat = stats.rankdata(semua)
    N = len(semua)

    potong, rata, ukuran = 0, [], []
    for g in kelompok:
        rata.append(np.mean(peringkat[potong:potong + len(g)]))
        ukuran.append(len(g))
        potong += len(g)

    _, cacah = np.unique(semua, return_counts=True)
    sigma2 = N * (N + 1) / 12.0 - np.sum(cacah ** 3 - cacah) / (12.0 * (N - 1))

    hasil, n_uji = [], len(kelompok) * (len(kelompok) - 1) // 2
    for i, j in combinations(range(len(kelompok)), 2):
        galat = np.sqrt(sigma2 * (1.0 / ukuran[i] + 1.0 / ukuran[j]))
        z = (rata[i] - rata[j]) / galat if galat else 0.0
        hasil.append((nama[i], nama[j], z,
                      min(2 * (1 - stats.norm.cdf(abs(z))) * n_uji, 1.0)))
    return hasil
