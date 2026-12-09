# 3_analisis_jaringan: rincian analisis, lingkungan, dan parameter

Urutan menjalankan ulang seluruh tahap ada di `README.md` pada folder akar proyek.
Berkas ini menjelaskan rincian yang tidak muat di sana: ekspor Gambar 4.1 dari Gephi,
catatan pelabelan, lingkungan Python, isi folder `hasil/`, angka utama, dan parameter.

**Skema sentimen dua kelas.** Sebuah teks diberi sentimen negatif atau positif
hanya bila ketiga LLM menilainya berpolaritas; arahnya mengikuti mayoritas. Teks
lain bernilai `netral` dan tidak ikut analisis sentimen (proporsi, uji RQ4,
IndoBERT). Akun dan relasi dari teks netral tetap ada di semua graf, sehingga
tetap dihitung dalam sentralitas, komunitas Louvain, dan tipologi jaringan.

## 1. Gambar

| Gambar laporan | Berkas | Dibuat oleh |
|---|---|---|
| Gambar 4.1 | `hasil/gambar/gambar_4_1_jaringan_balasan_gephi.png` | Gephi, dari `hasil/graf_balasan_gephi.gexf` (`siapkan_gephi.py`) |
| Gambar 4.2 | `hasil/gambar/gambar_4_2_distribusi_derajat.png` | `buat_gambar.py` |
| Gambar 4.3 | `hasil/gambar/gambar_4_3_derajat_per_kategori.png` | `buat_gambar.py` |
| Gambar 4.4 | `hasil/gambar/gambar_4_4_penayangan_pembalas.png` | `buat_gambar.py` |
| Gambar 4.5 | `hasil/gambar/gambar_4_5_sentimen_aktor_sentral.png` | `buat_gambar.py` |

Gambar dari `buat_gambar.py` tidak memuat judul, karena judul ditulis sebagai keterangan
gambar di laporan. Angka pada gambar menggunakan format Indonesia.

### 1a. Ekspor Gambar 4.1 dari Gephi

`siapkan_gephi.py` membaca `hasil/graf_balasan.gexf` dan menulis
`hasil/graf_balasan_gephi.gexf` berisi 1.490 simpul dari komponen terbesar akun
berderajat minimal 2. Posisi ForceAtlas2 (implementasi NetworkX, seed 1), warna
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
   `hasil/gambar/gambar_4_1_jaringan_balasan_gephi.png`, lalu masukkan ke Gambar 4.1
   di Google Docs.

Jangan menjalankan layout lain di tab Overview kecuali posisinya memang ingin
diubah; posisi dari berkas sudah merupakan hasil ForceAtlas2 (*scaling* 40,
*gravity* 0,05 dengan *strong gravity*, 600 iterasi, halo simpul untuk mencegah
penumpukan). Bila dua label bertumpuk, layout *Label Adjust* di Overview boleh
dijalankan beberapa detik; layout ini hanya menggeser simpul berlabel sedikit.

**Catatan tahap 2 (pelabelan LLM).** Pelabelan LLM dijalankan pada GPU NVIDIA RTX A4000
(16 GB) dengan Ollama 0.40.3. Skrip penjalannya tidak tersimpan di folder proyek
ini; jejaknya lengkap di `2_pelabelan_sentimen/label_llm_v3/`:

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

**Catatan tahap 4 (label manual).** Untuk 93 dari 422 teks pada lembar manual, peneliti
membaca ringkasan buatan AI, tidak membaca teks aslinya. Label itu tetap digunakan dan
ditulis di Bab III; `gabung_label.py` mencatatnya di kolom
`teks_asli_dibaca` dan menghitung validasi dua kali (semua teks, dan hanya teks
yang dibaca utuh).

## 2. Lingkungan

Ada dua lingkungan Python.

**Analisis**: conda env `tf-gpu-38` (Python 3.8.20), untuk tahap 3 sampai 8 dan `buat_gambar.py`.

```bash
conda create -n tf-gpu-38 python=3.8
conda activate tf-gpu-38
pip install torch==2.4.1 --index-url https://download.pytorch.org/whl/cu118
pip install -r requirements.txt
```

**Alat**: Python 3.10+ (yang digunakan: Miniconda base, Python 3.13.9), untuk
scraping dan `siapkan_gephi.py`.

```bash
pip install -r requirements-alat.txt
```

### Penjaga TensorFlow

TensorFlow yang terpasang di kedua kernel rusak (`tf-gpu-38`: protobuf terlalu
baru; `Python310`: NumPy 2 untuk TensorFlow NumPy 1). `transformers` otomatis
mengimpor TensorFlow kalau mendeteksinya, lalu ikut gagal. Karena itu
`konfig.py` memasang `USE_TF=0`, `USE_FLAX=0`, `USE_JAX=0` saat diimpor:
**`konfig` harus diimpor sebelum `transformers`**. `latih_indobert.py` dan semua
notebook di folder ini sudah mengikutinya. Jangan gunakan kernel bernama `python3` yang
menunjuk Python 3.8 di PATH (tanpa pandas).

## 3. Isi folder `hasil/`

| Berkas | Digunakan di laporan |
|---|---|
| `posts_sentimen.csv`, `replies_sentimen.csv` | label final per baris (dibaca `B_analisis.ipynb`; tidak di-commit) |
| `uji_fleiss_kappa.xlsx`, `uji_fleiss_kappa.csv` | Tabel 4.1 (kappa); lembar *Keterangan* menjelaskan isinya |
| `validasi_laporan.txt` | Tabel 4.2 |
| `indobert/laporan_indobert.txt` | Tabel 4.3; bobot model di `indobert/model/` (tidak di-commit) |
| `properti_global.csv`, `metrik_tipologi.csv` | Tabel 4.4, tipologi Himelboim |
| `derajat_unggahan.csv`, `derajat_akun_bipartit.csv` | Tabel 4.5 dan 4.6, RQ1 sampai RQ3, Gambar 4.2 sampai 4.4 |
| `peringkat_top50.csv`, `sentralitas_akun.csv`, `sentralitas_tanpa_dominan.csv` | Tabel 4.7 dan 4.8, RQ4, Gambar 4.5 |
| `graf_balasan.gexf`, `graf_komentar.gexf`, `graf_proyeksi.gexf` | tiga graf untuk Gephi |
| `graf_balasan_gephi.gexf` | Gambar 4.1 |
| `gambar/` | Gambar 4.1 sampai 4.5 |

## 4. Angka utama

| Ukuran | Nilai |
|---|---|
| Teks unik dilabeli / berpolaritas | 12.081 / 6.218 (51,5%); negatif 81,9%, positif 18,1% |
| Fleiss' kappa dua kelas: semua / unggahan / komentar+balasan | 0,783 [0,767; 0,798] / 0,870 [0,836; 0,905] / 0,765 [0,747; 0,782] |
| Fleiss' kappa tiga kelas (pembanding) | 0,592 [0,582; 0,601]; 85,3% ketidaksepakatan melibatkan netral |
| Validasi ada tidaknya sentimen vs manual (n = 150) | akurasi 0,720, F1 makro 0,718, kappa 0,441 |
| Validasi arah sentimen vs manual (n = 47) | akurasi 0,979, F1 makro 0,960, kappa 0,921 |
| IndoBERT fine-tune vs label (uji, n = 1.215) | akurasi 0,914, F1 makro 0,839, kappa 0,679 |
| mdhugol siap pakai vs label (uji) | akurasi 0,851, F1 makro 0,751, kappa 0,503 |
| IndoBERT fine-tune vs manual berpolaritas (n = 60) | akurasi 0,983, F1 makro 0,978, kappa 0,957 |
| Graf balasan | 6.716 akun, 9.346 sisi, 130 komunitas, Q = 0,691 |
| Tipologi | Broadcast Network (resiprositas 0,132, E-I −0,650) |
| RQ1 pangsa 10% unggahan teratas / Gini | 59,7% / 0,735 |
| RQ2 Kruskal-Wallis derajat | H = 8,289, p = 0,082 (tidak berbeda) |
| RQ3 Spearman penayangan vs pembalas unik | ρ = 0,689, p < 0,001 |
| RQ4 akun paling sentral | @LambeSahamjja, 34,6% derajat masuk, betweenness 0,801 |
| RQ4 sentimen dominan 50 teratas vs lainnya (negatif/positif) | χ² (Yates) = 0,039, df = 1, p = 0,844, phi = 0,007 |
| RQ4 rata-rata porsi negatif, akun berpolaritas | 50 teratas 72,4% (41 akun) vs lainnya 85,5% (4.071 akun) |

## 5. Parameter (Bab III)

Semua ada di `konfig.py` atau di bagian atas skrip masing-masing.

| Parameter | Nilai | Letak |
|---|---|---|
| Suhu / seed / konteks LLM | 0 / 42 / 4.096 token | `2_pelabelan_sentimen/label_llm_v3/versi_model.json` |
| Sentimen | negatif/positif bila ketiga LLM berpolaritas, arah = mayoritas; selain itu netral | `siapkan_label.py` |
| Pembagian data | 80:20 StratifiedGroupKFold, dikelompokkan per teks, seed 42 | `siapkan_label.py` |
| Validasi manual | 150 teks acak dari data uji, tanpa teks seri | `siapkan_label.py` |
| Fine-tune | indobert-base-p1, pasangan teks-konteks, 3 epoch, lr 2e-5, batch 16, 256 token, warmup 10%, fp16, seed 42 | `latih_indobert.py` |
| Bootstrap SK kappa | 1.000 ulangan, seed 42 | `uji_fleiss_kappa.ipynb` |
| Seed Louvain | 1 | `konfig.py` |
| Ambang graf proyeksi | ≥ 2 unggahan bersama | `konfig.py` |
| Komentar tingkat 0 → pemilik unggahan | ya | `konfig.py` |
| Betweenness | eksak | `konfig.py` |
| Aktor sentral | 50 akun dengan derajat total tertinggi (70,7% derajat masuk; frekuensi harapan khi-kuadrat terkecil 5,09) | `konfig.py` |
| Taraf signifikansi | 0,05 | `konfig.py` |

## 6. Catatan berkas

`siapkan_label.py` tidak menimpa lembar manual yang sudah diisi. Split dan sampel
validasi dibaca dari `pembagian.csv`, jadi hasilnya sama setiap kali dijalankan.

Berkas `hasil/*.sebelum_label_final.csv` **jangan dihapus**: itu berkas dasar
(ID utuh + kunci teks per baris) yang dibaca `gabung_label.py`.

`2_pelabelan_sentimen/label_final/label_semua_model_*.csv` (tidak di-commit) adalah label run lama untuk
perbandingan prompt; tidak dibaca kode mana pun.

## 7. Kode lama

Kode dan berkas yang tidak digunakan untuk hasil akhir ada di `arsip/` (penyusun
DOCX `susun.py`, tipe aktor, prompt v4, draf gambar Gephi, gambar jaringan versi
Matplotlib). Lihat `arsip/README.md`. Kode lama lain (pipeline IndoBERT awal, `label_claude/`,
`periksa_lembar.py`, `ambil_profil.py`, `00_uji_model.py`) tidak tersimpan di
repositori.

## 8. Keamanan

`1_pengumpulan_data/cookies.json` berisi `auth_token` dan `ct0` akun X, setara kata sandi.
Jangan dikumpulkan, diunggah, atau dibagikan. Paket source code untuk
pengumpulan sudah mengecualikannya.
