# Sel lama B_analisis.ipynb: Gambar 2 versi Matplotlib (spring layout).
# Diarsipkan 9 Desember 2026. Gambar 4.1 di laporan memakai ekspor Gephi
# (hasil/gambar/gambar_4_1_jaringan_balasan_gephi.png dari siapkan_gephi.py).
# Kode ini membutuhkan variabel notebook U, sent, K, pd, nx, np, plt, dan Line2D,
# sehingga tidak dapat dijalankan berdiri sendiri.

# Gambar 2: jaringan balasan, warna komunitas (RQ4)
DERAJAT_MIN = 2
inti = [n for n in U if U.degree(n) >= DERAJAT_MIN]
S = U.subgraph(max(nx.connected_components(U.subgraph(inti)), key=len)).copy()

peta = dict(zip(sent["akun"], sent["komunitas"]))
derajat = dict(S.degree())
terbesar = pd.Series([peta.get(n, -1) for n in S]).value_counts().head(8).index.tolist()

posisi = nx.spring_layout(S, seed=K.SEED, k=0.9, iterations=120)
fig, ax = plt.subplots(figsize=(7.5, 7.5))
nx.draw_networkx_edges(S, posisi, ax=ax, alpha=0.08, width=0.4, edge_color="#666666")

palet, pegangan = plt.cm.tab10(np.linspace(0, 1, 10)), []
for i, kom in enumerate(terbesar):
    simpul = [n for n in S if peta.get(n, -1) == kom]
    nx.draw_networkx_nodes(S, posisi, nodelist=simpul, ax=ax, linewidths=0, alpha=0.85,
                           node_size=[8 + derajat[n] * 1.6 for n in simpul],
                           node_color=[palet[i % 10]])
    pegangan.append(Line2D([], [], marker="o", linestyle="", markersize=5,
                           color=palet[i % 10], label=f"Komunitas {kom} (n={len(simpul)})"))
lain = [n for n in S if peta.get(n, -1) not in terbesar]
if lain:
    nx.draw_networkx_nodes(S, posisi, nodelist=lain, ax=ax, linewidths=0, alpha=0.55,
                           node_size=[6 + derajat[n] for n in lain], node_color="#cccccc")
    pegangan.append(Line2D([], [], marker="o", linestyle="", markersize=5,
                           color="#cccccc", label=f"Komunitas lain (n={len(lain)})"))

teks_lbl = nx.draw_networkx_labels(
    S, posisi, labels={n: n for n in sorted(S, key=lambda x: -derajat[x])[:8]},
    ax=ax, font_size=6.5)
for t in teks_lbl.values():
    t.set_bbox(dict(facecolor="white", alpha=0.75, edgecolor="none", pad=0.8))

ax.set_axis_off()
ax.legend(handles=pegangan, loc="lower left", fontsize=6.5, frameon=False, ncol=2)
ax.set_title(f"Gambar 2  Jaringan balasan antar-akun\n"
             f"{S.number_of_nodes():,} simpul berderajat >= {DERAJAT_MIN}, "
             f"warna menurut komunitas Louvain")
simpan_gambar(fig, "gambar2_jaringan_balasan.png"); plt.show()
