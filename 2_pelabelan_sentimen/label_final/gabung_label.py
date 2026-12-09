"""Gabungkan label manual, ukur validasi, dan tulis label ke berkas analisis.

Untuk 93 baris lembar manual, peneliti membaca ringkasan buatan AI, bukan teks
aslinya. Baris itu ditandai di kolom teks_asli_dibaca dan validasi dihitung
dua kali: semua sampel dan hanya teks asli.

Keluaran:
  label_manual_final.csv        label manual per baris lembar
  label_final.csv               label_voting3.csv + label manual
  validasi_label.txt            (salinan di ../hasil/validasi_laporan.txt)
  ../hasil/posts_sentimen.csv, ../hasil/replies_sentimen.csv

    python 2_pelabelan_sentimen/label_final/gabung_label.py
"""
import sys
from pathlib import Path

import pandas as pd
from sklearn.metrics import (accuracy_score, cohen_kappa_score,
                             confusion_matrix, f1_score)

FOLDER = Path(__file__).resolve().parent
sys.path.insert(0, str(FOLDER))
import siapkan_label as S

HASIL = S.PROYEK / 'hasil'
POLAR = S.POLAR
KOLOM_LABEL = ['label_' + m for m in S.MODEL]
KOLOM_KUNCI = ['kunci_llm', 'jenis_teks', 'teks_dinilai', 'konteks_dinilai']
MENTAH = {'posts_sentimen.csv': S.PROYEK / 'data_mentah' / 'x_saham_posts_3months.csv',
          'replies_sentimen.csv': S.PROYEK / 'data_mentah' / 'x_saham_replies_3months.csv'}


def rapi(teks):
    return ' '.join(str(teks).split())


def label_manual():
    kunci = pd.read_csv(S.BERKAS_KUNCI, dtype=str)
    label = pd.read_csv(S.BERKAS_LABEL, dtype=str, keep_default_na=False)
    diisi = pd.read_excel(S.BERKAS_LEMBAR, sheet_name='Label_manual', dtype=str).fillna('')
    asli = kunci.merge(label[['kunci', 'teks']], on='kunci', validate='one_to_one')
    gabung = asli.merge(diisi[['no', 'teks', 'label_manual', 'catatan']], on='no',
                        suffixes=('', '_dibaca'), validate='one_to_one')
    gabung['label_manual'] = gabung['label_manual'].str.strip().str.lower()
    salah = gabung[~gabung['label_manual'].isin(S.KATEGORI)]
    assert salah.empty, 'label manual kosong/tidak sah di nomor %s' % salah['no'].tolist()
    gabung['teks_asli_dibaca'] = [rapi(a) == rapi(b) for a, b in
                                  zip(gabung['teks'], gabung['teks_dibaca'])]
    keluar = gabung[['no', 'kunci', 'tujuan', 'label_manual', 'teks_asli_dibaca', 'catatan']]
    keluar.to_csv(FOLDER / 'label_manual_final.csv', index=False, encoding='utf-8-sig')
    return keluar


def ukur(benar, tebak, kategori):
    return (accuracy_score(benar, tebak),
            f1_score(benar, tebak, labels=kategori, average='macro', zero_division=0),
            cohen_kappa_score(benar, tebak, labels=kategori))


def matriks(tulis, benar, tebak, kategori, judul):
    cm = confusion_matrix(benar, tebak, labels=kategori)
    tulis('  %s' % judul)
    tulis('  %14s' % '' + ''.join('%14s' % k for k in kategori))
    for k, isi in zip(kategori, cm):
        tulis('  %14s' % k + ''.join('%14d' % v for v in isi))


def laporan_validasi(data, manual):
    val = manual[manual['tujuan'] == 'validasi'].merge(data, on='kunci')
    val['polar_llm'] = (val['sentimen'] != 'netral').map({True: 'berpolaritas',
                                                          False: 'netral'})
    val['polar_manual'] = val['label_manual'].isin(POLAR).map({True: 'berpolaritas',
                                                               False: 'netral'})
    kelas_polar = ['berpolaritas', 'netral']

    baris = []
    tulis = baris.append
    tulis('VALIDASI LABEL LLM TERHADAP LABEL MANUAL')
    tulis('=' * 66)
    tulis('Sampel: %d teks acak dari data uji, dilabeli buta.' % len(val))
    tulis('Untuk %d teks, peneliti membaca ringkasan buatan AI, bukan teks asli.'
          % int((~val['teks_asli_dibaca']).sum()))
    tulis('')
    for judul, sub in (('SEMUA SAMPEL', val),
                       ('HANYA TEKS ASLI DIBACA', val[val['teks_asli_dibaca']])):
        tulis('%s (n = %d)' % (judul, len(sub)))
        a, f, k = ukur(sub['polar_manual'], sub['polar_llm'], kelas_polar)
        tulis('  1. Ada tidaknya sentimen: akurasi %.3f, F1 makro %.3f, kappa %.3f' % (a, f, k))
        matriks(tulis, sub['polar_manual'], sub['polar_llm'], kelas_polar,
                'baris = manual, kolom = LLM')
        dua = sub[(sub['polar_llm'] == 'berpolaritas') & (sub['polar_manual'] == 'berpolaritas')]
        tulis('  2. Arah sentimen pada teks yang berpolaritas menurut keduanya (n = %d)'
              % len(dua))
        tulis('     %-24s %8s %9s %8s' % ('label', 'akurasi', 'F1 makro', 'kappa'))
        for nama, kolom in [('voting 3 LLM', 'sentimen')] + \
                [(S.TAG[m], 'label_' + m) for m in S.MODEL]:
            a, f, k = ukur(dua['label_manual'], dua[kolom], POLAR)
            tulis('     %-24s %8.3f %9.3f %8.3f' % (nama, a, f, k))
        matriks(tulis, dua['label_manual'], dua['sentimen'], POLAR,
                'baris = manual, kolom = voting 3 LLM')
        tulis('')
    teks = '\n'.join(baris)
    (FOLDER / 'validasi_label.txt').write_text(teks + '\n', encoding='utf-8')
    (HASIL / 'validasi_laporan.txt').write_text(teks + '\n', encoding='utf-8')
    return teks


def tulis_ke_hasil(data):
    peta = data.set_index('kunci')
    for nama, mentah in MENTAH.items():
        sumber = pd.read_csv(HASIL / nama.replace('.csv', '.sebelum_label_final.csv'),
                             dtype=str, keep_default_na=False)
        kolom_mentah = list(pd.read_csv(mentah, nrows=0).columns)
        d = sumber[kolom_mentah + KOLOM_KUNCI].copy()
        k = d['kunci_llm'].str.strip()
        ada = k != ''
        assert k[ada].isin(peta.index).all(), 'kunci tak dikenal di ' + nama
        for kolom in KOLOM_LABEL + ['sentimen']:
            d[kolom] = ''
            d.loc[ada, kolom] = peta.loc[k[ada], kolom].values
        d.to_csv(HASIL / nama, index=False, encoding='utf-8-sig')
        print('  %-22s %6d baris, %6d berlabel, %6d berpolaritas'
              % (nama, len(d), int(ada.sum()), int(d['sentimen'].isin(POLAR).sum())))


def main():
    manual = label_manual()
    data = pd.read_csv(S.BERKAS_LABEL, dtype=str, keep_default_na=False)
    assert (data.loc[data['status_voting'] == 'seri', 'sentimen'] == 'netral').all()

    final = data.merge(manual[['kunci', 'tujuan', 'label_manual', 'teks_asli_dibaca']],
                       on='kunci', how='left')
    final.to_csv(FOLDER / 'label_final.csv', index=False, encoding='utf-8-sig')

    print(laporan_validasi(data, manual))
    print('Menulis label ke berkas analisis:')
    tulis_ke_hasil(data)


if __name__ == '__main__':
    main()
