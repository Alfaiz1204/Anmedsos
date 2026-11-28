"""Klasifikasi tipe aktor untuk 50 akun paling sentral (RQ4).

  python P4_ANALISIS/tipe_aktor/tipe_aktor.py buat
      -> lembar_tipe_aktor.xlsx: 50 akun + tautan profil + data pendukung +
         contoh teks + USULAN tipe (dibantu AI, dari nama akun, pengikut, umur
         akun, dan teks; TANPA bio karena profil tidak bisa diambil otomatis).
         Kolom tipe_aktor sudah diisi usulan; peneliti memeriksa tiap baris,
         mengganti bila perlu, lalu mengisi diperiksa = ya.
  python P4_ANALISIS/tipe_aktor/tipe_aktor.py gabung
      -> salin HANYA baris diperiksa = ya ke hasil/peringkat_top50.csv
         (cadangan dibuat dulu), catat perbandingan usulan vs keputusan
         peneliti, lalu jalankan ulang B_analisis.ipynb.

Bab III wajib menyebut: usulan awal dibantu AI tanpa bio, keputusan akhir oleh
peneliti setelah memeriksa profil (angka persetujuan ada di
catatan_klasifikasi.csv).

Mengedit lembar Excel ini lebih aman daripada mengedit peringkat_top50.csv di
Excel: Excel berbahasa Indonesia menyimpan CSV dengan titik koma.
"""
import shutil
import sys
from pathlib import Path

import pandas as pd

FOLDER = Path(__file__).resolve().parent
HASIL = FOLDER.parent / 'hasil'
BERKAS_TOP = HASIL / 'peringkat_top50.csv'
BERKAS_LEMBAR = FOLDER / 'lembar_tipe_aktor.xlsx'
BERKAS_USULAN = FOLDER / 'usulan_tipe.csv'
BERKAS_CATATAN = FOLDER / 'catatan_klasifikasi.csv'

TIPE = [
    ('Institusi/Regulator',
     'Akun RESMI lembaga: OJK, BEI/IDX, KSEI, BI, kementerian, perusahaan '
     'sekuritas, manajer investasi, atau emiten.'),
    ('Media/Berita',
     'ORGANISASI media atau portal berita yang identitasnya jelas dan punya '
     'redaksi (mis. Tempo, CNBC Indonesia, Kontan, IDX Channel). Akun tanpa '
     'identitas yang sekadar merangkum berita BUKAN media -> Akun Anonim.'),
    ('Komunitas/Grup',
     'Akun yang mewakili KELOMPOK, bukan satu orang: komunitas investor, grup '
     'Telegram/Discord, galeri investasi.'),
    ('Analis/Praktisi',
     'Perorangan yang kredensial pasar modalnya BISA DICEK: analis/karyawan '
     'sekuritas yang menyebut kantornya, pemegang CFA/WPPE/WMI, manajer '
     'investasi, ekonom lembaga. Klaim tanpa bukti tidak cukup.'),
    ('Influencer Ritel',
     'Perorangan yang identitasnya jelas (nama asli/wajah/identitas publik), '
     'tanpa kredensial pasar modal, yang terutama membahas saham kepada '
     'pengikutnya.'),
    ('Akun Anonim',
     'Akun yang terutama membahas pasar modal tetapi tidak ada orang atau '
     'lembaga nyata yang bisa dikenali: nama samaran/persona, tanpa foto asli, '
     'bio kosong atau umum. Termasuk perangkum berita anonim dan akun yang '
     'mengaku analis tanpa bukti.'),
    ('Lainnya',
     'Akun yang fokusnya BUKAN pasar modal (politik, umum, hiburan, gaya hidup, '
     'bot AI) dan masuk 50 besar karena satu-dua komentar yang ramai dibalas; '
     'atau akun yang sudah ditangguhkan/dihapus/dikunci.'),
]
NAMA_TIPE = [t for t, _ in TIPE]
LANGKAH = [
    '1. Akun resmi lembaga pasar modal/pemerintah?          -> Institusi/Regulator',
    '2. Organisasi media dengan redaksi yang jelas?         -> Media/Berita',
    '3. Mewakili kelompok/komunitas, bukan satu orang?      -> Komunitas/Grup',
    '4. Fokus akunnya BUKAN pasar modal, atau tidak bisa dibuka? -> Lainnya',
    '5. Perorangan dengan kredensial pasar modal terbukti?  -> Analis/Praktisi',
    '6. Perorangan dengan identitas asli yang jelas?         -> Influencer Ritel',
    '7. Selain itu (persona/nama samaran)                    -> Akun Anonim',
]


def contoh_teks(akun_daftar, n=2, panjang=280):
    """Ambil beberapa teks milik tiap akun dari data penelitian."""
    posts = pd.read_csv(HASIL / 'posts_sentimen.csv', dtype=str, keep_default_na=False)
    reps = pd.read_csv(HASIL / 'replies_sentimen.csv', dtype=str, keep_default_na=False)
    penulis = reps['akun_reply'].where(reps['reply_level'] == '1',
                                       reps['nama_akun_komentar'])
    sumber = pd.concat([
        pd.DataFrame({'akun': posts['nama_akun'], 'teks': posts['teks_dinilai'], 'urut': 0}),
        pd.DataFrame({'akun': penulis, 'teks': reps['teks_dinilai'], 'urut': 1}),
    ])
    sumber['teks'] = sumber['teks'].str.split().str.join(' ')
    sumber = sumber[(sumber['teks'] != '') & sumber['akun'].isin(akun_daftar)]
    sumber = sumber.drop_duplicates(['akun', 'teks'])
    sumber['panjang'] = sumber['teks'].str.len()
    sumber = sumber.sort_values(['akun', 'urut', 'panjang'], ascending=[True, True, False])
    hasil = {}
    for akun, g in sumber.groupby('akun'):
        hasil[akun] = [t[:panjang] + ('...' if len(t) > panjang else '')
                       for t in g['teks'].head(n)]
    return hasil, posts


def lembar_sudah_diperiksa():
    if not BERKAS_LEMBAR.exists():
        return False
    lama = pd.read_excel(BERKAS_LEMBAR, sheet_name='Tipe_aktor', dtype=str).fillna('')
    if 'diperiksa' in lama.columns:
        return bool(lama['diperiksa'].str.strip().ne('').any())
    return bool(lama['tipe_aktor'].str.strip().ne('').any())


def buat():
    if lembar_sudah_diperiksa() and '--timpa' not in sys.argv:
        sys.exit('BERHENTI: %s sudah mulai diperiksa/diisi.' % BERKAS_LEMBAR)

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    top = pd.read_csv(BERKAS_TOP, dtype=str, keep_default_na=False)
    usulan = pd.read_csv(BERKAS_USULAN, dtype=str, keep_default_na=False).set_index('akun')
    kurang = set(top['akun']) - set(usulan.index)
    assert not kurang, 'akun tanpa usulan: %s' % sorted(kurang)
    assert usulan['usulan_tipe'].isin(NAMA_TIPE).all(), 'ada usulan dengan tipe tak dikenal'
    teks, posts = contoh_teks(set(top['akun']))
    profil = (posts.drop_duplicates('nama_akun').set_index('nama_akun')
              [['follower_count', 'akun_verified', 'akun_dibuat']].copy())
    tanggal = pd.to_datetime(profil['akun_dibuat'], format='%a %b %d %H:%M:%S %z %Y',
                             errors='coerce')
    profil['akun_dibuat'] = tanggal.dt.strftime('%Y-%m-%d').fillna(profil['akun_dibuat'])

    buku = Workbook()
    pt = buku.active
    pt.title = 'Petunjuk'
    baris = [
        ('KLASIFIKASI TIPE AKTOR - 50 AKUN PALING SENTRAL (RQ4)', True),
        ('', False),
        ('Kolom tipe_aktor SUDAH DIISI USULAN dari AI. Usulan itu dibuat dari nama '
         'akun, jumlah pengikut, umur akun, dan teks di data penelitian, TANPA melihat '
         'bio (profil tidak bisa diambil otomatis). Jadi usulan bisa salah, terutama '
         'yang berkeyakinan "rendah".', False),
        ('', False),
        ('Cara memeriksa', True),
        ('1. Klik tautan profil. Lihat nama tampilan, bio, foto, tautan situs, dan '
         'beberapa unggahan terbaru.', False),
        ('2. Tentukan tipe dengan urutan keputusan di bawah. Kalau tidak setuju dengan '
         'usulan, ganti di kolom tipe_aktor (pakai daftar pilihan).', False),
        ('3. Tulis bukti dari profil di dasar_penilaian, mis. "bio: Analis PT X '
         'Sekuritas" atau "nama samaran, bio kosong". Kalau dikosongkan, alasan usulan '
         'yang dipakai sebagai bukti.', False),
        ('4. Isi diperiksa = ya. HANYA baris diperiksa = ya yang ikut ke analisis.', False),
        ('5. Centang biru di X hanya berarti berlangganan, BUKAN bukti identitas.', False),
        ('6. Catat tanggal pemeriksaan untuk Bab III; profil bisa berubah.', False),
        ('', False),
        ('Progres', True),
        ('=COUNTIF(Tipe_aktor!P2:P%d,"ya")&" dari %d akun sudah diperiksa"'
         % (len(top) + 1, len(top)), False),
        ('', False),
        ('Urutan keputusan (berhenti di langkah pertama yang cocok)', True),
    ]
    baris += [(l, False) for l in LANGKAH]
    baris += [('', False), ('Definisi tipe', True)]
    baris += [('- %s: %s' % (t, d), False) for t, d in TIPE]
    for r, (isi, tebal) in enumerate(baris, start=1):
        sel = pt.cell(row=r, column=1, value=isi)
        sel.alignment = Alignment(wrap_text=True, vertical='top')
        if tebal:
            sel.font = Font(bold=True, size=12)
    pt.column_dimensions['A'].width = 120

    ws = buku.create_sheet('Tipe_aktor')
    kolom = ['no', 'akun', 'profil', 'pengikut', 'akun_dibuat', 'derajat_masuk',
             'n_teks', 'contoh_teks_1', 'contoh_teks_2', 'usulan_tipe', 'keyakinan',
             'alasan_usulan', 'tipe_aktor', 'dasar_penilaian', 'catatan', 'diperiksa']
    lebar = [5, 19, 28, 10, 12, 12, 7, 45, 45, 18, 10, 50, 20, 40, 20, 10]
    ws.append(kolom)
    for i, r in enumerate(top.itertuples(index=False), start=1):
        info = profil.loc[r.akun] if r.akun in profil.index else None
        contoh = teks.get(r.akun, []) + ['', '']
        u = usulan.loc[r.akun]
        url = 'https://x.com/' + r.akun.lstrip('@')
        ws.append([i, r.akun, url,
                   info['follower_count'] if info is not None else '',
                   info['akun_dibuat'] if info is not None else '',
                   int(r.derajat_masuk), int(r.n_teks), contoh[0], contoh[1],
                   u['usulan_tipe'], u['keyakinan'], u['alasan_usulan'],
                   u['usulan_tipe'], '', '', ''])
        ws.cell(row=i + 1, column=3).hyperlink = url
        ws.cell(row=i + 1, column=3).style = 'Hyperlink'
    huruf = 'ABCDEFGHIJKLMNOP'
    for h, w in zip(huruf, lebar):
        ws.column_dimensions[h].width = w
    isian = PatternFill('solid', fgColor='FFF2CC')
    rendah = PatternFill('solid', fgColor='F4CCCC')
    for sel in ws[1]:
        sel.font = Font(bold=True)
    for r in range(2, len(top) + 2):
        for h in huruf:
            ws['%s%d' % (h, r)].alignment = Alignment(
                wrap_text=h in 'HILN', vertical='top')
        for h in 'MNOP':
            ws['%s%d' % (h, r)].fill = isian
        if ws['K%d' % r].value == 'rendah':
            ws['K%d' % r].fill = rendah
    pilih_tipe = DataValidation(type='list', formula1='"%s"' % ','.join(NAMA_TIPE),
                                allow_blank=True, showErrorMessage=True,
                                errorTitle='Tipe tidak dikenal',
                                error='Pilih salah satu dari daftar.')
    pilih_tipe.add('M2:M%d' % (len(top) + 1))
    pilih_cek = DataValidation(type='list', formula1='"ya"', allow_blank=True)
    pilih_cek.add('P2:P%d' % (len(top) + 1))
    ws.add_data_validation(pilih_tipe)
    ws.add_data_validation(pilih_cek)
    ws.freeze_panes = 'C2'
    ws.auto_filter.ref = 'A1:P%d' % (len(top) + 1)
    buku.active = 1
    buku.save(BERKAS_LEMBAR)
    print('Tersimpan: %s (%d akun)' % (BERKAS_LEMBAR, len(top)))
    print('Usulan per tipe :', usulan['usulan_tipe'].value_counts().to_dict())
    print('Keyakinan       :', usulan['keyakinan'].value_counts().to_dict())


def gabung():
    isi = pd.read_excel(BERKAS_LEMBAR, sheet_name='Tipe_aktor', dtype=str).fillna('')
    for k in ('tipe_aktor', 'dasar_penilaian', 'diperiksa', 'usulan_tipe'):
        isi[k] = isi[k].str.strip()
    cek = isi[isi['diperiksa'].str.lower() == 'ya']
    salah = cek[~cek['tipe_aktor'].isin(NAMA_TIPE)]
    if len(salah):
        sys.exit('Tipe kosong/tidak dikenal pada akun yang sudah diperiksa: %s'
                 % salah['akun'].tolist())
    top = pd.read_csv(BERKAS_TOP, dtype=str, keep_default_na=False)
    if set(isi['akun']) != set(top['akun']):
        sys.exit('Daftar akun di lembar tidak sama dengan peringkat_top50.csv.')
    cadangan = HASIL / 'peringkat_top50.sebelum_tipe_aktor.csv'
    if not cadangan.exists():
        shutil.copy2(BERKAS_TOP, cadangan)
    bukti = cek['dasar_penilaian'].where(
        cek['dasar_penilaian'] != '', 'usulan AI disetujui: ' + cek['alasan_usulan'])
    peta_tipe = dict(zip(cek['akun'], cek['tipe_aktor']))
    peta_bukti = dict(zip(cek['akun'], bukti))
    top['tipe_aktor'] = top['akun'].map(peta_tipe).fillna('')
    top['dasar_penilaian'] = top['akun'].map(peta_bukti).fillna('')
    top.to_csv(BERKAS_TOP, index=False, encoding='utf-8-sig')

    catatan = cek[['akun', 'usulan_tipe', 'keyakinan', 'tipe_aktor']].copy()
    catatan['diubah_peneliti'] = catatan['usulan_tipe'] != catatan['tipe_aktor']
    catatan.to_csv(BERKAS_CATATAN, index=False, encoding='utf-8-sig')

    print('Tersalin: %d dari %d akun sudah diperiksa.' % (len(cek), len(top)))
    if len(cek):
        print(cek['tipe_aktor'].value_counts().to_string())
        print('Usulan diubah peneliti: %d dari %d (%.0f%%)'
              % (int(catatan['diubah_peneliti'].sum()), len(catatan),
                 100.0 * catatan['diubah_peneliti'].mean()))
    print('Langkah berikutnya: jalankan ulang B_analisis.ipynb.')


if __name__ == '__main__':
    perintah = sys.argv[1] if len(sys.argv) > 1 else ''
    if perintah == 'buat':
        buat()
    elif perintah == 'gabung':
        gabung()
    else:
        sys.exit('Pakai: tipe_aktor.py buat | gabung')
