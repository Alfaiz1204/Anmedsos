"""Langkah 3: label final voting 3 LLM, pembagian data, dan lembar label manual.

Sumber: hasil run pelabelan v3 di `Proyek/label_llm_v3/` (label_voting.csv +
versi_model.json). Hanya tiga model yang dipakai, sesuai Bab III:
gemma4:12b, qwen3.5:9b, gpt-oss:20b. Dua tag qwen2.5 TIDAK ikut voting
karena hampir kembar (Cohen 0,79) dan akan memberi Qwen dua suara.

Keluaran (folder ini):
  label_voting3.csv         satu baris per teks unik: label 3 model, label
                            voting, status voting, split latih/uji, penanda
                            sampel validasi
  lembar_label_manual.xlsx  lembar kerja BUTA (tanpa label model) berisi
                            teks seri + sampel validasi, diacak jadi satu
  kunci_lembar.csv          pemetaan nomor lembar -> kunci teks -> tujuan
  ringkasan_label.txt       angka untuk Bab III / Bab IV

Jalankan dari folder mana saja:
  python P4_ANALISIS/label_final/siapkan_label.py
Skrip menolak menimpa lembar kerja yang sudah mulai diisi, kecuali diberi
argumen --timpa.
"""
import json
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parent
PROYEK = FOLDER.parent.parent
SUMBER = PROYEK / 'label_llm_v3'

MODEL = ['gemma4_12b', 'qwen3_5_9b', 'gpt_oss_20b']      # sesuai Bab III
KATEGORI = ['negatif', 'netral', 'positif']
SEED = 42                                                 # Bab III 3.2.5
N_LIPATAN = 5                                             # 1 dari 5 = 20% uji
N_VALIDASI = 150                                          # Bab III 3.2.6

BERKAS_LABEL = FOLDER / 'label_voting3.csv'
BERKAS_LEMBAR = FOLDER / 'lembar_label_manual.xlsx'
BERKAS_KUNCI = FOLDER / 'kunci_lembar.csv'
BERKAS_RINGKAS = FOLDER / 'ringkasan_label.txt'


def lembar_sudah_diisi():
    """True bila lembar kerja sudah ada dan kolom label_manual-nya mulai terisi."""
    if not BERKAS_LEMBAR.exists():
        return False
    lama = pd.read_excel(BERKAS_LEMBAR, sheet_name='Label_manual', dtype=str)
    return bool(lama['label_manual'].fillna('').str.strip().ne('').any())


def voting(baris):
    """Mayoritas dari tiga label. Seri 1-1-1 dikosongkan untuk label manual."""
    hitung = Counter(baris).most_common()
    if hitung[0][1] == 3:
        return hitung[0][0], 'sepakat_3'
    if hitung[0][1] == 2:
        return hitung[0][0], 'mayoritas_2'
    return '', 'seri'


def fleiss(label):
    """Fleiss' Kappa sederhana (sudah diverifikasi di notebook uji fleiss)."""
    M = np.column_stack([(label == k).sum(axis=1) for k in KATEGORI]).astype(float)
    n = M.sum(axis=1)[0]
    P_o = (((M ** 2).sum(axis=1) - n) / (n * (n - 1))).mean()
    p_j = M.sum(axis=0) / M.sum()
    P_e = (p_j ** 2).sum()
    return (P_o - P_e) / (1 - P_e)


def cohen(a, b):
    a, b = np.asarray(a), np.asarray(b)
    P_o = (a == b).mean()
    P_e = sum((a == k).mean() * (b == k).mean() for k in KATEGORI)
    return (P_o - P_e) / (1 - P_e)


def bagi_data(data):
    """80:20 berstrata label, dikelompokkan per teks agar teks yang sama
    (beda konteks) tidak muncul di latih dan uji sekaligus.

    Teks seri belum punya label, jadi diperlakukan sebagai strata sendiri.
    Setelah dilabel manual, teks itu tetap di bagian yang sudah ditetapkan.
    """
    from sklearn.model_selection import StratifiedGroupKFold
    strata = data['label_voting'].where(data['status_voting'] != 'seri', 'seri')
    kelompok = (data['teks'].str.lower().str.split().str.join(' ')
                .factorize()[0])
    pembagi = StratifiedGroupKFold(n_splits=N_LIPATAN, shuffle=True,
                                   random_state=SEED)
    _, uji = next(pembagi.split(data, strata, groups=kelompok))
    split = np.array(['latih'] * len(data), dtype=object)
    split[uji] = 'uji'
    return split, kelompok


def tulis_lembar(lembar, jalur=None):
    """Lembar kerja buta: tidak ada satu pun label model di dalamnya."""
    jalur = BERKAS_LEMBAR if jalur is None else jalur
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    versi = json.loads((SUMBER / 'versi_model.json').read_text(encoding='utf-8'))
    prompt = versi['prompt_sistem']
    definisi = prompt[prompt.index('Definisi label:'):prompt.index('Jawab hanya')]

    buku = Workbook()
    petunjuk = buku.active
    petunjuk.title = 'Petunjuk'
    isi = [
        ('LEMBAR LABEL MANUAL', True),
        ('', False),
        ('Cara mengisi', True),
        ('1. Buka lembar "Label_manual". Untuk setiap baris, baca TEKS (dan '
         'KONTEKS bila ada), lalu pilih label di kolom label_manual: '
         'negatif / netral / positif (pakai daftar pilihan).', False),
        ('2. Nilai sentimen TEKS, bukan konteksnya. Konteks hanya membantu '
         'memahami maksud teks.', False),
        ('3. Jangan membuka berkas label model (label_voting3.csv, '
         'posts/replies_sentimen.csv, label_voting.csv) selama mengisi, '
         'agar penilaian tetap buta.', False),
        ('4. Jangan menghapus atau menambah baris. Mengurutkan boleh, karena '
         'kolom "no" dan "kunci" dipakai untuk menggabungkan hasil.', False),
        ('5. Kolom catatan boleh diisi bila ragu (opsional).', False),
        ('', False),
        ('Progres', True),
        ('=COUNTA(Label_manual!E2:E%d)&" dari %d baris terisi"'
         % (len(lembar) + 1, len(lembar)), False),
        ('', False),
        ('Pedoman label (sama dengan definisi pada prompt LLM, Bab III 3.2.6)', True),
    ]
    isi += [(baris, False) for baris in definisi.strip().splitlines()]
    for nomor, (teks, tebal) in enumerate(isi, start=1):
        sel = petunjuk.cell(row=nomor, column=1, value=teks)
        sel.alignment = Alignment(wrap_text=True, vertical='top')
        if tebal:
            sel.font = Font(bold=True, size=12)
    petunjuk.column_dimensions['A'].width = 120

    kerja = buku.create_sheet('Label_manual')
    kolom = ['no', 'jenis', 'konteks', 'teks', 'label_manual', 'catatan', 'kunci']
    lebar = [6, 11, 50, 70, 15, 25, 19]
    kerja.append(kolom)
    for baris in lembar[kolom].itertuples(index=False):
        kerja.append(list(baris))
    huruf = 'ABCDEFG'
    for h, w in zip(huruf, lebar):
        kerja.column_dimensions[h].width = w
    isian = PatternFill('solid', fgColor='FFF2CC')
    for sel in kerja[1]:
        sel.font = Font(bold=True)
    for r in range(2, len(lembar) + 2):
        for h in 'CD':
            kerja['%s%d' % (h, r)].alignment = Alignment(wrap_text=True,
                                                         vertical='top')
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
    buku.save(jalur)


def main():
    if lembar_sudah_diisi() and '--timpa' not in sys.argv:
        sys.exit('BERHENTI: %s sudah mulai diisi. Jalankan dengan --timpa '
                 'hanya kalau memang ingin membuang isian itu.' % BERKAS_LEMBAR)

    sumber = pd.read_csv(SUMBER / 'label_voting.csv', dtype=str,
                         encoding='utf-8-sig', keep_default_na=False)
    versi = json.loads((SUMBER / 'versi_model.json').read_text(encoding='utf-8'))

    assert sumber['kunci'].is_unique, 'kunci ganda di label_voting.csv'
    for m in MODEL:
        sumber['label_' + m] = sumber['label_' + m].str.strip().str.lower()
        assert (sumber['status_' + m] == 'ok').all(), 'ada jawaban tidak valid: ' + m
        assert sumber['label_' + m].isin(KATEGORI).all(), 'label asing: ' + m

    data = sumber[['kunci', 'jenis', 'konteks', 'teks']
                  + ['label_' + m for m in MODEL]].copy()
    hasil = [voting(b) for b in data[['label_' + m for m in MODEL]].values]
    data['label_voting'] = [h[0] for h in hasil]
    data['status_voting'] = [h[1] for h in hasil]

    data['split'], kelompok = bagi_data(data)
    calon = data[(data['split'] == 'uji') & (data['status_voting'] != 'seri')]
    pilih = calon.sample(n=N_VALIDASI, random_state=SEED).index
    data['sampel_validasi'] = data.index.isin(pilih)

    seri = data[data['status_voting'] == 'seri'].assign(tujuan='seri')
    validasi = data.loc[pilih].assign(tujuan='validasi')
    lembar = (pd.concat([seri, validasi])
              .sample(frac=1.0, random_state=SEED).reset_index(drop=True))
    lembar.insert(0, 'no', np.arange(1, len(lembar) + 1))
    lembar['label_manual'] = ''
    lembar['catatan'] = ''

    data.to_csv(BERKAS_LABEL, index=False, encoding='utf-8-sig')
    lembar[['no', 'kunci', 'tujuan']].to_csv(BERKAS_KUNCI, index=False,
                                             encoding='utf-8-sig')
    tulis_lembar(lembar)

    lab = data[['label_' + m for m in MODEL]].values
    dipakai = {m['tag']: m for m in versi['model']}
    tag = {'gemma4_12b': 'gemma4:12b', 'qwen3_5_9b': 'qwen3.5:9b',
           'gpt_oss_20b': 'gpt-oss:20b'}
    lama = sumber['sentimen'].str.strip().str.lower()
    berlabel = data['status_voting'] != 'seri'
    berubah = int((berlabel & (data['label_voting'] != lama)).sum())
    bocor = len(set(kelompok[data['split'] == 'latih'])
                & set(kelompok[data['split'] == 'uji']))

    baris = []
    tulis = baris.append
    tulis('RINGKASAN LABEL FINAL - voting 3 LLM (run v3)')
    tulis('=' * 64)
    tulis('Sumber      : %s' % (SUMBER / 'label_voting.csv'))
    tulis('Prompt sha1 : %s' % versi['prompt_sha1'])
    tulis('Pengaturan  : %s' % json.dumps(versi['pengaturan']))
    for m in MODEL:
        info = dipakai[tag[m]]
        tulis('  %-12s %-8s digest %s  %s %s'
              % (tag[m], info['pembuat'], info['digest'][:12],
                 info['parameter'], info['kuantisasi']))
    tulis('Tidak dipakai dalam voting: qwen2.5:7b-instruct-q3_K_M, '
          'qwen2.5:latest')
    tulis('')
    tulis('Teks unik dilabeli : %d' % len(data))
    for st in ('sepakat_3', 'mayoritas_2', 'seri'):
        n = int((data['status_voting'] == st).sum())
        tulis('  %-12s : %6d  (%.1f%%)' % (st, n, 100.0 * n / len(data)))
    tulis('Sebaran label voting (tanpa seri):')
    for k in KATEGORI:
        n = int((data['label_voting'] == k).sum())
        tulis('  %-8s : %6d  (%.1f%%)' % (k, n, 100.0 * n / berlabel.sum()))
    tulis('')
    tulis("Fleiss' kappa 3 model (teks unik) = %.4f" % fleiss(lab))
    for i, j in combinations(range(3), 2):
        tulis("  Cohen %s vs %s = %.4f"
              % (tag[MODEL[i]], tag[MODEL[j]], cohen(lab[:, i], lab[:, j])))
    tulis('')
    tulis('Dibanding kolom `sentimen` lama (voting 5 model):')
    tulis('  label berubah     : %d teks' % berubah)
    tulis('  kini seri (manual): %d teks' % int((~berlabel).sum()))
    tulis('')
    tulis('Pembagian data (StratifiedGroupKFold, %d lipatan, seed %d):'
          % (N_LIPATAN, SEED))
    tulis('  strata = label voting (teks seri = strata sendiri)')
    tulis('  kelompok = teks yang sama (huruf kecil, spasi dirapikan)')
    for sp in ('latih', 'uji'):
        bagian = data[data['split'] == sp]
        punya = bagian[bagian['status_voting'] != 'seri']
        sebar = ', '.join('%s %.1f%%' % (k, 100.0 * (punya['label_voting'] == k).mean())
                          for k in KATEGORI)
        tulis('  %-5s : %5d teks (%.1f%%) | %s | seri %d'
              % (sp, len(bagian), 100.0 * len(bagian) / len(data), sebar,
                 int((bagian['status_voting'] == 'seri').sum())))
    tulis('  teks yang muncul di latih DAN uji: %d (harus 0)' % bocor)
    tulis('')
    tulis('Lembar label manual (%s):' % BERKAS_LEMBAR.name)
    tulis('  %d teks seri + %d sampel validasi (acak dari data uji, tanpa '
          'teks seri) = %d baris, diacak jadi satu, tanpa label model.'
          % (len(seri), len(validasi), len(lembar)))
    teks_ringkas = '\n'.join(baris)
    BERKAS_RINGKAS.write_text(teks_ringkas + '\n', encoding='utf-8')
    print(teks_ringkas)
    assert bocor == 0, 'ada teks yang bocor antara latih dan uji'


if __name__ == '__main__':
    main()
