# P4_ANALISIS — pelabelan sentimen, jaringan, dan statistik

Folder ini mengerjakan semua tahap setelah scraping (`P3_X/`): label sentimen
final, uji kesepakatan pelabel, fine-tune IndoBERT, pembentukan graf,
sentralitas, uji statistik, gambar, dan penyusunan laporan Bab I–V.

> Ringkasnya: **data mentah** (`x_saham_*_3months.csv`) → **label 3 LLM**
> (`label_llm_v3/`) → **label final** (`label_final/`) → **analisis jaringan**
> (`B_analisis.ipynb`) → **laporan** (`laporan/susun.py`).

## 1. Alur dan statusnya

| # | Tahap | Jalankan | Waktu | Keluaran utama | Campur tangan manual |
|---|---|---|---|---|---|
| 0 | Scraping X | `P3_X/scrape_x_saham.py` (lihat `P3_X/README.md`) | ± jam | `x_saham_posts_3months.csv`, `x_saham_replies_3months.csv` | ekspor cookie |
| 1 | Pelabelan 5 LLM lewat Ollama (run v3) | dijalankan di komputer lain, lihat catatan di bawah | ± jam | `../label_llm_v3/` | — |
| 2 | Label final: voting 3 LLM, split, lembar manual | `python P4_ANALISIS/label_final/siapkan_label.py` | detik | `label_voting3.csv`, `lembar_label_manual.xlsx` | — |
| 3 | Label manual 272 seri + 150 validasi | isi `lembar_label_manual.xlsx` | ± 1–2 jam | — | **ya** |
| 4 | Gabung label + validasi | `python P4_ANALISIS/label_final/gabung_label.py` | detik | `label_final.csv`, `validasi_label.txt`, `hasil/*_sentimen.csv` | — |
| 5 | Kumpulkan label semua model | `python P4_ANALISIS/label_final/kumpulkan_label_model.py` | detik | `label_semua_model_*.csv` | — |
| 6 | Uji Fleiss' kappa | jalankan `uji fleiss kappa.ipynb` | ± 1 menit | `hasil/uji_fleiss_kappa.xlsx` | — |
| 7 | Fine-tune IndoBERT + pembanding | `python P4_ANALISIS/label_final/latih_indobert.py` | ± 8 menit (GPU 6 GB) | `hasil/indobert/` | — |
| 8 | Graf, sentralitas, statistik, gambar | jalankan `B_analisis.ipynb` | ± 11 menit | `hasil/*.gexf`, tabel, gambar 1–5 | — |
| 9 | Tipe aktor 50 akun teratas | `tipe_aktor/tipe_aktor.py buat`, isi lembar, lalu `gabung`, ulangi langkah 8 | ± 30 menit | `hasil/peringkat_top50.csv`, `hasil/rekap_tipe_aktor.csv`, `tipe_aktor/catatan_klasifikasi.csv` | **ya**: lembar sudah berisi bukti profil 6 Des 2026; peneliti memeriksa tiap baris dan mengisi `diperiksa = ya` |
| 10 | Gambar 4.1 dengan Gephi | `python P4_ANALISIS/laporan/siapkan_gephi.py`, lalu ekspor di Gephi (bagian 1a) | ± 2 menit + 5 menit | `hasil/graf_balasan_gephi.gexf`, `laporan/gambar/gambar2_jaringan_balasan_gephi.png` | **ya** (ekspor PNG) |
| 11 | Laporan Bab I–V | `python P4_ANALISIS/laporan/susun.py` | detik | `../FinalProject_Anmedsos_kelompok 8_2026Ganjil_Bab I-V.docx` | — |

Jalankan semua perintah dari folder akar proyek (folder yang berisi `README.md`,
`P3_X/`, dan `P4_ANALISIS/`). Langkah 2–9 memakai lingkungan analisis, langkah 0,
10, dan 11 memakai lingkungan alat (bagian 2).

`susun.py` mengisi bagian tipe aktor di Bab III, IV, dan V secara otomatis dari
`hasil/peringkat_top50.csv` setelah `tipe_aktor.py gabung` menyalin 50 akun yang
sudah diperiksa. Selama belum lengkap, penanda kuning `[[...]]` dipertahankan.
Gambar 4.1 memakai `laporan/gambar/gambar2_jaringan_balasan_gephi.png` bila berkas
itu ada; bila belum ada, versi matplotlib dipakai.

### 1a. Ekspor Gambar 4.1 dari Gephi

`siapkan_gephi.py` membaca `hasil/graf_balasan.gexf` dan menulis
`hasil/graf_balasan_gephi.gexf` berisi 1.490 simpul yang sama dengan Gambar 4.1
versi matplotlib. Posisi ForceAtlas2 (implementasi NetworkX, seed 1), warna
komunitas Louvain, ukuran simpul, dan label sepuluh akun teratas sudah tersimpan
di berkas itu.

1. Buka Gephi (0.10 atau lebih baru), **File → Open** → `hasil/graf_balasan_gephi.gexf`,
   pilih *New workspace*, lalu OK.
2. Tab **Preview**, pilih preset *Default*. Pada panel kiri:
   - *Nodes* → *Border Width* 0,3.
   - *Node Labels* → centang *Show Labels*, **hilangkan centang *Proportional size***,
     font 24, *Outline size* 3 (garis putih agar label terbaca).
   - Bila simpul masih terlalu kecil atau besar: tab Overview → *Appearance* →
     *Nodes* → ikon ukuran → *Ranking* → `Derajat`, atur *Min size* dan *Max size*
     (mis. 8 dan 80), lalu *Apply*.
   - *Edges* → *Thickness* 0,5, *Opacity* 20, hilangkan centang *Curved*.
3. Klik **Refresh** dan periksa tampilannya.
4. **Export: SVG/PDF/PNG** → PNG, atur resolusi 3000 × 3000 piksel, simpan sebagai
   `P4_ANALISIS/laporan/gambar/gambar2_jaringan_balasan_gephi.png`.
5. Jalankan ulang `python P4_ANALISIS/laporan/susun.py`.

Jangan menjalankan layout lain di tab Overview kecuali posisinya memang ingin
diubah; posisi dari berkas sudah merupakan hasil ForceAtlas2 (*scaling* 40,
*gravity* 0,05 dengan *strong gravity*, 600 iterasi, halo simpul untuk mencegah
penumpukan). Bila dua label bertumpuk, layout *Label Adjust* di Overview boleh
dijalankan beberapa detik; layout ini hanya menggeser simpul berlabel sedikit.

**Catatan langkah 1.** Pelabelan LLM dijalankan pada GPU NVIDIA RTX A4000
(16 GB) dengan Ollama 0.40.3. Skrip penjalannya tidak tersimpan di folder proyek
ini; jejaknya lengkap di `../label_llm_v3/`:

| Berkas | Isi |
|---|---|
| `versi_model.json` | teks prompt sistem lengkap, SHA-1 prompt, tag + digest + kuantisasi tiap model, suhu 0, seed 42, `num_ctx` 4096 |
| `label_<model>.jsonl` | jawaban mentah tiap model per teks |
| `unit_teks.csv` | 12.081 teks unik (kunci, jenis, konteks, teks) |
| `label_voting.csv` | label kelima model per teks |
| `laporan_pelabelan.txt` | ringkasan run |

Dari lima model itu, label final hanya memakai tiga yang disebut di Bab III
(gemma4:12b, qwen3.5:9b, gpt-oss:20b). Dua tag qwen2.5 tidak ikut voting karena
pada dasarnya satu model dengan kuantisasi berbeda (Cohen's kappa antarkeduanya
0,79).

**Catatan langkah 3.** Untuk 93 dari 422 teks pada lembar manual, peneliti
membaca ringkasan buatan AI, bukan teks aslinya. Label itu tetap dipakai dan
dilaporkan terbuka di Bab III; `gabung_label.py` mencatatnya di kolom
`teks_asli_dibaca` dan menghitung validasi dua kali (semua teks, dan hanya teks
yang dibaca utuh).

## 2. Lingkungan

Ada dua lingkungan Python.

**Analisis** — conda env `tf-gpu-38` (Python 3.8.20), dipakai langkah 2–9.

```bash
conda create -n tf-gpu-38 python=3.8
conda activate tf-gpu-38
pip install torch==2.4.1 --index-url https://download.pytorch.org/whl/cu118
pip install -r P4_ANALISIS/requirements.txt
```

**Alat** — Python 3.10+ (yang dipakai: Miniconda base, Python 3.13.9), untuk
scraping, pengambilan profil, dan penyusunan laporan.

```bash
pip install -r P4_ANALISIS/requirements-alat.txt
```

Penyusunan laporan diperiksa dengan membuka DOCX di Microsoft Word lalu
mengekspornya ke PDF (tidak wajib untuk menjalankan ulang).

### Penjaga TensorFlow

TensorFlow yang terpasang di kedua kernel rusak (`tf-gpu-38`: protobuf terlalu
baru; `Python310`: NumPy 2 untuk TensorFlow NumPy 1). `transformers` otomatis
mengimpor TensorFlow kalau mendeteksinya, lalu ikut gagal. Karena itu
`konfig.py` memasang `USE_TF=0`, `USE_FLAX=0`, `USE_JAX=0` saat diimpor:
**`konfig` harus diimpor sebelum `transformers`**. Semua skrip dan notebook di
folder ini sudah mengikutinya. Jangan pakai kernel bernama `python3` yang
menunjuk Python 3.8 di PATH (tanpa pandas).

## 3. Isi folder

```
P4_ANALISIS/
├── konfig.py                 parameter terpusat + penjaga TensorFlow
├── pustaka.py                fungsi graf, sentralitas, statistik (dipanggil notebook)
├── B_analisis.ipynb          RQ1–RQ4: graf, sentralitas, uji statistik, gambar 1–5
├── uji fleiss kappa.ipynb    kesepakatan antar-LLM (trio final + pembanding)
├── label_final/              label final, validasi, fine-tune IndoBERT
├── tipe_aktor/               klasifikasi tipe aktor 50 akun teratas (RQ4)
├── laporan/                  penyusun laporan Bab I–V dari template, isi_tipe_aktor.py,
│                             siapkan_gephi.py (GEXF siap render Gephi)
├── hasil/                    semua keluaran (tabel, graf GEXF, gambar, model)
└── requirements*.txt
```

Berkas penting di `hasil/`:

| Berkas | Dipakai di laporan |
|---|---|
| `posts_sentimen.csv`, `replies_sentimen.csv` | label final per baris (dibaca `B_analisis`) |
| `uji_fleiss_kappa.xlsx` | Tabel 4.1 (kappa); lembar *Keterangan* menjelaskan isinya |
| `validasi_laporan.txt` | Tabel 4.2 |
| `indobert/laporan_indobert.txt` | Tabel 4.3; bobot model di `indobert/model/` |
| `properti_global.csv`, `metrik_tipologi.csv` | Tabel 4.4, tipologi Himelboim |
| `derajat_unggahan.csv` | Tabel 4.5, RQ1–RQ3 |
| `peringkat_top50.csv`, `sentralitas_akun.csv`, `sentralitas_tanpa_dominan.csv` | Tabel 4.7, RQ4 |
| `graf_balasan.gexf`, `graf_komentar.gexf`, `graf_proyeksi.gexf` | Gephi |
| `gambar1`–`gambar5` `.png` | Gambar 4.1–4.5 |

## 4. Angka utama

| Ukuran | Nilai |
|---|---|
| Teks unik dilabeli / seri manual | 12.081 / 272 (2,3%) |
| Fleiss' kappa trio final, unggahan / balasan | 0,620 [0,593; 0,646] / 0,573 [0,562; 0,583] |
| Validasi voting 3 LLM vs manual (n = 150) | akurasi 0,680, F1 makro 0,696, kappa 0,494 |
| IndoBERT fine-tune vs label final (uji, n = 2.421) | akurasi 0,776, F1 makro 0,731, kappa 0,615 |
| mdhugol siap pakai vs label final | akurasi 0,644, F1 makro 0,574, kappa 0,388 |
| Graf balasan | 6.716 akun, 9.346 sisi, 130 komunitas, Q = 0,691 |
| Tipologi | Broadcast Network (resiprositas 0,132, E-I −0,650) |
| RQ1 pangsa 10% unggahan teratas / Gini | 59,7% / 0,735 |
| RQ2 Kruskal-Wallis derajat | H = 8,289, p = 0,082 (tidak berbeda) |
| RQ3 Spearman penayangan vs pembalas unik | ρ = 0,689, p < 0,001 |
| RQ4 akun paling sentral | @LambeSahamjja, 34,6% derajat masuk, betweenness 0,801 |
| RQ4 sentimen aktor sentral vs lainnya | χ² = 9,670, p = 0,008, Cramér V = 0,038 |

## 5. Parameter (Bab III)

Semua ada di `konfig.py` atau di bagian atas skrip masing-masing.

| Parameter | Nilai | Letak |
|---|---|---|
| Suhu / seed / konteks LLM | 0 / 42 / 4.096 token | `label_llm_v3/versi_model.json` |
| Voting | mayoritas 2 dari 3; seri 1-1-1 dilabel manual | `siapkan_label.py` |
| Pembagian data | 80:20 StratifiedGroupKFold, dikelompokkan per teks, seed 42 | `siapkan_label.py` |
| Validasi manual | 150 teks acak dari data uji, tanpa teks seri | `siapkan_label.py` |
| Fine-tune | indobert-base-p1, pasangan teks-konteks, 3 epoch, lr 2e-5, batch 16, 256 token, warmup 10%, fp16, seed 42 | `latih_indobert.py` |
| Bootstrap SK kappa | 1.000 ulangan, seed 20261124 | `uji fleiss kappa.ipynb` |
| Seed Louvain | 1 | `konfig.py` |
| Ambang graf proyeksi | ≥ 2 unggahan bersama | `konfig.py` |
| Komentar tingkat 0 → pemilik unggahan | ya | `konfig.py` |
| Betweenness | eksak | `konfig.py` |
| Akun diklasifikasi tipe aktor | 50 | `konfig.py` |
| Taraf signifikansi | 0,05 | `konfig.py` |

## 6. Panduan demo presentasi (± 5 menit)

Rubrik presentasi meminta live demo kode, bukan cuplikan di slide. Urutan yang
aman dan cepat:

1. **Konfigurasi** — buka `konfig.py`: semua parameter Bab III di satu tempat.
2. **Label final** — jalankan `python P4_ANALISIS/label_final/gabung_label.py`
   (beberapa detik). Hasil validasi tercetak di layar; keluarannya sama setiap
   kali dijalankan.
3. **Kesepakatan pelabel** — di `uji fleiss kappa.ipynb`, jalankan semua sel
   (± 1 menit); tunjukkan baris `TRIO FINAL` dan sel verifikasi rumus.
4. **Jaringan** — di `B_analisis.ipynb`, jalankan sel pembentukan graf (± 3 detik);
   untuk sel lain tunjukkan keluaran yang sudah tersimpan, karena betweenness
   eksak memakan beberapa menit.
5. **Performa** — tunjukkan `hasil/indobert/laporan_indobert.txt`: waktu latih
   5,5 menit, inferensi 13,2 detik untuk 2.421 teks, F1 makro 0,731.
6. **Gephi** — buka hasil render jaringan balasan.

`siapkan_label.py` sengaja menolak berjalan kalau lembar manual sudah diisi, jadi
jangan dipakai untuk demo.

## 7. Kode lama

Kode yang tidak dipakai untuk hasil akhir (pipeline pelabelan IndoBERT awal,
versi skrip dari `B_analisis`, `label_claude/`, `periksa_lembar.py`,
`ambil_profil.py`, dan `00_uji_model.py` untuk pemilihan model pembanding
mdhugol) tidak disertakan di folder ini. Folder `arsip/` yang dulu menyimpannya
tidak ada di folder proyek maupun di repositori. Hasil akhir tidak memerlukan
kode tersebut.

Berkas `hasil/*.sebelum_label_final.csv` **jangan dihapus**: itu berkas dasar
(ID utuh + kunci teks per baris) yang dibaca `gabung_label.py`.

## 8. Keamanan

`P3_X/cookies.json` berisi `auth_token` dan `ct0` akun X, setara kata sandi.
Jangan dikumpulkan, diunggah, atau dibagikan. Paket source code untuk
pengumpulan sudah mengecualikannya.
