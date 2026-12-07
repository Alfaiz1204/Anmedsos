"""Angka tipe aktor (RQ4) untuk Bab III, IV, dan V.

Dibaca dari hasil/peringkat_top50.csv (kolom tipe_aktor, diisi oleh
tipe_aktor.py gabung) dan tipe_aktor/catatan_klasifikasi.csv. Selama belum
semua 50 akun diperiksa peneliti, TIPE_AKTOR bernilai None dan susun.py
mempertahankan penanda [[...]] pada laporan.
"""
from pathlib import Path

import pandas as pd
from scipy import stats

P4 = Path(__file__).resolve().parent.parent
BERKAS_TOP = P4 / 'hasil' / 'peringkat_top50.csv'
BERKAS_CATATAN = P4 / 'tipe_aktor' / 'catatan_klasifikasi.csv'
TANGGAL_CEK = '6 Desember 2026'   # tanggal pengumpulan bio profil publik
SEMUA_TIPE = ['Institusi/Regulator', 'Media/Berita', 'Komunitas/Grup',
              'Analis/Praktisi', 'Influencer Ritel', 'Akun Anonim', 'Lainnya']
ALFA = 0.05


def angka(x, d=1):
    """Format Indonesia: koma desimal, titik ribuan."""
    s = '{:,.{d}f}'.format(x, d=d)
    return s.replace(',', '#').replace('.', ',').replace('#', '.')


def nilai_p(p):
    return '< 0,001' if p < 0.001 else '= ' + angka(p, 3)


def hitung():
    if not BERKAS_TOP.exists():
        return None
    tp = pd.read_csv(BERKAS_TOP, encoding='utf-8-sig').fillna('')
    tp['tipe_aktor'] = tp['tipe_aktor'].astype(str).str.strip()
    if 'tipe_aktor' not in tp or (tp['tipe_aktor'] == '').any():
        return None
    if not BERKAS_CATATAN.exists():
        return None
    catatan = pd.read_csv(BERKAS_CATATAN, encoding='utf-8-sig')
    n_ubah = int(catatan['diubah_peneliti'].astype(str).str.lower().eq('true').sum())

    total_masuk = tp['derajat_masuk'].sum()
    g = tp.groupby('tipe_aktor')
    rek = pd.DataFrame({
        'jumlah': g.size(),
        'masuk': g['derajat_masuk'].sum(),
        'med_derajat': g['derajat_total'].median(),
        'med_betweenness': g['betweenness'].median(),
        'med_teks': g['n_teks'].median(),
        'positif': g['prop_positif'].mean() * 100,
        'netral': g['prop_netral'].mean() * 100,
        'negatif': g['prop_negatif'].mean() * 100,
    })
    rek['pangsa_masuk'] = rek['masuk'] / total_masuk * 100
    rek = rek.sort_values(['jumlah', 'masuk'], ascending=False)

    baris = []
    for t, r in rek.iterrows():
        baris.append([t, str(int(r['jumlah'])), angka(r['pangsa_masuk']),
                      angka(r['med_derajat'], 1), angka(r['med_betweenness'], 3),
                      angka(r['positif']), angka(r['netral']), angka(r['negatif'])])

    kel = {t: d['derajat_total'].values for t, d in g if len(d) >= 3}
    if len(kel) >= 2:
        H, p = stats.kruskal(*kel.values())
        uji = {'H': angka(H, 3), 'df': len(kel) - 1, 'p': nilai_p(p),
               'beda': p < ALFA, 'tipe': list(kel)}
    else:
        uji = None

    t_n = rek['jumlah'].idxmax()
    t_d = rek['masuk'].idxmax()
    top10 = tp.head(10)['tipe_aktor'].value_counts()
    besar = rek[rek['jumlah'] >= 3]
    return {
        'tanggal': TANGGAL_CEK,
        'n_ubah': n_ubah,
        'baris_tabel': baris,
        't_n': t_n, 'n_n': int(rek.loc[t_n, 'jumlah']),
        't_d': t_d, 'pangsa_d': angka(rek.loc[t_d, 'pangsa_masuk']),
        't_top10': top10.index[0], 'n_top10': int(top10.iloc[0]),
        'absen': [t for t in SEMUA_TIPE if t not in rek.index],
        'n_inst': int(rek['jumlah'].get('Institusi/Regulator', 0)),
        'n_analis': int(rek['jumlah'].get('Analis/Praktisi', 0)),
        'uji': uji,
        't_neg': besar['negatif'].idxmax(), 'neg': angka(besar['negatif'].max()),
        't_net': besar['netral'].idxmax(), 'net': angka(besar['netral'].max()),
        'med_teks': {t: angka(v, 1) for t, v in rek['med_teks'].items()},
        'kecil': [t for t in rek.index if rek.loc[t, 'jumlah'] < 3],
    }


TIPE_AKTOR = hitung()
