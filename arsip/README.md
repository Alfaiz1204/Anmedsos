# arsip: kode dan berkas yang tidak digunakan untuk hasil akhir

Berkas di folder ini disimpan untuk jejak kerja. Tidak ada skrip atau notebook
di luar folder ini yang membaca isinya, dan hasil akhir dapat dijalankan ulang
tanpa folder ini.

| Folder / berkas | Isi | Alasan diarsipkan |
|---|---|---|
| `laporan_docx/` | `susun.py`, `alat.py`, `pustaka.py`, `isi_indobert.py`, `isi_tipe_aktor.py` | Penyusun laporan DOCX dari template. Laporan final sekarang ditulis di Google Docs, dan `susun.py` masih memuat bagian tipe aktor. |
| `tipe_aktor/` | `tipe_aktor.py`, `usulan_tipe.csv`, `lembar_tipe_aktor*.xlsx` | Klasifikasi manual tujuh tipe aktor. Keputusan 6 Desember 2026: tipe aktor tidak digunakan lagi; RQ4 memakai 50 akun berderajat tertinggi dan sentimen. |
| `label_final/prompt_v4.txt` | prompt pelabelan versi lama | Label final memakai prompt run v3 di `label_llm_v3/versi_model.json`. |
| `gambar_draf/` | `Draf balasan.png`, `Draf balasan 2.png` | Draf ekspor Gephi. Gambar 4.1 menggunakan `hasil/gambar/gambar_4_1_jaringan_balasan_gephi.png`. |
| `gambar_draf/gambar2_jaringan_balasan_matplotlib.*` | gambar jaringan balasan versi Matplotlib beserta kode selnya dari `B_analisis.ipynb` | Laporan menggunakan versi Gephi untuk Gambar 4.1. |
| `Diagram Arsitektur Sistem.drawio` | diagram arsitektur lama | Diganti `diagram/Diagram Arsitektur Penelitian.drawio`. |

Berkas di atas, kecuali `gambar2_jaringan_balasan_matplotlib.*`, dipulihkan dari riwayat git
(commit `456d069` dan sebelumnya) tanpa perubahan isi. Kedua berkas `gambar2_*` dipindahkan
dari `B_analisis.ipynb` dan folder hasil pada 9 Desember 2026.
