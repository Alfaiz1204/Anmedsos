"""Label sentimen dari voting tiga LLM, pembagian data, dan lembar label manual.

Skema dua kelas: sebuah teks diberi sentimen negatif atau positif hanya bila
ketiga model menilainya berpolaritas, dan arahnya mengikuti mayoritas. Teks
lain ditandai netral (tidak berpolaritas); teks itu tetap ada di jaringan,
tetapi tidak ikut analisis sentimen.

Keluaran:
  label_voting3.csv         label tiap model, voting, sentimen, split
  pembagian.csv             split latih/uji dan sampel validasi, ditetapkan sekali
  lembar_label_manual.xlsx  lembar buta untuk label manual
  kunci_lembar.csv          nomor baris lembar -> kunci teks -> tujuan
  ringkasan_label.txt

Lembar yang sudah diisi tidak pernah ditimpa.

    python 2_pelabelan_sentimen/label_final/siapkan_label.py
"""
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parent
PROYEK = FOLDER.parent.parent
SUMBER = FOLDER.parent / 'label_llm_v3'

MODEL = ['gemma4_12b', 'qwen3_5_9b', 'gpt_oss_20b']
TAG = {'gemma4_12b': 'gemma4:12b', 'qwen3_5_9b': 'qwen3.5:9b',
       'gpt_oss_20b': 'gpt-oss:20b'}
KATEGORI = ['negatif', 'netral', 'positif']
POLAR = ['negatif', 'positif']
SEED = 42
N_LIPATAN = 5
N_VALIDASI = 150

BERKAS_LABEL = FOLDER / 'label_voting3.csv'
BERKAS_PEMBAGIAN = FOLDER / 'pembagian.csv'
BERKAS_LEMBAR = FOLDER / 'lembar_label_manual.xlsx'
BERKAS_KUNCI = FOLDER / 'kunci_lembar.csv'
BERKAS_RINGKAS = FOLDER / 'ringkasan_label.txt'


def voting(baris):
    hitung = Counter(baris).most_common()
    if hitung[0][1] == 3:
        return hitung[0][0], 'sepakat_3'
    if hitung[0][1] == 2:
        return hitung[0][0], 'mayoritas_2'
    return '', 'seri'


def dua_kelas(baris):
    if not all(x in POLAR for x in baris):
        return 'netral'
    return Counter(baris).most_common(1)[0][0]


def fleiss(label, kategori):
    M = np.column_stack([(label == k).sum(axis=1) for k in kategori]).astype(float)
    n = M.sum(axis=1)[0]
    P_o = (((M ** 2).sum(axis=1) - n) / (n * (n - 1))).mean()
    p_j = M.sum(axis=0) / M.sum()
    P_e = (p_j ** 2).sum()
    return (P_o - P_e) / (1 - P_e)


def cohen(a, b, kategori):
    a, b = np.asarray(a), np.asarray(b)
    P_o = (a == b).mean()
    P_e = sum((a == k).mean() * (b == k).mean() for k in kategori)
    return (P_o - P_e) / (1 - P_e)


def kelompok_teks(data):
    # teks yang sama dengan konteks berbeda harus berada di bagian yang sama
    return data['teks'].str.lower().str.split().str.join(' ').factorize()[0]


def hitung_pembagian(data):
    from sklearn.model_selection import StratifiedGroupKFold
    strata = data['label_voting'].where(data['status_voting'] != 'seri', 'seri')
    pembagi = StratifiedGroupKFold(n_splits=N_LIPATAN, shuffle=True,
                                   random_state=SEED)
    _, uji = next(pembagi.split(data, strata, groups=kelompok_teks(data)))
    split = np.array(['latih'] * len(data), dtype=object)
    split[uji] = 'uji'
    calon = data[(split == 'uji') & (data['status_voting'] != 'seri')]
    pilih = calon.sample(n=N_VALIDASI, random_state=SEED).index
    return pd.DataFrame({'kunci': data['kunci'], 'split': split,
                         'sampel_validasi': data.index.isin(pilih)})


def pembagian(data):
    if BERKAS_PEMBAGIAN.exists():
        tetap = pd.read_csv(BERKAS_PEMBAGIAN, dtype={'kunci': str})
        assert set(tetap['kunci']) == set(data['kunci']), \
            'pembagian.csv tidak cocok dengan teks yang dilabeli'
        return tetap
    baru = hitung_pembagian(data)
    baru.to_csv(BERKAS_PEMBAGIAN, index=False, encoding='utf-8-sig')
    return baru


def lembar_sudah_diisi():
    if not BERKAS_LEMBAR.exists():
        return False
    lama = pd.read_excel(BERKAS_LEMBAR, sheet_name='Label_manual', dtype=str)
    return bool(lama['label_manual'].fillna('').str.strip().ne('').any())


def tulis_lembar(lembar, prompt):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    awal = prompt.find('Definisi label:')
    akhir = prompt.find('Jawab hanya')
    pedoman = prompt[awal if awal >= 0 else 0:akhir if akhir >= 0 else None]

    buku = Workbook()
    petunjuk = buku.active
    petunjuk.title = 'Petunjuk'
    isi = [
        ('LEMBAR LABEL MANUAL', True),
        ('', False),
        ('Cara mengisi', True),
        ('1. Di lembar "Label_manual", baca TEKS (dan KONTEKS bila ada), lalu '
         'pilih negatif / netral / positif di kolom label_manual.', False),
        ('2. Nilai sentimen TEKS, bukan konteksnya.', False),
        ('3. Jangan membuka berkas label model selama mengisi.', False),
        ('4. Jangan menghapus atau menambah baris. Mengurutkan boleh.', False),
        ('5. Kolom catatan boleh diisi bila ragu.', False),
        ('', False),
        ('Progres', True),
        ('=COUNTA(Label_manual!E2:E%d)&" dari %d baris terisi"'
         % (len(lembar) + 1, len(lembar)), False),
        ('', False),
        ('Pedoman label (sama dengan prompt LLM)', True),
    ]
    isi += [(baris, False) for baris in pedoman.strip().splitlines()]
    for nomor, (teks, tebal) in enumerate(isi, start=1):
        sel = petunjuk.cell(row=nomor, column=1, value=teks)
        sel.alignment = Alignment(wrap_text=True, vertical='top')
        if tebal:
            sel.font = Font(bold=True, size=12)
    petunjuk.column_dimensions['A'].width = 120

    kerja = buku.create_sheet('Label_manual')
    kolom = ['no', 'jenis', 'konteks', 'teks', 'label_manual', 'catatan', 'kunci']
    kerja.append(kolom)
    for baris in lembar[kolom].itertuples(index=False):
        kerja.append(list(baris))
    for huruf, lebar in zip('ABCDEFG', [6, 11, 50, 70, 15, 25, 19]):
        kerja.column_dimensions[huruf].width = lebar
    for sel in kerja[1]:
        sel.font = Font(bold=True)
    isian = PatternFill('solid', fgColor='FFF2CC')
    for r in range(2, len(lembar) + 2):
        for h in 'CD':
            kerja['%s%d' % (h, r)].alignment = Alignment(wrap_text=True, vertical='top')
        for h in 'ABEFG':
            kerja['%s%d' % (h, r)].alignment = Alignment(vertical='top')
        kerja['E%d' % r].fill = isian
    pilihan = DataValidation(type='list', formula1='"negatif,netral,positif"',
                             allow_blank=True, showErrorMessage=True,
                             errorTitle='Label tidak dikenal',
                             error='Pilih negatif, netral, atau positif.')
    pilihan.add('E2:E%d' % (len(lembar) + 1))
    kerja.add_data_validation(pilihan)
    kerja.freeze_panes = 'A2'
    kerja.auto_filter.ref = 'A1:G%d' % (len(lembar) + 1)
    buku.active = 1
    buku.save(BERKAS_LEMBAR)


def siapkan_lembar(data, prompt):
    seri = data[data['status_voting'] == 'seri'].assign(tujuan='seri')
    validasi = data[data['sampel_validasi']].assign(tujuan='validasi')
    if lembar_sudah_diisi():
        lama = pd.read_csv(BERKAS_KUNCI, dtype=str)
        assert (set(lama.loc[lama['tujuan'] == 'validasi', 'kunci'])
                == set(validasi['kunci'])), \
            'sampel validasi berubah, padahal lembar manual sudah diisi'
        return seri, validasi, False
    lembar = (pd.concat([seri, validasi])
              .sample(frac=1.0, random_state=SEED).reset_index(drop=True))
    lembar.insert(0, 'no', np.arange(1, len(lembar) + 1))
    lembar['label_manual'] = ''
    lembar['catatan'] = ''
    lembar[['no', 'kunci', 'tujuan']].to_csv(BERKAS_KUNCI, index=False,
                                             encoding='utf-8-sig')
    tulis_lembar(lembar, prompt)
    return seri, validasi, True


def persen(n, total):
    return '%6d  (%.1f%%)' % (n, 100.0 * n / total)


def ringkasan(data, versi, seri, validasi, lembar_baru):
    info = {m['tag']: m for m in versi['model']}
    polar = data['sentimen'] != 'netral'
    lab = data[['label_' + m for m in MODEL]].values
    lab_polar = lab[polar.values]
    kelompok = kelompok_teks(data)
    bocor = len(set(kelompok[data['split'] == 'latih'])
                & set(kelompok[data['split'] == 'uji']))

    baris = []
    tulis = baris.append
    tulis('RINGKASAN LABEL SENTIMEN')
    tulis('=' * 64)
    tulis('Sumber      : %s' % (SUMBER / 'label_voting.csv'))
    tulis('Prompt sha1 : %s' % versi['prompt_sha1'])
    tulis('Pengaturan  : %s' % json.dumps(versi['pengaturan']))
    for m in MODEL:
        i = info[TAG[m]]
        tulis('  %-12s %-8s digest %s  %s %s' % (TAG[m], i['pembuat'], i['digest'][:12],
                                                i['parameter'], i['kuantisasi']))
    tulis('')
    tulis('Teks unik dilabeli : %d' % len(data))
    tulis('Voting tiga kelas:')
    for st in ('sepakat_3', 'mayoritas_2', 'seri'):
        tulis('  %-12s : %s' % (st, persen(int((data['status_voting'] == st).sum()), len(data))))
    tulis('')
    tulis('Sentimen dua kelas (ketiga model berpolaritas):')
    tulis('  berpolaritas : %s' % persen(int(polar.sum()), len(data)))
    for k in POLAR:
        tulis('    %-10s : %s' % (k, persen(int((data['sentimen'] == k).sum()), int(polar.sum()))))
    bulat = int((lab_polar == lab_polar[:, [0]]).all(axis=1).sum())
    tulis('    arah 3-0   : %d, arah 2-1: %d' % (bulat, len(lab_polar) - bulat))
    tulis('  netral       : %s' % persen(int((~polar).sum()), len(data)))
    tulis('')
    tulis("Fleiss' kappa")
    tulis('  dua kelas, teks berpolaritas (N = %d) : %.4f'
          % (len(lab_polar), fleiss(lab_polar, POLAR)))
    tulis('  tiga kelas, semua teks       (N = %d) : %.4f' % (len(lab), fleiss(lab, KATEGORI)))
    tulis("Cohen's kappa per pasangan     dua kelas   tiga kelas")
    for i, j in combinations(range(3), 2):
        tulis('  %-12s vs %-12s %9.4f %12.4f'
              % (TAG[MODEL[i]], TAG[MODEL[j]],
                 cohen(lab_polar[:, i], lab_polar[:, j], POLAR),
                 cohen(lab[:, i], lab[:, j], KATEGORI)))
    tulis('')
    tulis('Pembagian data (StratifiedGroupKFold, %d lipatan, seed %d):' % (N_LIPATAN, SEED))
    for sp in ('latih', 'uji'):
        bagian = data[data['split'] == sp]
        bp = bagian[bagian['sentimen'] != 'netral']
        sebar = ', '.join('%s %.1f%%' % (k, 100.0 * (bp['sentimen'] == k).mean())
                          for k in POLAR)
        tulis('  %-5s : %5d teks, %5d berpolaritas (%s)' % (sp, len(bagian), len(bp), sebar))
    tulis('  teks yang muncul di latih dan uji: %d' % bocor)
    tulis('')
    tulis('Lembar label manual: %d teks seri + %d sampel validasi%s'
          % (len(seri), len(validasi), ' (dibuat baru)' if lembar_baru else ''))
    teks = '\n'.join(baris)
    BERKAS_RINGKAS.write_text(teks + '\n', encoding='utf-8')
    print(teks)
    assert bocor == 0, 'ada teks yang bocor antara latih dan uji'


def main():
    sumber = pd.read_csv(SUMBER / 'label_voting.csv', dtype=str,
                         encoding='utf-8-sig', keep_default_na=False)
    versi = json.loads((SUMBER / 'versi_model.json').read_text(encoding='utf-8'))
    assert sumber['kunci'].is_unique
    for m in MODEL:
        sumber['label_' + m] = sumber['label_' + m].str.strip().str.lower()
        assert (sumber['status_' + m] == 'ok').all(), 'jawaban tidak valid: ' + m
        assert sumber['label_' + m].isin(KATEGORI).all(), 'label asing: ' + m

    kolom_label = ['label_' + m for m in MODEL]
    data = sumber[['kunci', 'jenis', 'konteks', 'teks'] + kolom_label].copy()
    hasil = [voting(b) for b in data[kolom_label].values]
    data['label_voting'] = [h[0] for h in hasil]
    data['status_voting'] = [h[1] for h in hasil]
    data['sentimen'] = [dua_kelas(b) for b in data[kolom_label].values]
    data = data.merge(pembagian(data), on='kunci', validate='one_to_one')
    data['sampel_validasi'] = data['sampel_validasi'].astype(str).str.lower() == 'true'

    seri, validasi, baru = siapkan_lembar(data, versi['prompt_sistem'])
    data.to_csv(BERKAS_LABEL, index=False, encoding='utf-8-sig')
    ringkasan(data, versi, seri, validasi, baru)


if __name__ == '__main__':
    main()
