"""Kumpulkan label SEMUA model per baris data untuk uji Fleiss' kappa.

Kolom label setiap model (5 kolom run v3, 3 kolom run dasar, gemini, salinan
gpt, claude) hanya tersimpan di CSV sentimen lama yang pernah tersimpan lewat
Excel, sehingga kolom ID-nya rusak (notasi ilmiah). Kolom labelnya sendiri utuh.
Skrip ini mengambil kolom label dari berkas lama itu dan memasangkannya dengan
ID yang utuh dari P4_ANALISIS/hasil/*.sebelum_label_final.csv, berdasarkan
urutan baris (keduanya sejajar dengan data mentah x_saham_*_3months.csv).
Kesejajaran diperiksa dulu lewat kolom nama akun dan kunci teks.

Keluaran (folder ini):
  label_semua_model_posts.csv
  label_semua_model_replies.csv
Dibaca oleh 'uji fleiss kappa.ipynb'.
"""
from pathlib import Path

import pandas as pd

FOLDER = Path(__file__).resolve().parent
PROYEK = FOLDER.parent.parent
LAMA = PROYEK / 'arsip' / 'csv_sentimen_lama'
HASIL = FOLDER.parent / 'hasil'

PASANGAN = [
    ('posts', 'posts_sentimen.csv', ['tweet_id'], 'nama_akun'),
    ('replies', 'replies_sentimen.csv', ['tweet_id', 'id_komentar'], 'nama_akun_komentar'),
]


def main():
    for nama, berkas, kolom_id, kolom_cek in PASANGAN:
        lama = pd.read_csv(LAMA / berkas, sep=';', dtype=str, encoding='utf-8-sig',
                           engine='python', keep_default_na=False)
        utuh = pd.read_csv(HASIL / berkas.replace('.csv', '.sebelum_label_final.csv'),
                           dtype=str, keep_default_na=False)
        assert len(lama) == len(utuh), (berkas, len(lama), len(utuh))
        # kesejajaran baris: nama akun harus sama persis di setiap baris
        assert (lama[kolom_cek].str.strip().values
                == utuh[kolom_cek].str.strip().values).all(), 'baris tidak sejajar'
        # kunci teks juga sama, kecuali yang rusak (notasi ilmiah) atau kosong di berkas lama
        rusak = lama['kunci_llm'].str.contains('E+', regex=False)
        kosong = lama['kunci_llm'].str.strip() == ''
        beda = (lama['kunci_llm'] != utuh['kunci_llm']) & ~rusak & ~kosong
        assert not beda.any(), 'kunci_llm berbeda pada %d baris' % int(beda.sum())

        label = [c for c in lama.columns if c.startswith('label_') or c == 'sentimen_gpt']
        keluar = pd.concat([utuh[kolom_id + ['kunci_llm', 'jenis_teks']],
                            lama[label]], axis=1)
        jalur = FOLDER / ('label_semua_model_%s.csv' % nama)
        keluar.to_csv(jalur, index=False, encoding='utf-8-sig')
        print('%-8s %6d baris, %2d kolom label, %d kunci rusak dipulihkan -> %s'
              % (nama, len(keluar), len(label), int(rusak.sum()), jalur.name))


if __name__ == '__main__':
    main()
