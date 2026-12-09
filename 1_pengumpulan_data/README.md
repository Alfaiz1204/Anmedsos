# 1_pengumpulan_data: scraping percakapan saham di X

Mengambil unggahan bertema saham dan seluruh pohon balasannya dari X, lalu
menyimpannya sebagai dua CSV di folder `data_mentah/`. Tahap sesudahnya ada di
`2_pelabelan_sentimen/` dan `3_analisis_jaringan/`.

## Persiapan

```bash
pip install "twifork[impersonate]" pandas
```

`twifork` adalah fork `twikit` yang tetap di-import sebagai `twikit`. Butuh
**Python 3.10+**. Login dengan kata sandi sudah dimatikan X, jadi autentikasinya
lewat cookie.

Ambil cookie dari browser yang sudah login ke x.com: DevTools → Application →
Cookies → `https://x.com`, salin nilai `auth_token` dan `ct0`, lalu simpan
sebagai `1_pengumpulan_data/cookies.json` (contoh format: `cookies.json.example`):

```json
{ "auth_token": "xxxxxxxx", "ct0": "yyyyyyyy" }
```

Cookie setara kredensial akun penuh: jangan dibagikan atau dikumpulkan.

## Menjalankan

```bash
python 1_pengumpulan_data/scrape_x_saham.py
# -> data_mentah/x_saham_posts_3months.csv, data_mentah/x_saham_replies_3months.csv
```

Kemajuan disimpan di `1_pengumpulan_data/.cache_x/replies.jsonl`. Kalau proses terputus karena
rate limit atau koneksi, jalankan ulang; unggahan yang sudah selesai dilewati.
Hapus folder itu untuk mulai dari nol.

## Kata kunci

Lima kelompok (`keyword_group`), total 60 kata kunci; 57 di antaranya
menghasilkan unggahan.

| Kelompok | Isi |
|---|---|
| `Emiten_Bluechip` | `$BBCA`, `$BBRI`, `$BMRI`, `$TLKM`, `$ASII`, `$BBNI`, `$AMMN`, `$BREN`, `$TPIA`, `$ICBP`, dan varian tanpa `$` |
| `Emiten_Volatil` | `$GOTO`, `$BUMI`, `$CUAN`, `$PANI`, `$BRPT`, `$DEWA`, `$RAJA`, `$COCO`, `$SQMI`, dan varian tanpa `$` |
| `Makro_Pasar` | IHSG, Bursa Efek Indonesia, pasar saham Indonesia, indeks harga saham gabungan |
| `Geopolitik_Ekonomi` | suku bunga The Fed, inflasi, geopolitik, tarif Trump, rupiah melemah, BI rate |
| `Slang_Sentimen` | IHSG merah/hijau, nyangkut, cut loss, pom pom, bandar, serok, ARA, ARB, saham gorengan |

Daftar lengkapnya ada di `KEYWORD_GROUPS` pada `scrape_x_saham.py`.

## Setelan

Semua ada di bagian KONFIGURASI `scrape_x_saham.py`.

| Konstanta | Nilai | Arti |
|---|---|---|
| `RENTANG_HARI` | 90 | jendela waktu pencarian |
| `BAHASA` | `""` | tanpa filter bahasa; deteksi bahasa X sering salah pada cuitan pendek |
| `MIN_BALASAN_CARI` | 0 | `min_replies:` tidak digunakan; unggahan tanpa balasan tetap dicatat |
| `POST_PER_KEYWORD` | 40 | target unggahan per kata kunci |
| `MAKS_KEDALAMAN` | 3 | kedalaman pohon balasan |
| `JEDA` | 5–9 detik | jeda acak antar permintaan; di bawah ~4 detik X memutus koneksi |

## Batasan untuk laporan

- Data diambil lewat pustaka tidak resmi, bukan X API berbayar. Hasil pencarian
  X tidak dijamin lengkap, jadi dataset ini sampel, bukan populasi.
- `view_count` bisa kosong pada cuitan lama atau dari akun terkunci.
- Hanya balasan yang diambil; kutipan (quote) dan retweet tidak dijadikan relasi.

## Risiko

Pustaka tidak resmi mengakses X lewat endpoint internal, sehingga akun yang
digunakan bisa dibatasi. Gunakan akun sekunder dan jangan menurunkan `JEDA`.
