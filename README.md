# Struktur Perhatian dan Sentralitas Aktor dalam Jaringan Percakapan Saham di X

Final project mata kuliah Analisis Media Sosial, Kelompok 8, semester ganjil 2026.
Penelitian ini memetakan siapa yang menguasai perhatian dalam percakapan saham di
X (5 Agustus – 3 November 2026; 1.440 unggahan, 11.421 balasan) memakai jaringan
dua mode (akun–unggahan) dan jaringan balasan (akun–akun). Sentimen dua kelas
(negatif/positif) dari tiga LLM menjadi atribut node; akun yang teksnya netral tetap
ada di jaringan.

## Peta folder

| Folder / berkas | Isi |
|---|---|
| `P3_X/` | scraping X dengan twikit (`scrape_x_saham.py`) — lihat `P3_X/README.md` |
| `x_saham_posts_3months.csv`, `x_saham_replies_3months.csv` | **data mentah** hasil scraping; tidak pernah diubah |
| `label_llm_v3/` | jejak run pelabelan 5 LLM lewat Ollama: prompt, digest model, jawaban mentah, label per teks |
| `P4_ANALISIS/` | **seluruh analisis**: label final, uji kappa, IndoBERT, graf, statistik, laporan — lihat `P4_ANALISIS/README.md` |
| `FinalProject_Anmedsos_kelompok 8_2026Ganjil_Bab I-V.docx` | **laporan** Bab I–V + Daftar Pustaka |
| `Proyek Anmedsos.docx` | template/draf Bab I–III yang menjadi dasar laporan |
| `FinalProject_Anmedsos_kelompok 8_2026Ganjil_source_code.zip` | paket source code untuk dikumpulkan (tanpa data dan kredensial) |
| `Diagram Arsitektur Sistem.drawio` | sumber diagram arsitektur (Gambar 3.1 di laporan memakai versi PNG terbaru) |
| `Draft RPS.pdf` | RPS mata kuliah, termasuk rubrik penilaian final project |
| `arsip/` | **tidak disertakan** di folder ini. Kode dan draf lama tidak diperlukan untuk menjalankan ulang hasil akhir. |

## Menjalankan ulang

Urutan lengkap, perintah, waktu, dan lingkungan Python ada di
`P4_ANALISIS/README.md` bagian 1–2. Singkatnya:

```bash
# dari folder akar proyek (folder README ini), lingkungan analisis (conda env tf-gpu-38)
python P4_ANALISIS/label_final/siapkan_label.py
python P4_ANALISIS/label_final/gabung_label.py
python P4_ANALISIS/label_final/latih_indobert.py
#   lalu jalankan notebook P4_ANALISIS/uji fleiss kappa.ipynb dan B_analisis.ipynb

# tipe aktor (RQ4): isi kolom diperiksa di lembar, lalu
python P4_ANALISIS/tipe_aktor/tipe_aktor.py gabung

# lingkungan alat (Python 3.10+)
python P4_ANALISIS/laporan/siapkan_gephi.py   # GEXF siap render untuk Gambar 4.1
#   ekspor PNG dari Gephi, lihat P4_ANALISIS/README.md bagian 1a
python P4_ANALISIS/laporan/susun.py
```

## Jangan dibagikan

`P3_X/cookies.json` berisi kredensial akun X (`auth_token`, `ct0`). Berkas ini
tidak termasuk dalam paket source code yang dikumpulkan.
