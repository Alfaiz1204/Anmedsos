"""Langkah 5a: gabungkan label manual, hitung validasi, tulis label final.

Masukan
  lembar_label_manual.xlsx  diisi peneliti (27 Nov). Untuk 93 baris, peneliti
                            membaca RINGKASAN buatan AI, bukan teks asli; konteks
                            di semua baris juga ringkasan. Dicatat di kolom
                            `teks_asli_dibaca` dan dilaporkan terpisah.
  kunci_lembar.csv          nomor baris -> kunci -> tujuan (seri/validasi)
  label_voting3.csv         voting 3 LLM run v3 + split

Keluaran
  label_manual_final.csv    422 label manual + penanda teks asli dibaca
  label_final.csv           satu baris per teks unik: label_final + sumbernya
  validasi_label.txt        akurasi, F1 makro, kappa Cohen, matriks kekeliruan
  ../hasil/validasi_laporan.txt  salinan laporan validasi untuk Bab III
  ../hasil/posts_sentimen.csv, ../hasil/replies_sentimen.csv
                            kolom sentimen diganti label final (dibaca B_analisis).
                            Salinan sebelum diubah: *.sebelum_label_final.csv
"""
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, cohen_kappa_score,
                             confusion_matrix, f1_score)

FOLDER = Path(__file__).resolve().parent
sys.path.insert(0, str(FOLDER))
import siapkan_label as S  # noqa: E402

HASIL = FOLDER.parent / 'hasil'
KATEGORI = S.KATEGORI
TAG = {'gemma4_12b': 'gemma4:12b', 'qwen3_5_9b': 'qwen3.5:9b',
       'gpt_oss_20b': 'gpt-oss:20b'}


def rapi(teks):
    return ' '.join(str(teks).split())


def label_manual():
    kunci = pd.read_csv(S.BERKAS_KUNCI, dtype=str)
    label = pd.read_csv(S.BERKAS_LABEL, dtype=str, keep_default_na=False)
    diisi = pd.read_excel(S.BERKAS_LEMBAR, sheet_name='Label_manual',
                          dtype=str).fillna('')
    asli = kunci.merge(label[['kunci', 'teks']], on='kunci', validate='one_to_one')
    gabung = asli.merge(diisi[['no', 'teks', 'label_manual', 'catatan']], on='no',
                        suffixes=('', '_dibaca'), validate='one_to_one')
    gabung['label_manual'] = gabung['label_manual'].str.strip().str.lower()
    salah = gabung[~gabung['label_manual'].isin(KATEGORI)]
    assert salah.empty, 'label manual kosong/tidak sah di nomor: %s' % salah['no'].tolist()
    gabung['teks_asli_dibaca'] = [rapi(a) == rapi(b) for a, b in
                                  zip(gabung['teks'], gabung['teks_dibaca'])]
    keluar = gabung[['no', 'kunci', 'tujuan', 'label_manual', 'teks_asli_dibaca',
                     'catatan']]
    keluar.to_csv(FOLDER / 'label_manual_final.csv', index=False,
                  encoding='utf-8-sig')
    return keluar


def ukur(benar, tebak):
    return {'n': len(benar),
            'akurasi': accuracy_score(benar, tebak),
            'f1_makro': f1_score(benar, tebak, labels=KATEGORI, average='macro',
                                 zero_division=0),
            'kappa': cohen_kappa_score(benar, tebak, labels=KATEGORI)}


def laporan_validasi(data, manual):
    val = manual[manual['tujuan'] == 'validasi'].merge(data, on='kunci')
    baris = []
    tulis = baris.append
    tulis('VALIDASI LABEL LLM TERHADAP LABEL MANUAL PENELITI')
    tulis('=' * 66)
    tulis('Sampel: %d teks acak dari data uji (tanpa teks seri), dilabel buta.'
          % len(val))
    tulis('Catatan: untuk %d teks, peneliti melabeli ringkasan buatan AI, bukan'
          % int((~val['teks_asli_dibaca']).sum()))
    tulis('teks asli; konteks yang dibaca di semua teks juga ringkasan. Karena itu')
    tulis('angka dilaporkan untuk semua sampel dan untuk teks asli saja.')
    tulis('')
    pembanding = [('voting 3 LLM (label final)', 'label_voting')] + \
                 [(TAG[m], 'label_' + m) for m in S.MODEL]
    for judul, subset in (('SEMUA SAMPEL', val),
                          ('HANYA TEKS ASLI DIBACA', val[val['teks_asli_dibaca']])):
        tulis('%s (n = %d)' % (judul, len(subset)))
        tulis('  %-28s %8s %9s %8s' % ('label dibanding manual', 'akurasi',
                                       'F1 makro', 'kappa'))
        for nama, kolom in pembanding:
            h = ukur(subset['label_manual'], subset[kolom])
            tulis('  %-28s %8.3f %9.3f %8.3f' % (nama, h['akurasi'],
                                                  h['f1_makro'], h['kappa']))
        cm = confusion_matrix(subset['label_manual'], subset['label_voting'],
                              labels=KATEGORI)
        tulis('  Matriks kekeliruan (baris = manual, kolom = voting 3 LLM):')
        tulis('  %10s' % '' + ''.join('%9s' % k for k in KATEGORI))
        for k, isi in zip(KATEGORI, cm):
            tulis('  %10s' % k + ''.join('%9d' % v for v in isi))
        tulis('')
    seri = manual[manual['tujuan'] == 'seri']
    tulis('Teks seri dilabel manual: %d (teks asli dibaca: %d)'
          % (len(seri), int(seri['teks_asli_dibaca'].sum())))
    tulis('  sebaran: ' + ', '.join('%s %d' % (k, int((seri['label_manual'] == k).sum()))
                                    for k in KATEGORI))
    teks = '\n'.join(baris)
    (FOLDER / 'validasi_label.txt').write_text(teks + '\n', encoding='utf-8')
    (HASIL / 'validasi_laporan.txt').write_text(teks + '\n', encoding='utf-8')
    return teks


def tulis_ke_hasil(data):
    """Ganti label di berkas yang dibaca B_analisis (ID-nya utuh)."""
    peta = data.set_index('kunci')
    for nama in ('posts_sentimen.csv', 'replies_sentimen.csv'):
        jalur = HASIL / nama
        cadangan = HASIL / nama.replace('.csv', '.sebelum_label_final.csv')
        if not cadangan.exists():
            shutil.copy2(jalur, cadangan)
        d = pd.read_csv(cadangan, dtype=str, keep_default_na=False)
        k = d['kunci_llm'].str.strip()
        ada = k != ''
        assert k[ada].isin(peta.index).all(), 'kunci tak dikenal di ' + nama
        for kolom, sumber in [('sentimen', 'label_final'),
                              ('sentimen_final', 'label_final'),
                              ('status_voting', 'status_voting'),
                              ('sumber_label', 'sumber_label')] + \
                             [('label_' + m, 'label_' + m) for m in S.MODEL]:
            d[kolom] = ''
            d.loc[ada, kolom] = peta.loc[k[ada], sumber].values
        d.to_csv(jalur, index=False, encoding='utf-8-sig')
        print('  %-22s %6d baris, %6d berlabel  (cadangan: %s)'
              % (nama, len(d), int(ada.sum()), cadangan.name))


def main():
    manual = label_manual()
    data = pd.read_csv(S.BERKAS_LABEL, dtype=str, keep_default_na=False)
    seri = manual[manual['tujuan'] == 'seri'].set_index('kunci')['label_manual']
    data['label_final'] = data['label_voting']
    data['sumber_label'] = 'voting_3'
    jadi_manual = data['kunci'].isin(seri.index)
    assert set(data.loc[jadi_manual, 'status_voting']) == {'seri'}
    assert jadi_manual.sum() == (data['status_voting'] == 'seri').sum()
    data.loc[jadi_manual, 'label_final'] = seri.loc[data.loc[jadi_manual, 'kunci']].values
    data.loc[jadi_manual, 'sumber_label'] = 'manual_seri'
    assert data['label_final'].isin(KATEGORI).all()
    data.to_csv(FOLDER / 'label_final.csv', index=False, encoding='utf-8-sig')

    print(laporan_validasi(data, manual))
    print('\nSebaran label final (%d teks unik): ' % len(data)
          + ', '.join('%s %.1f%%' % (k, 100.0 * (data['label_final'] == k).mean())
                      for k in KATEGORI))
    print('\nMenulis label final ke berkas yang dibaca B_analisis:')
    tulis_ke_hasil(data)


if __name__ == '__main__':
    main()
