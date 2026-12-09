# Struktur Perhatian dan Sentralitas Aktor dalam Jaringan Percakapan Saham di X

Final project mata kuliah Analisis Media Sosial, Kelompok 8, semester ganjil 2026.
Penelitian ini memetakan akun dan unggahan yang menerima perhatian dalam percakapan
saham di X (5 Agustus sampai 3 November 2026; 1.440 unggahan, 11.421 balasan). Analisis
menggunakan jaringan dua mode (akun ke unggahan) dan jaringan balasan (akun ke akun).
Sentimen dua kelas (negatif dan positif) dari tiga LLM menjadi atribut simpul; akun yang
teksnya netral tetap berada di jaringan.

Laporan Bab I sampai V ditulis di Google Docs. Folder ini memuat kode, label, dan hasil
analisis yang menjadi sumber angka laporan.

## Struktur folder

Nomor folder mengikuti urutan tahap pada Gambar 3.1 (arsitektur penelitian).

```
Anmedsos/
├── README.md                  berkas ini: urutan menjalankan ulang
├── requirements.txt           lingkungan analisis (tahap 2 dan 3)
├── requirements-alat.txt      lingkungan alat (scraping dan Gephi)
├── data_mentah/               dua CSV hasil scraping (tidak di-commit)
├── 1_pengumpulan_data/        scraping X dengan twikit
│   └── scrape_x_saham.py
├── 2_pelabelan_sentimen/
│   ├── label_llm_v3/          jejak pelabelan tiga LLM lewat Ollama (prompt, digest model)
│   └── label_final/           voting, pembagian data, validasi manual, fine-tune IndoBERT
│       ├── siapkan_label.py
│       ├── gabung_label.py
│       └── latih_indobert.py
├── 3_analisis_jaringan/       graf, sentralitas, uji statistik, gambar
│   ├── konfig.py              parameter dan lokasi berkas terpusat
│   ├── pustaka.py             fungsi graf, sentralitas, dan statistik
│   ├── uji_fleiss_kappa.ipynb kesepakatan antar-LLM (Tabel 4.1)
│   ├── B_analisis.ipynb       RQ1 sampai RQ4 (Tabel 4.4 sampai 4.8)
│   ├── buat_gambar.py         Gambar 4.2 sampai 4.5
│   └── siapkan_gephi.py       berkas Gephi untuk Gambar 4.1
├── hasil/                     semua keluaran: tabel CSV, graf GEXF, laporan IndoBERT
│   └── gambar/                gambar_4_1 sampai gambar_4_5 untuk laporan
├── diagram/                   sumber diagram arsitektur (Gambar 3.1, draw.io)
└── arsip/                     kode dan berkas lama yang tidak digunakan untuk hasil akhir
```

## Menjalankan ulang

Semua perintah dijalankan dari folder akar proyek (folder berkas ini).

| No. | Tahap | Perintah | Waktu | Keluaran utama |
|---|---|---|---|---|
| 1 | Scraping X | `python 1_pengumpulan_data/scrape_x_saham.py` | beberapa jam | `data_mentah/*.csv` |
| 2 | Pelabelan tiga LLM | dijalankan di komputer GPU terpisah, lihat `3_analisis_jaringan/README.md` | beberapa jam | `2_pelabelan_sentimen/label_llm_v3/` |
| 3 | Label dua kelas, pembagian data, lembar manual | `python 2_pelabelan_sentimen/label_final/siapkan_label.py` | detik | `label_voting3.csv`, `pembagian.csv`, `lembar_label_manual.xlsx` |
| 4 | Label manual 150 teks | isi `lembar_label_manual.xlsx` | 1 sampai 2 jam | - |
| 5 | Gabung label dan validasi | `python 2_pelabelan_sentimen/label_final/gabung_label.py` | detik | `label_final.csv`, `hasil/validasi_laporan.txt`, `hasil/*_sentimen.csv` |
| 6 | Uji Fleiss' kappa | jalankan `3_analisis_jaringan/uji_fleiss_kappa.ipynb` | ± 10 detik | `hasil/uji_fleiss_kappa.xlsx` |
| 7 | Fine-tune IndoBERT | `python 2_pelabelan_sentimen/label_final/latih_indobert.py` | ± 4 menit (GPU 6 GB) | `hasil/indobert/` |
| 8 | Graf, sentralitas, uji statistik, gambar | jalankan `3_analisis_jaringan/B_analisis.ipynb` | ± 11 menit | `hasil/*.csv`, `hasil/*.gexf`, `hasil/gambar/gambar_4_2` sampai `gambar_4_5` |
| 9 | Gambar 4.1 dengan Gephi | `python 3_analisis_jaringan/siapkan_gephi.py`, lalu ekspor PNG di Gephi | ± 6 menit | `hasil/graf_balasan_gephi.gexf`, `hasil/gambar/gambar_4_1_jaringan_balasan_gephi.png` |

Gambar 4.2 sampai 4.5 juga dapat dibuat ulang tanpa data mentah, karena skripnya hanya
membaca tabel di `hasil/`:

```bash
python 3_analisis_jaringan/buat_gambar.py
```

Tahap 3 sampai 8 menggunakan lingkungan analisis (`requirements.txt`). Tahap 1 dan 9
menggunakan lingkungan alat (`requirements-alat.txt`). Rincian lingkungan, langkah ekspor
Gephi, angka utama, dan parameter ada di `3_analisis_jaringan/README.md`.

## Jangan dibagikan

`1_pengumpulan_data/cookies.json` berisi kredensial akun X (`auth_token`, `ct0`). Berkas
ini tidak di-commit dan tidak termasuk dalam paket source code yang dikumpulkan. Data
mentah dan teks lengkap cuitan juga tidak di-commit (lihat `.gitignore`).
