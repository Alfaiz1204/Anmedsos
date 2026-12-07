"""Susun laporan Bab I-V dari template 'Proyek Anmedsos.docx'.

Bab I-III diambil dari template (format utuh), dengan koreksi faktual seperlunya.
Bab IV, Bab V, dan Daftar Pustaka ditambahkan dengan format yang disalin dari
paragraf, judul, keterangan, dan tabel template.
"""
import sys
from pathlib import Path

import docx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from alat import Penyusun  # noqa: E402
from isi_indobert import INDOBERT  # noqa: E402
from isi_tipe_aktor import TIPE_AKTOR  # noqa: E402

# folder akar proyek (berisi README.md, P3_X/, P4_ANALISIS/), tidak bergantung
# pada letak folder di komputer
PROYEK = Path(__file__).resolve().parents[2]
TEMPLATE = PROYEK / 'Proyek Anmedsos.docx'
KELUAR = PROYEK / 'FinalProject_Anmedsos_kelompok 8_2026Ganjil_Bab I-V.docx'
GAMBAR = Path(__file__).resolve().parent / 'gambar'
# Gambar 4.1 hasil ekspor Gephi (lihat P4_ANALISIS/README.md bagian Gephi);
# selama belum ada, versi matplotlib dipakai dan penanda [[...]] dipertahankan
GAMBAR_GEPHI = GAMBAR / 'gambar2_jaringan_balasan_gephi.png'
TA = TIPE_AKTOR
if TA is None:
    print('Catatan: tipe aktor belum lengkap (isi lembar, lalu tipe_aktor.py gabung); '
          'penanda [[...]] RQ4 dipertahankan.')

dok = docx.Document(str(TEMPLATE))
# margin template berupa pecahan twip; dibulatkan agar terbaca python-docx
from docx.oxml.ns import qn  # noqa: E402
for sect in dok.element.body.iter(qn('w:pgMar')):
    for k, v in list(sect.attrib.items()):
        if '.' in v:
            sect.set(k, str(int(round(float(v)))))
S = Penyusun(dok)
P = dok.paragraphs
IB = INDOBERT


def cek(i, awalan):
    assert P[i].text.strip().startswith(awalan), (i, P[i].text[:60])


# ===== KOREKSI BAB I DAN BAB III =====
cek(7, 'Pengamatan awal')
S.ganti(P[7], 'Pengamatan awal dalam penelitian ini menunjukkan bahwa percakapan '
        'saham di X cenderung terpusat pada sedikit akun. Selama periode 5 Agustus '
        'hingga 3 November 2026, sebanyak 1.440 unggahan bertema saham yang dihimpun '
        'melalui 60 kata kunci berasal dari 491 akun, dan menerima 11.421 balasan dari '
        '6.687 akun yang berbeda, atau hampir 14 kali jumlah akun pengunggah. Isi '
        'percakapannya pun tidak selalu bersifat edukatif. Sebanyak 146 unggahan memuat '
        'istilah yang berkaitan dengan kerugian dan dugaan manipulasi, seperti '
        '*nyangkut, cut loss, pom-pom, bandar,* dan saham gorengan.')

cek(122, 'Modul ini dijalankan')
S.ganti(P[122], 'Modul ini memberi label sentimen pada seluruh teks menggunakan tiga '
        'model bahasa besar (LLM), lalu memakai label tersebut untuk melatih dan '
        'mengevaluasi model klasifikasi IndoBERT. Penggabungan label, penanganan kasus '
        'seri, pembagian data, validasi, dan pelatihan IndoBERT dijalankan oleh skrip '
        'pada folder label_final, sehingga setiap langkah dapat diulang.')

cek(126, 'Sebanyak 12.861')
S.ganti(P[126], 'Sebanyak 12.861 baris unggahan dan balasan menghasilkan 12.081 teks '
        'unik setelah dibersihkan; 198 baris yang kosong setelah pembersihan tidak '
        'dilabeli. Setiap teks unik dilabeli positif, netral, atau negatif oleh tiga '
        'LLM yang dijalankan secara lokal melalui Ollama, yaitu gemma4:12b (Google), '
        'qwen3.5:9b (Alibaba), dan gpt-oss:20b (OpenAI). Ketiga model dipilih dari '
        'pembuat yang berbeda agar pola kesalahannya tidak seragam. Setiap model '
        'dijalankan dengan suhu 0, seed tetap, dan prompt yang sama. Jawaban mentah '
        'setiap model disimpan ke berkas .jsonl beserta digest modelnya, sehingga '
        'pelabelan dapat ditelusuri dan diulang.')

cek(130, 'Teks berlabel dibagi')
S.ganti(P[130], 'Teks berlabel dibagi menjadi data latih (80 persen) dan data uji '
        '(20 persen) secara *stratified* menurut label, dengan teks yang sama '
        'dikelompokkan agar tidak muncul di kedua bagian sekaligus. Teks seri '
        'diperlakukan sebagai strata tersendiri, sehingga setelah dilabeli manual '
        'teks tersebut tetap berada pada bagian yang sudah ditetapkan. Pembagian '
        'menggunakan seed 42 agar dapat direproduksi.')

cek(132, 'Model indobert-base-p1')
S.ganti(P[132], 'Model indobert-base-p1 dilatih ulang (*fine-tune*) menggunakan data '
        'latih dengan label final sebagai target. Masukan model berupa pasangan teks '
        'dan konteksnya, sama dengan yang dibaca LLM saat pelabelan. Pelatihan '
        'berlangsung %d *epoch* dengan laju belajar %s, ukuran *batch* %d, panjang '
        'maksimum %d token, *warmup* %d persen, dan seed 42; jumlah *epoch* ditetapkan '
        'di muka sehingga data uji tidak dipakai untuk memilih model. Tahap ini '
        'didasarkan pada temuan Liu (2026) bahwa klasifikasi yang dilatih dengan label '
        'LLM menghasilkan kinerja yang mendekati klasifikasi yang dilatih dengan label '
        'manusia.' % (IB['epoch'], IB['lr_teks'], IB['batch'], IB['panjang'],
                      IB['warmup']))

cek(163, 'Teks yang memiliki label')
S.ganti(P[163], 'Teks yang memiliki label kemudian dibagi menjadi data latih dan data '
        'uji dengan rasio 80:20 secara *stratified*, sehingga proporsi setiap label '
        'pada kedua bagian sama. Pembagian dilakukan pada tingkat teks unik dan '
        'dikelompokkan menurut isi teks (StratifiedGroupKFold, lima lipatan, satu '
        'lipatan sebagai data uji), agar teks yang sama dengan konteks berbeda tidak '
        'muncul sekaligus di data latih dan data uji untuk mencegah *data leakage*. '
        'Teks seri dijadikan strata tersendiri sebelum dilabeli manual. Hasilnya '
        '9.660 teks latih dan 2.421 teks uji, dengan proporsi label yang hampir sama '
        'pada keduanya. Pembagian pada tahap ini menggunakan *seed* 42 agar dapat '
        'direproduksi.')
# paragraf ini di template tidak rata kanan-kiri seperti paragraf isi lainnya
_ppr = P[163]._p.get_or_add_pPr()
for _j in _ppr.findall(qn('w:jc')):
    _ppr.remove(_j)
_jc = docx.oxml.OxmlElement('w:jc')
_jc.set(qn('w:val'), 'both')
_rp = _ppr.find(qn('w:rPr'))
if _rp is not None:
    _rp.addprevious(_jc)
else:
    _ppr.append(_jc)

cek(166, 'Pelabelan manual mengikuti')
S.ganti(P[166], 'Pelabelan manual mengikuti pedoman yang sama dengan definisi label '
        'pada prompt. Sindiran dinilai dari maksud sebenarnya, teks yang hanya berisi '
        'tawa atau emoji tanpa arah yang jelas diberi label netral, dan teks yang '
        'mengandung unsur positif dan negatif dinilai dari unsur yang paling dominan. '
        'Teks seri dan sampel validasi diacak menjadi satu lembar kerja tanpa label '
        'model, sehingga peneliti tidak mengetahui teks mana yang seri. Untuk 93 dari '
        '422 teks pada lembar kerja tersebut, terutama unggahan yang panjang, peneliti '
        'membaca ringkasan yang dibuat dengan bantuan AI, bukan teks aslinya, dan '
        'konteks pada seluruh lembar juga berupa ringkasan. Dampaknya diperiksa dengan '
        'menghitung ulang metrik validasi hanya pada teks yang dibaca utuh '
        '(Subbab 4.1).')

cek(168, 'Seluruh teks diklasifikasikan')
S.ganti(P[168], 'Klasifikasi teks dilakukan dengan dua model berbasis IndoBERT. Model '
        'utama adalah indobert-base-p1 hasil *fine-tune* pada Subbab 3.1.2.5. Sebagai '
        'pembanding dipakai model siap pakai mdhugol/indonesia-bert-sentiment-'
        'classification tanpa pelatihan ulang, yang dipilih dari tiga kandidat model '
        'sentimen berbahasa Indonesia di HuggingFace setelah ketiganya diuji pada 20 '
        'contoh teks dari data penelitian yang separuhnya sengaja dipilih karena '
        'mengandung slang pasar modal. Karena model pembanding menggunakan nama label '
        'generik, pemetaan LABEL_0, LABEL_1, dan LABEL_2 ke positif, netral, dan '
        'negatif diverifikasi terlebih dahulu menggunakan tiga kalimat uji yang '
        'sentimennya tidak ambigu.')

cek(169, 'Model dijalankan tanpa')
S.ganti(P[169], 'Model pembanding menerima teks tanpa konteks karena dilatih dengan '
        'satu teks per masukan, sedangkan model hasil *fine-tune* menerima pasangan '
        'teks dan konteks. Keduanya dijalankan dengan panjang maksimum 256 token. '
        'Langkah ini mengukur seberapa jauh model klasifikasi yang ringan dan dapat '
        'dijalankan ulang tanpa LLM mampu meniru label pada domain percakapan saham, '
        'dan seberapa besar manfaat pelatihan ulang dibanding model siap pakai.')

cek(171, 'Label hasil voting tiga LLM')
S.ganti(P[171], 'Label final (voting tiga LLM ditambah teks seri yang dilabeli manual) '
        'digunakan sebagai *ground truth* untuk mengevaluasi kedua model IndoBERT. '
        'Sebelum digunakan, kelayakan label tersebut sebagai *ground truth* diperiksa '
        'pada langkah validasi dengan membandingkannya dengan label manual peneliti. '
        'Evaluasi dilakukan pada data uji dengan mencocokkan prediksi model dan label '
        'final untuk setiap teks. Sebagai pemeriksaan tambahan, prediksi kedua model '
        'juga dibandingkan langsung dengan label manual pada 150 sampel validasi, '
        'sehingga kinerja model terhadap label LLM dan terhadap penilaian manusia dapat '
        'dibandingkan.')

cek(177, 'Pada graf balasan dihitung')
S.ganti(P[177], 'Pada graf balasan dihitung empat ukuran *centrality*, yaitu *degree, '
        'betweenness, closeness*, dan *eigenvector* (Freeman, 1979; Bonacich, 1987). '
        '*Degree-in* dan *degree-out* dihitung pada graf berarah karena “dibalas” dan '
        '“membalas” memiliki makna yang berbeda. Tiga ukuran lainnya dihitung pada '
        'versi tak berarah karena ketiganya menafsirkan posisi akun sebagai jembatan '
        'dan jangkauan. *Betweenness* dihitung secara eksak, *closeness* disesuaikan '
        'dengan porsi simpul yang dapat dijangkau agar tetap terdefinisi pada graf yang '
        'terpecah, dan *eigenvector* dihitung pada komponen terbesar.')

cek(178, 'Karena satu akun')
S.ganti(P[178], 'Karena 44,7 persen baris balasan berada pada unggahan satu akun, '
        '*centrality* dihitung dalam dua versi, yaitu dengan dan tanpa akun tersebut, '
        'agar temuan tidak bergantung pada satu *outlier*. Lima puluh akun dengan '
        '*degree* tertinggi kemudian diklasifikasikan secara manual ke dalam tipe '
        'aktor, yaitu Media/Berita, Analis/Praktisi, Komunitas/Grup, Influencer Ritel, '
        'Institusi/Regulator, Akun Anonim, dan Lainnya, berdasarkan profil dan isi '
        'unggahan akun. ' + (
            '[[Lengkapi setelah klasifikasi selesai: urutan keputusan, '
            'tanggal pemeriksaan profil, dan bahwa usulan awal dibantu AI tanpa bio lalu '
            'diverifikasi peneliti.]]' if TA is None else
            'Klasifikasi mengikuti tujuh langkah keputusan berurutan, yaitu akun resmi '
            'lembaga, organisasi media, kelompok atau komunitas, akun yang fokusnya di '
            'luar pasar modal, perorangan dengan kredensial pasar modal yang dapat dicek, '
            'perorangan dengan identitas asli, dan akun anonim. Usulan awal dibuat dengan '
            'bantuan AI dari nama akun, jumlah pengikut, umur akun, dan teks pada data, '
            'tanpa bio. Pada %s, bio dan keterangan profil publik setiap akun '
            'dikumpulkan dengan bantuan AI, lalu usulan diperbarui menurut langkah '
            'keputusan tersebut. Peneliti memeriksa setiap akun dan menetapkan tipe '
            'akhirnya. Sebanyak %d dari 50 usulan awal berubah setelah pemeriksaan '
            'profil.' % (TA['tanggal'], TA['n_ubah'])))

# Tabel 3.4 (konfigurasi): baris pembagian data dan IndoBERT
t6 = dok.tables[6]
assert t6.rows[3].cells[0].text.startswith('Pembagian Data')
assert t6.rows[5].cells[0].text.startswith('Klasifikasi IndoBERT')


def isi_sel(sel, teks):
    par = sel.paragraphs[0]
    S.ganti(par, teks)


isi_sel(t6.rows[3].cells[2], '80:20, stratified per label, dikelompokkan per teks, '
        'seri sebagai strata; seed 42')
isi_sel(t6.rows[4].cells[2], '150 sampel acak dari data uji (tanpa teks seri)')
isi_sel(t6.rows[5].cells[1], 'Model, masukan, epoch, laju belajar, batch, panjang maksimum')
isi_sel(t6.rows[5].cells[2], 'indobert-base-p1 (fine-tune), pasangan teks-konteks, '
        '%d epoch, %s, batch %d, %d token; pembanding mdhugol tanpa latih ulang'
        % (IB['epoch'], IB['lr_teks'], IB['batch'], IB['panjang']))

# ===== BAB IV =====
S.par('h1', 'BAB IV HASIL DAN PEMBAHASAN', halaman_baru=True)
S.isi('Bab ini menyajikan hasil penelitian dengan urutan yang sama seperti alur '
      'metodologi. Subbab 4.1 menilai kelayakan label sentimen yang menjadi atribut '
      'node, Subbab 4.2 menggambarkan bentuk umum jaringan balasan, Subbab 4.3 sampai '
      '4.6 menjawab RQ1 sampai RQ4 secara berurutan, dan Subbab 4.7 merangkai '
      'temuan-temuan tersebut menjadi pembahasan.')

# 4.1
S.par('h2', '4.1 Data dan Kelayakan Label Sentimen')
S.isi('Data akhir terdiri atas 1.440 unggahan dari 491 akun dan 11.421 baris balasan '
      'dari 6.687 akun. Sebanyak 657 unggahan (45,6 persen) memiliki balasan dan '
      'membentuk jaringan percakapan, sedangkan 783 unggahan tidak dibalas sama '
      'sekali. Setelah dibersihkan dan dideduplikasi, terdapat 12.081 teks unik yang '
      'dilabeli. Ringkasan hasil pelabelan disajikan pada Tabel 4.1.')
S.tabel('Tabel 4.1 Hasil Pelabelan Sentimen Tiga LLM',
        ['Ukuran', 'Nilai'],
        [['Teks unik yang dilabeli', '12.081'],
         ['Disepakati ketiga model', '7.823 (64,8%)'],
         ['Disepakati dua dari tiga model', '3.986 (33,0%)'],
         ['Seri, dilabeli manual', '272 (2,3%)'],
         ['Sebaran label final', 'negatif 53,8%; netral 32,4%; positif 13,7%'],
         ["Fleiss' kappa, seluruh teks unik", '0,592 (sedang)'],
         ["Fleiss' kappa, unggahan (N = 1.369)", '0,620; SK 95% [0,593; 0,646]'],
         ["Fleiss' kappa, komentar dan balasan (N = 10.841)",
          '0,573; SK 95% [0,562; 0,583]'],
         ["Cohen's kappa gemma4:12b – qwen3.5:9b", '0,630'],
         ["Cohen's kappa gemma4:12b – gpt-oss:20b", '0,557'],
         ["Cohen's kappa qwen3.5:9b – gpt-oss:20b", '0,600']],
        [9.0, 6.5], rata=['left', 'left'])
S.isi("Kesepakatan ketiga model tergolong sedang sampai kuat menurut skala Landis dan "
      "Koch (1977). Nilai ini tidak mencapai 0,85, dan memang tidak dapat dicapai dari "
      "label yang ada: di antara 96 kombinasi tiga model yang diuji, termasuk model "
      "pembanding yang tidak dipakai, tidak satu pun melampaui 0,71 pada tiga kelas. "
      "Penyebab utamanya adalah batas antara netral dan berpolaritas. Ketika hanya "
      "teks yang dinilai berpolaritas oleh ketiga model yang dihitung, kappa naik "
      "menjadi 0,864 pada unggahan (N = 538) dan 0,754 pada balasan (N = 5.687). "
      "Angka ini tidak dipakai sebagai kappa penelitian karena menjawab pertanyaan "
      "yang berbeda, yaitu seberapa sepakat arah polaritas pada kasus yang paling "
      "jelas, tetapi menunjukkan di mana ketidaksepakatan berada.")
S.isi('Kesepakatan antarmodel belum membuktikan bahwa labelnya benar. Karena itu label '
      'dibandingkan dengan label manual peneliti pada 150 teks acak dari data uji '
      '(Tabel 4.2).')
S.tabel('Tabel 4.2 Validasi Label LLM terhadap Label Manual Peneliti',
        ['Label dibandingkan', 'Akurasi', 'F1 makro', "Cohen's kappa"],
        [['Voting tiga LLM (label final)', '0,680', '0,696', '0,494'],
         ['gemma4:12b', '0,613', '0,632', '0,417'],
         ['qwen3.5:9b', '0,673', '0,665', '0,462'],
         ['gpt-oss:20b', '0,667', '0,630', '0,453'],
         ['Voting tiga LLM, hanya teks yang dibaca utuh (n = 105)', '0,686', '0,720',
          '0,502']],
        [8.0, 2.3, 2.3, 2.9], rata=['left', 'center', 'center', 'center'])
S.isi('Voting tiga LLM lebih sesuai dengan penilaian manusia daripada setiap model '
      'penyusunnya, sejalan dengan temuan Cielen dkk. (2026). Hasil pada teks yang '
      'dibaca utuh hampir sama dengan hasil seluruh sampel, sehingga pemakaian '
      'ringkasan pada sebagian lembar kerja tidak mengubah kesimpulan. Matriks '
      'kekeliruan menunjukkan pola yang lebih penting daripada angka agregatnya. Dari '
      '90 teks yang dinilai netral oleh peneliti, 38 dinilai negatif oleh voting LLM, '
      'sedangkan teks yang dinilai negatif oleh peneliti hampir seluruhnya juga '
      'dinilai negatif oleh LLM (43 dari 44). Artinya, LLM cenderung lebih cepat '
      'membaca teks netral sebagai negatif. Kecenderungan ini membuat porsi sentimen '
      'negatif pada Subbab 4.6 kemungkinan lebih tinggi daripada penilaian manusia, '
      'dan diperhitungkan dalam penafsiran.')

S.isi(IB['paragraf_hasil'])
S.tabel('Tabel 4.3 Kinerja Model Klasifikasi IndoBERT',
        ['Model', 'Acuan', 'Akurasi', 'F1 makro', "Cohen's kappa"],
        IB['baris_tabel'], [5.0, 4.4, 2.0, 2.0, 2.4],
        rata=['left', 'left', 'center', 'center', 'center'])
S.isi(IB['paragraf_tafsir'])

# 4.2
S.par('h2', '4.2 Struktur Global Jaringan Balasan')
S.isi('Sebelum menilai posisi tiap akun, bentuk umum jaringan balasan perlu diketahui '
      'lebih dahulu (Newman, 2003). Properti global jaringan disajikan pada Tabel 4.4.')
S.tabel('Tabel 4.4 Properti Global Jaringan Balasan',
        ['Properti', 'Nilai', 'Properti', 'Nilai'],
        [['Simpul (akun)', '6.716', 'Resiprositas', '0,132'],
         ['Sisi berarah', '9.346', 'Asortativitas derajat', '−0,255'],
         ['Kepadatan', '0,000207', 'Jarak rata-rata', '3,51'],
         ['Komponen lemah', '29', 'Diameter', '11'],
         ['Komponen terbesar', '6.633 (98,8%)', 'Komunitas Louvain', '130'],
         ['Derajat rata-rata', '2,60', 'Modularitas Q', '0,691'],
         ['Koefisien klasterisasi', '0,048', 'Indeks E-I', '−0,650'],
         ['Simpul berderajat satu', '77,6%', 'Pangsa derajat masuk akun teratas',
          '34,6%']],
        [4.4, 3.2, 5.0, 3.0], rata=['left', 'center', 'left', 'center'])
S.isi('Jaringan balasan sangat jarang (kepadatan 0,000207), tetapi hampir seluruh akun '
      '(98,8 persen) tetap terhubung dalam satu komponen dengan jarak rata-rata hanya '
      '3,51 langkah. Kombinasi ini hanya mungkin bila ada simpul pusat yang '
      'menjembatani banyak akun. Resiprositas yang rendah (13,2 persen) dan klasterisasi '
      'yang sangat kecil (0,048) menunjukkan bahwa balasan umumnya mengalir satu arah: '
      'akun membalas pusat, tetapi jarang dibalas kembali dan jarang membalas sesama '
      'pembalas. Asortativitas negatif (−0,255) menegaskan bahwa akun berderajat tinggi '
      'terhubung terutama dengan akun berderajat rendah, bukan dengan sesama akun besar.')
S.isi('Modularitas 0,691 dengan 130 komunitas dan indeks E-I −0,650 menunjukkan bahwa '
      'sebagian besar sisi (7.203 dari 8.730 sisi bertetangga) berada di dalam '
      'komunitas. Komunitas-komunitas itu tidak terbentuk dari kelompok yang saling '
      'berdiskusi, melainkan dari kerumunan di sekitar satu akun pusat. Menurut '
      'tipologi Himelboim dkk. (2017), pola satu pusat yang menyerap derajat masuk '
      'dengan resiprositas rendah dan 77,6 persen simpul berderajat satu adalah '
      '*Broadcast Network*: akun pusat menyiarkan, dan kerumunan merespons tanpa '
      'saling bercakap. Gambar 4.1 memperlihatkan bentuk tersebut.')
if GAMBAR_GEPHI.exists():
    S.gambar(GAMBAR_GEPHI, 15.0,
             'Gambar 4.1. Jaringan Balasan Antarakun dengan Tata Letak ForceAtlas2 '
             '(1.490 Simpul Berderajat ≥ 2, Warna Menurut Komunitas Louvain)')
    S.isi('Gambar 4.1 dirender dengan Gephi dari hasil/graf_balasan_gephi.gexf. '
          'Delapan komunitas terbesar diberi warna, yaitu komunitas 40 (biru), 0 '
          '(oranye), 31 (hijau), 3 (merah), 91 (ungu), 26 (cokelat), 58 (merah muda), '
          'dan 1 (abu-abu tua). Komunitas lain berwarna abu-abu muda. Ukuran simpul '
          'sebanding dengan akar derajat, dan label ditampilkan pada sepuluh akun '
          'berderajat tertinggi.')
else:
    S.gambar(GAMBAR / 'gambar2_jaringan_balasan.png', 13.0,
             'Gambar 4.1. Jaringan Balasan Antarakun (1.490 Simpul Berderajat ≥ 2, '
             'Warna Menurut Komunitas Louvain)')
    S.isi('[[Ganti Gambar 4.1 dengan ekspor Gephi dari hasil/graf_balasan_gephi.gexf '
          'dan simpan sebagai laporan/gambar/gambar2_jaringan_balasan_gephi.png.]]')

# 4.3 RQ1
S.par('h2', '4.3 Distribusi Perhatian pada Jaringan Komentar (RQ1)')
S.isi('RQ1 menanyakan bagaimana *degree centrality* tersebar pada node unggahan dan '
      'node akun dalam jaringan komentar dua mode. Ringkasannya disajikan pada Tabel '
      '4.5 dan Gambar 4.2.')
S.tabel('Tabel 4.5 Distribusi Derajat pada Jaringan Komentar Dua Mode',
        ['Ukuran', 'Node unggahan', 'Node akun'],
        [['Jumlah node', '657', '6.687'],
         ['Median / rata-rata derajat', '4 / 15,99', '1 / 1,57'],
         ['Derajat maksimum', '318', '47'],
         ['Pangsa sisi milik 10% node teratas', '59,7%', '33,7%'],
         ['Koefisien Gini', '0,735', '0,317'],
         ['Node berderajat satu', '144 (21,9%)', '5.116 (76,5%)'],
         ['Eksponen pangkat α (x_min = 1)', '1,434', '2,065'],
         ['Statistik KS; nilai p bootstrap', '0,258; p = 0,192', '0,522; p < 0,001'],
         ['Kesimpulan uji pangkat', 'tidak ditolak', 'ditolak']],
        [7.0, 4.3, 4.3], rata=['left', 'center', 'center'])
S.gambar(GAMBAR / 'gambar1_distribusi_derajat.png', 15.0,
         'Gambar 4.2. Sebaran Derajat Node Unggahan (kiri) dan Node Akun (kanan) pada '
         'Skala Log-Log')
S.isi('Perhatian terhadap unggahan sangat timpang. Separuh unggahan berbalas hanya '
      'menarik empat akun atau kurang, sementara satu unggahan menarik 318 akun, dan '
      '10 persen unggahan teratas menguasai 59,7 persen seluruh sisi (Gini 0,735). '
      'Uji kecocokan mengikuti prosedur Clauset dkk. (2009) tidak menolak distribusi '
      'pangkat untuk node unggahan (p = 0,192). Eksponen 1,43 yang lebih kecil dari 2 '
      'menandakan ekor yang sangat tebal: rata-rata derajat terus dibentuk oleh '
      'segelintir unggahan ekstrem. Karena nilai statistik KS cukup besar dan '
      'pembangkitan sampel memakai hampiran kontinu, hasil ini dibaca sebagai '
      'kesesuaian yang tidak ditolak, bukan bukti kuat adanya mekanisme '
      '*preferential attachment* (Barabási & Albert, 1999).')
S.isi('Sisi akun menunjukkan pola yang berbeda. Sebanyak 76,5 persen akun hanya '
      'berpartisipasi pada satu unggahan, dan distribusinya tidak mengikuti hukum '
      'pangkat (p < 0,001) karena ekornya terlalu pendek: akun paling aktif pun hanya '
      'hadir pada 47 unggahan. Pola ini mengulang studi pendahuluan pada komentar '
      'YouTube (Subbab 2.3), tempat 91,7 persen pengguna hanya berkomentar sekali.')
S.isi('**Jawaban RQ1.** Distribusi *degree centrality* sangat timpang pada node '
      'unggahan dan konsisten dengan distribusi berekor panjang, sedangkan pada node '
      'akun hampir seragam rendah. Perhatian terpusat pada sedikit unggahan, sementara '
      'partisipasi tersebar pada banyak akun yang datang sekali lalu tidak kembali. '
      'Konsekuensinya, sentralitas akun lebih bermakna diukur pada jaringan balasan '
      'daripada pada jaringan komentar, sesuai rancangan dual projection (Everett & '
      'Borgatti, 2013).')

# 4.4 RQ2
S.par('h2', '4.4 Perbedaan Antarkategori Konten (RQ2)')
S.isi('RQ2 menanyakan apakah tingkat sentralitas dan keterlibatan berbeda antara lima '
      'kategori konten. Hasil uji Kruskal-Wallis disajikan pada Tabel 4.6 dan sebaran '
      'derajatnya pada Gambar 4.3.')
S.tabel('Tabel 4.6 Uji Kruskal-Wallis Antarkategori Konten (n = 657 Unggahan)',
        ['Variabel', 'H', 'df', 'p', 'ε²', 'Keputusan'],
        [['Derajat unggahan', '8,289', '4', '0,082', '0,007', 'tidak berbeda'],
         ['Betweenness unggahan', '7,335', '4', '0,119', '0,005', 'tidak berbeda'],
         ['Kerapatan audiens (graf proyeksi)', '2,145', '4', '0,709', '−0,003',
          'tidak berbeda'],
         ['Derajat audiens (graf proyeksi)', '1,783', '4', '0,776', '−0,003',
          'tidak berbeda']],
        [5.6, 1.6, 1.0, 1.6, 1.6, 3.2],
        rata=['left', 'center', 'center', 'center', 'center', 'center'])
S.gambar(GAMBAR / 'gambar4_boxplot_kategori.png', 14.0,
         'Gambar 4.3. Sebaran Derajat Unggahan per Kategori Konten')
S.isi('Tidak satu pun variabel berbeda signifikan antar kategori, dan ukuran efeknya '
      'praktis nol, sehingga uji lanjut Dunn tidak dijalankan. Median derajat kelima '
      'kategori berdekatan (3 sampai 5 akun per unggahan). Rata-rata memang berbeda '
      'jauh, misalnya 27,6 untuk Makro Pasar dan 25,4 untuk Geopolitik Ekonomi '
      'dibanding 9,7 untuk Emiten Bluechip, tetapi selisih itu ditarik oleh beberapa '
      'unggahan viral di ekor distribusi (Gambar 4.3), bukan oleh pergeseran seluruh '
      'kategori. Setiap kategori memiliki unggahan dengan lebih dari 100 peserta '
      'sekaligus banyak unggahan yang hampir tidak dibalas.')
S.isi('**Jawaban RQ2.** Tidak terdapat perbedaan sentralitas dan keterlibatan yang '
      'signifikan antara kelima kategori konten. Topik unggahan tidak menentukan '
      'besarnya perhatian; perbedaan perhatian terjadi di dalam kategori, antara '
      'unggahan yang viral dan yang tidak. Temuan ini mengarahkan perhatian ke siapa '
      'yang mengunggah, yang dijawab pada RQ4.')

# 4.5 RQ3
S.par('h2', '4.5 Penayangan dan Jumlah Pembalas Unik (RQ3)')
S.isi('RQ3 menanyakan hubungan antara jumlah penayangan sebuah unggahan dengan jumlah '
      'akun pembalas uniknya. Hubungan keduanya disajikan pada Gambar 4.4.')
S.gambar(GAMBAR / 'gambar3_sebar_view_peserta.png', 12.0,
         'Gambar 4.4. Jumlah Penayangan terhadap Jumlah Akun Pembalas Unik (n = 657, '
         'Skala Log-Log)')
S.isi('Korelasi Spearman antara penayangan dan jumlah pembalas unik adalah ρ = 0,689 '
      '(p < 0,001) pada seluruh 1.440 unggahan, dan nilainya tetap 0,689 ketika hanya '
      '657 unggahan berbalas yang dihitung. Hubungan ini kuat dan monoton. Median '
      'penayangan unggahan yang dibalas (4.419) lebih dari empat kali median seluruh '
      'unggahan (950). Kemiringan garis kecenderungan pada skala log-log adalah 0,53, '
      'artinya hubungannya sublinear: penayangan yang naik dua kali lipat hanya '
      'menambah pembalas unik sekitar 1,4 kali lipat. Makin besar jangkauan, makin '
      'kecil porsi penonton yang ikut membalas.')
S.isi('**Jawaban RQ3.** Jumlah penayangan berhubungan positif dan kuat dengan jumlah '
      'akun pembalas unik (ρ = 0,689), tetapi dengan imbal hasil yang menurun. '
      'Karena datanya observasional, arah hubungan tidak dapat dipastikan: penayangan '
      'dapat mendorong partisipasi, tetapi balasan yang ramai juga dapat mendorong '
      'algoritme X menayangkan unggahan lebih luas.')

# 4.6 RQ4
S.par('h2', '4.6 Aktor Sentral, Tipe Aktor, dan Sentimen (RQ4)')
S.par('h3', '4.6.1 Aktor Sentral')
S.isi('Sepuluh akun dengan derajat tertinggi pada jaringan balasan disajikan pada '
      'Tabel 4.7.')
S.tabel('Tabel 4.7 Sepuluh Akun Paling Sentral pada Jaringan Balasan',
        ['Akun', 'Derajat masuk', 'Derajat keluar', 'Betweenness', 'Eigenvector',
         'Komunitas', 'Sentimen dominan'],
        [['@LambeSahamjja', '3.234', '1', '0,801', '0,702', '40', 'netral'],
         ['@TradingDiary2', '443', '76', '0,135', '0,086', '0', 'netral'],
         ['@profesor_saham', '240', '10', '0,053', '0,025', '91', 'negatif'],
         ['@marvelle_danny', '157', '52', '0,042', '0,014', '3', 'negatif'],
         ['@saptaipb', '173', '21', '0,039', '0,009', '1', 'netral'],
         ['@txtpersahaman', '178', '15', '0,034', '0,012', '31', 'negatif'],
         ['@BenaRenjana', '94', '46', '0,018', '0,006', '1', 'netral'],
         ['@XaVzrus', '100', '34', '0,016', '0,008', '58', 'positif'],
         ['@Smash1014314', '120', '0', '0,028', '0,007', '90', 'negatif'],
         ['@desmondwira', '99', '7', '0,016', '0,007', '3', 'netral']],
        [3.1, 1.7, 1.7, 2.45, 2.45, 2.2, 2.4],
        rata=['left', 'center', 'center', 'center', 'center', 'center', 'center'])
S.isi('Satu akun, @LambeSahamjja, mendominasi hampir semua ukuran. Akun ini menerima '
      'balasan dari 3.234 akun, setara 34,6 persen seluruh derajat masuk, dan 44,7 '
      'persen baris balasan berada di 92 unggahannya. Betweenness 0,801 berarti '
      'sebagian besar jalur terpendek antarakun melewatinya. Namun derajat keluarnya '
      'hanya 1: akun ini hampir tidak pernah membalas. Komunitas 40 yang berpusat '
      'padanya menampung 2.716 akun, atau 40 persen seluruh simpul. Inilah pusat '
      '*Broadcast Network* yang terlihat pada Subbab 4.2.')
S.isi('Peringkat antarukuran sebagian besar sejalan. Tujuh dari sepuluh akun dengan '
      'derajat tertinggi juga termasuk sepuluh besar *betweenness*, dan korelasi '
      'Spearman antara derajat masuk dan *betweenness* seluruh akun adalah 0,586. '
      '*Eigenvector* berperilaku berbeda (korelasi dengan derajat hanya 0,135), karena '
      'nilainya didominasi kedekatan dengan @LambeSahamjja; dua akun dengan '
      '*eigenvector* tertinggi setelahnya bukan akun berderajat tinggi. Ketika '
      '@LambeSahamjja dikeluarkan, @TradingDiary2 menjadi pusat baru dengan '
      '*betweenness* naik dari 0,135 menjadi 0,311, tetapi tiga besar lainnya tetap '
      'sama. Struktur di luar akun dominan karena itu cukup stabil.')
S.isi('Dua ciri lain dari 50 akun teratas penting untuk penafsiran. Pertama, 18 akun '
      'memiliki derajat keluar paling banyak 2, sehingga posisi sentral umumnya '
      'diperoleh dengan menerima balasan, bukan dengan berdiskusi. Kedua, sembilan '
      'akun hanya memiliki satu atau dua teks dalam data; akun-akun ini masuk 50 besar '
      'karena satu komentar yang ramai dibalas, dan sebagian topiknya tidak terkait '
      'pasar modal. Satu akun lain, @grok, adalah bot AI yang membalas ketika di-tag '
      'pengguna, sehingga menjadi rujukan dalam percakapan saham.')

def daftar(item, kata='dan'):
    item = list(item)
    if len(item) == 1:
        return item[0]
    if len(item) == 2:
        return item[0] + ' ' + kata + ' ' + item[1]
    return ', '.join(item[:-1]) + ', ' + kata + ' ' + item[-1]


S.par('h3', '4.6.2 Tipe Aktor')
if TA is None:
    S.isi('[[Bagian ini dilengkapi setelah klasifikasi tipe aktor 50 akun teratas '
          'selesai: Tabel 4.8 rekap jumlah dan median sentralitas per tipe aktor, uji '
          'Kruskal-Wallis derajat antartipe, komposisi sentimen per tipe, serta jawaban '
          'tipe aktor mana yang mendominasi posisi sentral. Sumber angka: '
          'hasil/peringkat_top50.csv setelah tipe_aktor.py gabung.]]')
else:
    S.isi('Hasil klasifikasi tipe aktor pada 50 akun dengan derajat tertinggi '
          'disajikan pada Tabel 4.8. Pangsa derajat masuk dihitung terhadap seluruh '
          'derajat masuk 50 akun tersebut, dan komposisi sentimen adalah rata-rata '
          'proporsi per akun.')
    S.tabel('Tabel 4.8 Rekap Tipe Aktor pada 50 Akun Paling Sentral',
            ['Tipe aktor', 'Jumlah akun', 'Pangsa derajat masuk (persen)',
             'Median derajat', 'Median betweenness', 'Positif (persen)',
             'Netral (persen)', 'Negatif (persen)'],
            TA['baris_tabel'],
            [2.9, 1.5, 1.9, 1.7, 2.6, 1.8, 1.8, 1.8],
            rata=['left'] + ['center'] * 7)
    if TA['t_n'] == TA['t_d']:
        kal = ('Tipe %s memiliki jumlah akun terbanyak (%d akun) dan menerima %s '
               'persen derajat masuk.' % (TA['t_n'], TA['n_n'], TA['pangsa_d']))
    else:
        kal = ('Tipe dengan jumlah akun terbanyak adalah %s (%d akun). Derajat masuk '
               'terbesar diterima tipe %s, yaitu %s persen dari derajat masuk 50 akun '
               'teratas.' % (TA['t_n'], TA['n_n'], TA['t_d'], TA['pangsa_d']))
    kal += (' Sebanyak %d dari sepuluh akun teratas bertipe %s.'
            % (TA['n_top10'], TA['t_top10']))
    if TA['absen']:
        kal += (' Pada 50 akun teratas tidak terdapat akun bertipe %s.'
                % daftar(TA['absen'], 'maupun'))
    S.isi(kal)
    if 'Lainnya' in TA['med_teks'] and TA['t_d'] in TA['med_teks'] \
            and TA['t_d'] != 'Lainnya':
        S.isi('Akun bertipe Lainnya umumnya masuk 50 besar melalui sedikit teks yang '
              'ramai dibalas. Median jumlah teksnya %s teks, dibandingkan %s teks pada '
              'tipe %s. Fokus akun-akun ini berada di luar pasar modal.'
              % (TA['med_teks']['Lainnya'], TA['med_teks'][TA['t_d']], TA['t_d']))
    if TA['uji']:
        U4 = TA['uji']
        S.isi('Uji Kruskal-Wallis atas derajat total pada tipe yang memiliki paling '
              'sedikit tiga akun (%s) menghasilkan H = %s (df = %d, p %s). Derajat '
              'antartipe %s pada taraf 0,05.'
              % (daftar(U4['tipe']), U4['H'], U4['df'], U4['p'],
                 'berbeda signifikan' if U4['beda'] else 'tidak berbeda signifikan'))
    kal = ('Di antara tipe dengan paling sedikit tiga akun, porsi konten negatif '
           'tertinggi terdapat pada %s (%s persen), dan porsi netral tertinggi terdapat '
           'pada %s (%s persen).' % (TA['t_neg'], TA['neg'], TA['t_net'], TA['net']))
    if TA['kecil']:
        kal += (' Tipe dengan kurang dari tiga akun (%s) dibaca secara deskriptif.'
                % daftar(TA['kecil']))
    S.isi(kal)

S.par('h3', '4.6.3 Sentimen Konten Aktor Sentral')
S.isi('Komposisi sentimen konten 50 aktor teratas dibandingkan dengan seluruh akun '
      'lainnya pada Tabel 4.9, sedangkan komposisi per akun untuk 20 aktor teratas '
      'disajikan pada Gambar 4.5.')
S.tabel('Tabel 4.9 Komposisi Sentimen Aktor Sentral dan Akun Lainnya',
        ['Kelompok', 'Positif', 'Netral', 'Negatif'],
        [['50 aktor teratas', '15,2%', '41,2%', '43,6%'],
         ['Akun lainnya', '10,8%', '28,3%', '59,7%']],
        [5.0, 3.5, 3.5, 3.5], rata=['left', 'center', 'center', 'center'])
S.isi('Uji khi-kuadrat atas sentimen dominan per akun menghasilkan χ² = 9,670 '
      '(df = 2, p = 0,008) dengan Cramér V = 0,038.')
S.gambar(GAMBAR / 'gambar5_sentimen_aktor.png', 13.5,
         'Gambar 4.5. Komposisi Sentimen Konten 20 Aktor Paling Sentral')
S.isi('Aktor sentral lebih banyak menghasilkan konten netral (41,2 persen) dan lebih '
      'sedikit konten negatif (43,6 persen) dibanding akun lainnya (28,3 dan 59,7 '
      'persen). Perbedaan ini signifikan (p = 0,008), tetapi ukuran efeknya sangat '
      'kecil (Cramér V = 0,038), sehingga lebih tepat dibaca sebagai kecenderungan '
      'daripada pemisah yang tegas. Di antara 50 aktor teratas, 24 akun dominan '
      'netral, 23 dominan negatif, dan hanya 3 dominan positif. Variasinya juga lebar: '
      '@profesor_saham dan @Smash1014314 hampir seluruhnya negatif, sedangkan '
      '@tempodotco dan @TradingDiary2 didominasi konten netral (Gambar 4.5).')
S.isi('Pola paling mencolok terlihat pada komunitas terbesar. @LambeSahamjja sendiri '
      'dominan netral (54,3 persen netral, 30,9 persen negatif), tetapi 73,7 persen '
      'akun di komunitasnya dominan negatif, porsi tertinggi di antara lima komunitas '
      'terbesar (komunitas lain berkisar 27,2 sampai 56,1 persen). Konten yang '
      'disiarkan pusat cenderung berupa rangkuman informasi dan kabar pasar, sedangkan '
      'responsnya didominasi kekecewaan, kritik, dan kecurigaan terhadap manipulasi.')
S.isi('**Jawaban RQ4.** Posisi sentral pada jaringan balasan dikuasai satu akun, '
      '@LambeSahamjja, diikuti akun-akun dengan derajat jauh lebih kecil; struktur ini '
      'membentuk *Broadcast Network*. ' + (
          '[[Tipe aktor yang mendominasi: dilengkapi setelah klasifikasi selesai.]]'
          if TA is None else
          'Berdasarkan derajat masuk, tipe aktor yang mendominasi posisi sentral adalah '
          '%s (%s persen derajat masuk 50 akun teratas).' % (TA['t_d'], TA['pangsa_d']))
      + ' Konten aktor sentral cenderung lebih netral dan '
      'kurang negatif dibanding akun lainnya, tetapi dengan efek yang sangat kecil.')

# 4.7
S.par('h2', '4.7 Pembahasan')
S.isi('Keempat jawaban di atas membentuk satu gambaran. Percakapan saham di X pada '
      'periode pengamatan bukan jaringan diskusi, melainkan jaringan penonton. '
      'Perhatian terpusat pada sedikit unggahan (RQ1) dan satu akun pusat (RQ4), '
      'sebagian besar peserta hadir sekali lalu pergi (RQ1), dan hampir tidak ada '
      'balasan timbal balik (Subbab 4.2). Bentuk ini berbeda dari komunitas '
      'WallStreetBets di Reddit yang diorganisasi sebagai forum tertutup bertema '
      '(Matthies dkk., 2023), dan sesuai dengan dugaan pada Subbab 2.7 bahwa X '
      'menyebarkan percakapan melalui jaringan pengikut yang longgar. Pada struktur '
      'seperti ini, kualitas informasi yang beredar sangat bergantung pada sedikit '
      'akun pusat, sebagaimana diperingatkan Freeman (1979).')
S.isi('Temuan RQ2 dan RQ3 mempertegas implikasinya. Karena topik tidak menentukan '
      'besarnya perhatian, tetapi jangkauan menentukan partisipasi dengan imbal hasil '
      'yang menurun, sasaran edukasi yang efektif bukan topik tertentu, melainkan akun '
      'tertentu. Satu akun pusat menjangkau 40 persen simpul jaringan dalam satu '
      'komunitas, jauh lebih efisien daripada menjangkau ribuan akun pinggiran yang '
      'masing-masing hanya hadir sekali. Bagi OJK dan BEI, peta akun sentral seperti '
      'Tabel 4.7 dapat menjadi titik awal pemilihan mitra atau sasaran edukasi. ' + (
          '[[Lengkapi dengan tipe aktor: apakah posisi pusat diisi akun yang akuntabel '
          'atau tidak.]]' if TA is None else
          'Klasifikasi tipe aktor menunjukkan bahwa %s persen derajat masuk 50 akun '
          'teratas diterima tipe %s. ' % (TA['pangsa_d'], TA['t_d'])
          + ('Pada 50 akun tersebut tidak terdapat akun Institusi/Regulator maupun '
             'Analis/Praktisi.' if TA['n_inst'] + TA['n_analis'] == 0 else
             'Pada 50 akun tersebut terdapat %d akun Institusi/Regulator dan %d akun '
             'Analis/Praktisi.' % (TA['n_inst'], TA['n_analis']))
          + (' Oleh karena itu, perhatian terbesar dalam percakapan ini tertuju pada '
             'akun yang identitas penulisnya tidak dapat dikenali dari profil publik.'
             if TA['t_d'] == 'Akun Anonim' else '')))
S.isi('Dari sisi muatan, negativitas tidak terutama berasal dari akun pusat, '
      'melainkan dari responsnya: aktor sentral lebih netral, sedangkan pinggiran dan '
      'komunitas di sekitar pusat lebih negatif. Hal ini perlu dibaca dalam konteks '
      'periode pengamatan. Unggahan dalam data mencatat IHSG turun 8,01 persen hingga '
      'terkena *trading halt* dan turun 11,57 persen dalam sehari setelah MSCI membuka '
      'konsultasi penurunan status pasar Indonesia. Dengan latar pasar yang tertekan, '
      'dominasi sentimen negatif wajar, dan polanya sejalan dengan temuan Wu dkk. '
      '(2025) bahwa interaksi sosial investor ritel paling berisiko pada kondisi '
      '*bearish*. Dua hal membatasi kekuatan kesimpulan ini: ukuran efeknya sangat '
      'kecil, dan validasi menunjukkan LLM cenderung membaca teks netral sebagai '
      'negatif. Kecenderungan itu berlaku pada kedua kelompok, sehingga arah '
      'perbedaannya lebih dapat dipercaya daripada besaran porsinya.')
S.isi('Dari sisi metode, pelabelan dengan voting tiga LLM menghasilkan label yang '
      'cukup andal untuk dijadikan atribut node (kappa 0,57 sampai 0,62; akurasi 0,68 '
      'terhadap penilaian manusia), tetapi belum cukup tajam pada batas netral. '
      + IB['kalimat_pembahasan'] + ' Kombinasi ini menunjukkan bahwa nilai utama '
      'penelitian terletak pada struktur jaringan, sedangkan sentimen berfungsi '
      'sebagai atribut pelengkap yang perlu dibaca dengan hati-hati.')

# ===== BAB V =====
S.par('h1', 'BAB V KESIMPULAN DAN LIMITASI', halaman_baru=True)
S.par('h2', '5.1 Kesimpulan')
S.isi('Penelitian ini memetakan struktur perhatian dan sentralitas aktor dalam '
      'percakapan saham di X selama 5 Agustus sampai 3 November 2026. Keempat '
      'rumusan masalah terjawab sebagai berikut.')
S.butir('1.', 'Distribusi *degree centrality* pada node unggahan sangat timpang '
        '(10 persen unggahan teratas menguasai 59,7 persen sisi, Gini 0,735) dan '
        'konsisten dengan distribusi berekor panjang, sedangkan 76,5 persen node akun '
        'hanya berpartisipasi sekali. Perhatian terpusat pada sedikit unggahan.')
S.butir('2.', 'Tidak terdapat perbedaan sentralitas dan keterlibatan yang signifikan '
        'antara lima kategori konten (Kruskal-Wallis p = 0,082 untuk derajat dan '
        'p = 0,119 untuk *betweenness*). Topik tidak menentukan besarnya perhatian.')
S.butir('3.', 'Jumlah penayangan berhubungan kuat dengan jumlah akun pembalas unik '
        '(Spearman ρ = 0,689, p < 0,001), dengan hubungan sublinear: penayangan dua '
        'kali lipat hanya menambah pembalas sekitar 1,4 kali lipat.')
S.butir('4.', 'Posisi sentral pada jaringan balasan dikuasai @LambeSahamjja (34,6 '
        'persen derajat masuk, *betweenness* 0,801), dan jaringan secara keseluruhan '
        'berbentuk *Broadcast Network*. ' + (
            '[[Tipe aktor dominan: dilengkapi.]]' if TA is None else
            'Berdasarkan derajat masuk, tipe aktor yang mendominasi adalah %s (%s '
            'persen derajat masuk 50 akun teratas).' % (TA['t_d'], TA['pangsa_d']))
        + ' Konten '
        'aktor sentral lebih netral dan kurang negatif dibanding akun lainnya '
        '(χ² = 9,670, p = 0,008), tetapi ukuran efeknya sangat kecil (V = 0,038).')
S.isi('Secara praktis, sasaran edukasi pasar modal di media sosial lebih tepat '
      'ditentukan berdasarkan akun pusat daripada berdasarkan topik, karena perhatian '
      'terkumpul pada sedikit akun dan unggahan, bukan pada kategori konten tertentu.')

S.par('h2', '5.2 Limitasi')
S.butir('1.', 'Data diambil melalui pustaka tidak resmi twikit dengan pencarian kata '
        'kunci selama 90 hari, sehingga bukan sampel acak dari seluruh percakapan saham '
        'di X. Relasi yang dimodelkan terbatas pada balasan; *retweet*, kutipan, suka, '
        'dan relasi mengikuti tidak dianalisis.')
S.butir('2.', 'Periode pengamatan mencakup guncangan pasar yang tajam, sehingga '
        'komposisi sentimen belum tentu berlaku pada kondisi pasar normal.')
S.butir('3.', "Kesepakatan antarmodel pelabel tergolong sedang (Fleiss' kappa 0,573 "
        'sampai 0,620) dan validasi menunjukkan LLM cenderung membaca teks netral '
        'sebagai negatif. Validasi dan pelabelan seri dikerjakan oleh satu peneliti, '
        'dan untuk 93 teks peneliti membaca ringkasan buatan AI, bukan teks aslinya.')
S.butir('4.', 'Satu akun menguasai sebagian besar perhatian, sehingga beberapa ukuran '
        'global sangat dipengaruhinya; hal ini dikurangi dengan menghitung sentralitas '
        'tanpa akun tersebut. Uji pangkat memakai hampiran kontinu, dan deteksi '
        'komunitas memakai Louvain yang tidak menjamin keterhubungan tiap komunitas '
        '(Traag dkk., 2019).')
S.butir('5.', 'Profil akun dapat berubah setelah data diambil, sehingga klasifikasi '
        'tipe aktor mencerminkan keadaan pada saat pemeriksaan. ' + (
            '[[Sesuaikan dengan prosedur klasifikasi akhir.]]' if TA is None else
            'Bio profil publik dikumpulkan pada %s. Klasifikasi didasarkan pada '
            'informasi yang ditampilkan di X dan tidak memverifikasi identitas atau '
            'kredensial di luar platform.' % TA['tanggal']))

S.par('h2', '5.3 Arah Pengembangan')
S.butir('1.', 'Mengganti Louvain dengan Leiden dan menambahkan analisis temporal, '
        'misalnya membandingkan struktur jaringan sebelum dan sesudah hari-hari '
        'penurunan tajam IHSG.')
S.butir('2.', 'Melibatkan lebih dari satu pelabel manusia agar kesepakatan manusia dapat '
        'diukur, lalu melatih ulang IndoBERT dengan label manusia sebagai pembanding '
        'label LLM.')
S.butir('3.', 'Memperluas relasi ke *retweet* dan kutipan, serta menambahkan deteksi '
        'akun otomatis atau terkoordinasi untuk memisahkan akun pusat organik dari '
        'akun yang diperkuat secara artifisial.')

# ===== DAFTAR PUSTAKA =====
from pustaka import DAFTAR  # noqa: E402

S.par('h1', 'DAFTAR PUSTAKA', halaman_baru=True)
for entri in DAFTAR:
    S.par('isi', entri, ind={'left': 567, 'hanging': 567, 'right': 4})

dok.save(str(KELUAR))
print('Tersimpan:', KELUAR)
