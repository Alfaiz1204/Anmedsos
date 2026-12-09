# data_mentah

Folder ini menyimpan dua berkas hasil scraping dari `1_pengumpulan_data/scrape_x_saham.py`:

| Berkas | Isi |
|---|---|
| `x_saham_posts_3months.csv` | 1.440 unggahan utama: akun pengunggah, teks, jumlah penayangan, kategori kata kunci |
| `x_saham_replies_3months.csv` | 11.421 baris balasan: akun pembalas, akun yang dibalas, teks, `parent_comment_id`, `parent_author`, `reply_level` |

Kedua berkas tidak diubah oleh tahap analisis mana pun. Isinya memuat nama akun dan
teks cuitan, sehingga tidak di-commit ke git (lihat `.gitignore`).
