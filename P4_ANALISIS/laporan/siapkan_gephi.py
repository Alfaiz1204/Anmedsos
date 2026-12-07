"""Siapkan graf balasan siap render di Gephi untuk Gambar 4.1.

  python P4_ANALISIS/laporan/siapkan_gephi.py
      -> hasil/graf_balasan_gephi.gexf

Isi berkas keluaran:
- simpul yang sama dengan Gambar 4.1 versi matplotlib: komponen terhubung
  terbesar dari akun berderajat >= 2 pada graf balasan tak berarah;
- arah sisi tetap seperti graf_balasan.gexf;
- posisi ForceAtlas2 (implementasi NetworkX, seed konfig.SEED);
- warna menurut komunitas Louvain (delapan komunitas terbesar, sisanya abu-abu),
  ukuran menurut derajat, label hanya untuk akun berderajat tertinggi.

Di Gephi cukup: File > Open, pilih "Append"/"New workspace", lalu tab Preview >
Refresh > Export. Langkah lengkapnya ada di P4_ANALISIS/README.md.

Lingkungan alat (Python 3.10+, networkx >= 3.4 untuk forceatlas2_layout).
"""
import sys
from pathlib import Path

import networkx as nx

FOLDER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FOLDER))
import konfig as K  # noqa: E402

MASUK = Path(K.HASIL) / 'graf_balasan.gexf'
KELUAR = Path(K.HASIL) / 'graf_balasan_gephi.gexf'
DERAJAT_MIN = 2           # sama dengan B_analisis.ipynb sel Gambar 2
N_KOMUNITAS_WARNA = 8     # sama dengan legenda Gambar 2
N_LABEL = 10              # akun berderajat tertinggi yang diberi label
ITERASI = 600         # ± 75 detik; sudah stabil secara visual

# palet tab10 matplotlib, urutan yang sama dengan Gambar 2
PALET = [(31, 119, 180), (255, 127, 14), (44, 160, 44), (214, 39, 40),
         (148, 103, 189), (140, 86, 75), (227, 119, 194), (127, 127, 127),
         (188, 189, 34), (23, 190, 207)]
ABU = (204, 204, 204)


def main():
    if not hasattr(nx, 'forceatlas2_layout'):
        sys.exit('networkx %s terlalu lama; butuh >= 3.4 (lingkungan alat).'
                 % nx.__version__)
    D = nx.read_gexf(str(MASUK))
    U = D.to_undirected()
    inti = [n for n in U if U.degree(n) >= DERAJAT_MIN]
    simpul = max(nx.connected_components(U.subgraph(inti)), key=len)
    S = D.subgraph(simpul).copy()
    SU = U.subgraph(simpul)
    derajat = dict(SU.degree())

    kom = {n: S.nodes[n].get('Komunitas', -1) for n in S}
    hitung = {}
    for k in kom.values():
        hitung[k] = hitung.get(k, 0) + 1
    terbesar = sorted(hitung, key=lambda k: -hitung[k])[:N_KOMUNITAS_WARNA]
    warna = {k: PALET[i % len(PALET)] for i, k in enumerate(terbesar)}

    # gravitasi kuat dan skala tolakan besar memisahkan komunitas tanpa
    # membuat simpul pinggiran terlempar jauh
    # halo node_size mencegah simpul menumpuk di sekitar akun pusat
    pos = nx.forceatlas2_layout(SU, max_iter=ITERASI, scaling_ratio=40.0,
                                gravity=0.05, strong_gravity=True,
                                distributed_action=False, linlog=False,
                                node_size={n: 3.0 * (1 + derajat[n] ** 0.5) for n in SU},
                                seed=K.SEED)
    # posisi dinormalkan ke rentang -1000..1000 agar ukuran simpul proporsional
    batas = max(max(abs(x), abs(y)) for x, y in pos.values()) or 1.0
    skala = 1000.0 / batas
    berlabel = set(sorted(S, key=lambda n: -derajat[n])[:N_LABEL])

    for n in S:
        r, g, b = warna.get(kom[n], ABU)
        x, y = pos[n]
        S.nodes[n]['viz'] = {
            'color': {'r': r, 'g': g, 'b': b, 'a': 1.0},
            'size': 6.0 + 2.5 * derajat[n] ** 0.5,   # diameter di Gephi
            'position': {'x': float(x) * skala, 'y': float(y) * skala, 'z': 0.0},
        }
        S.nodes[n]['Derajat'] = int(derajat[n])
        S.nodes[n]['label'] = n if n in berlabel else ''
        S.nodes[n]['Kelompok_warna'] = ('Komunitas %s' % kom[n]) if kom[n] in warna \
            else 'Komunitas lain'
    for u, v in S.edges():
        S.edges[u, v]['viz'] = {'color': {'r': 102, 'g': 102, 'b': 102, 'a': 0.15}}

    nx.write_gexf(S, str(KELUAR))
    print('Tersimpan: %s' % KELUAR)
    print('  %d simpul, %d sisi berarah' % (S.number_of_nodes(), S.number_of_edges()))
    print('  legenda (sama dengan Gambar 4.1):')
    for k in terbesar:
        print('    Komunitas %s (n=%d) RGB%s' % (k, hitung[k], warna[k]))
    print('    Komunitas lain (n=%d)' % sum(hitung[k] for k in hitung if k not in warna))
    print('  berlabel:', ', '.join(sorted(berlabel, key=lambda n: -derajat[n])))


if __name__ == '__main__':
    main()
