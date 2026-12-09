"""Angka IndoBERT dari P4_ANALISIS/hasil/indobert/laporan_indobert.txt (28 Nov 2026)."""

INDOBERT = {
    'epoch': 3,
    'lr_teks': '2×10⁻⁵',
    'batch': 16,
    'panjang': 256,
    'warmup': 10,
    'paragraf_hasil': (
        'Label final kemudian dipakai untuk melatih ulang indobert-base-p1. Pelatihan '
        'pada 9.660 teks latih selama tiga *epoch* memakan waktu 5,5 menit pada GPU '
        'NVIDIA RTX 4050 Laptop (6 GB), dan klasifikasi 2.421 teks uji hanya memerlukan '
        '13,2 detik. Kinerjanya dibandingkan dengan model siap pakai mdhugol pada '
        'Tabel 4.3.'),
    'baris_tabel': [
        ['IndoBERT fine-tune', 'Label final, data uji (n = 2.421)', '0,776', '0,731',
         '0,615'],
        ['mdhugol siap pakai', 'Label final, data uji (n = 2.421)', '0,644', '0,574',
         '0,388'],
        ['IndoBERT fine-tune', 'Label manual (n = 150)', '0,647', '0,610', '0,440'],
        ['mdhugol siap pakai', 'Label manual (n = 150)', '0,493', '0,455', '0,216'],
    ],
    'paragraf_tafsir': (
        'Pelatihan ulang menaikkan F1 makro dari 0,574 menjadi 0,731 terhadap label '
        'final, dan dari 0,455 menjadi 0,610 terhadap label manual. Model siap pakai '
        'gagal terutama karena tidak mengenali slang pasar modal dan konteks balasan, '
        'sesuai peringatan pada Subbab 2.6 bahwa akurasi model berlaku pada dataset '
        'tempat ia diuji. Pada model hasil *fine-tune*, kelas negatif paling mudah '
        'dikenali (F1 0,840), diikuti netral (0,732) dan positif (0,621); kelas positif '
        'paling sulit karena paling sedikit contohnya (13,9 persen data latih). Kappa '
        'model terhadap label final (0,615) setara dengan kesepakatan antar-LLM itu '
        'sendiri (0,57 sampai 0,62), sehingga model kecil ini meniru label LLM kurang '
        'lebih sebaik ketiga LLM saling menyepakati. Terhadap label manual, kinerjanya '
        '(akurasi 0,647) masih di bawah voting LLM (0,680), sehingga voting LLM tetap '
        'dipakai sebagai atribut node, sedangkan model IndoBERT berguna sebagai '
        'pengklasifikasi ringan untuk data baru tanpa harus menjalankan tiga LLM.'),
    'kalimat_pembahasan': (
        'Model IndoBERT hasil *fine-tune* mampu meniru label tersebut (F1 makro 0,731) '
        'dengan biaya komputasi jauh lebih rendah, jauh melampaui model siap pakai '
        '(0,574), tetapi belum menyamai voting LLM ketika diukur terhadap penilaian '
        'manusia.'),
}
