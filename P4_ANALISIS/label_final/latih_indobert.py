"""Langkah 5c: fine-tune IndoBERT pada label final, bandingkan dengan model siap pakai.

  Model latih   : indobenchmark/indobert-base-p1 (Bab III 3.1.2.5)
  Pembanding    : mdhugol/indonesia-bert-sentiment-classification tanpa latih
                  ulang (Bab III 3.2.7), memakai pemetaan label di konfig.py
  Data          : label_final.csv -> split latih (80%) dan uji (20%) yang sudah
                  ditetapkan di siapkan_label.py (berstrata, dikelompokkan per
                  teks, seed 42)
  Masukan model : pasangan (TEKS, KONTEKS) -- sama dengan yang dibaca LLM saat
                  pelabelan. Pembanding mdhugol hanya menerima TEKS.
  Tanpa pemilihan epoch pada data uji: jumlah epoch tetap, model terakhir dipakai.

Keluaran (../hasil/indobert/):
  laporan_indobert.txt   metrik pada data uji (vs label final) dan pada 150 sampel
                         validasi (vs label manual), waktu latih dan inferensi
  prediksi_uji.csv       prediksi kedua model per teks uji
  model/                 bobot model hasil fine-tune (untuk demo / dipakai ulang)
"""
import math
import os
import random
import sys
import time
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
sys.path.insert(0, str(FOLDER.parent))
import konfig as K  # noqa: E402  -- wajib sebelum transformers (USE_TF=0)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from sklearn.metrics import (accuracy_score, classification_report,  # noqa: E402
                             cohen_kappa_score, confusion_matrix, f1_score)
from torch.utils.data import DataLoader, Dataset  # noqa: E402
from transformers import (AutoModelForSequenceClassification,  # noqa: E402
                          AutoTokenizer, DataCollatorWithPadding,
                          get_linear_schedule_with_warmup)

MODEL_LATIH = 'indobenchmark/indobert-base-p1'
MODEL_PEMBANDING = 'mdhugol/indonesia-bert-sentiment-classification'
KATEGORI = ['negatif', 'netral', 'positif']
SEED = 42
EPOCH = 3
LAJU_BELAJAR = 2e-5
BATCH = 16
PANJANG_MAKS = 256
PEMANASAN = 0.1
PELURUHAN = 0.01

KELUAR = FOLDER.parent / 'hasil' / 'indobert'

# INDOBERT_CEPAT=1 -> uji jalur kode saja: 256 teks, 1 epoch, keluaran terpisah.
CEPAT = os.environ.get('INDOBERT_CEPAT') == '1'
if CEPAT:
    EPOCH = 1
    KELUAR = KELUAR / '_uji_cepat'


def tetapkan_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


class Teks(Dataset):
    def __init__(self, frame, tokenizer, pakai_konteks=True, dengan_label=True):
        self.teks = frame['teks'].tolist()
        self.konteks = frame['konteks'].tolist()
        self.label = ([KATEGORI.index(v) for v in frame['label_final']]
                      if dengan_label else None)
        self.tok = tokenizer
        self.pakai_konteks = pakai_konteks

    def __len__(self):
        return len(self.teks)

    def __getitem__(self, i):
        kedua = self.konteks[i] if (self.pakai_konteks and self.konteks[i].strip()) else None
        isi = self.tok(self.teks[i], kedua, truncation='longest_first',
                       max_length=PANJANG_MAKS)
        if self.label is not None:
            isi['labels'] = self.label[i]
        return isi


def ukur(benar, tebak):
    return {'akurasi': accuracy_score(benar, tebak),
            'f1_makro': f1_score(benar, tebak, labels=KATEGORI, average='macro',
                                 zero_division=0),
            'kappa': cohen_kappa_score(benar, tebak, labels=KATEGORI)}


@torch.no_grad()
def prediksi(model, loader, perangkat, peta=None):
    model.eval()
    keluar = []
    for batch in loader:
        batch = {k: v.to(perangkat) for k, v in batch.items() if k != 'labels'}
        with torch.autocast('cuda', enabled=perangkat.type == 'cuda'):
            logit = model(**batch).logits
        keluar.extend(logit.argmax(-1).tolist())
    if peta is None:
        return [KATEGORI[i] for i in keluar]
    return [peta[i] for i in keluar]


def latih(latih_df, perangkat, catat):
    tok = AutoTokenizer.from_pretrained(MODEL_LATIH, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_LATIH, num_labels=len(KATEGORI), local_files_only=True,
        id2label=dict(enumerate(KATEGORI)),
        label2id={k: i for i, k in enumerate(KATEGORI)}).to(perangkat)
    pengumpul = DataCollatorWithPadding(tok)
    g = torch.Generator()
    g.manual_seed(SEED)
    loader = DataLoader(Teks(latih_df, tok), batch_size=BATCH, shuffle=True,
                        collate_fn=pengumpul, generator=g)
    langkah = EPOCH * len(loader)
    tanpa_peluruhan = ['bias', 'LayerNorm.weight']
    kelompok = [
        {'params': [p for n, p in model.named_parameters()
                    if not any(t in n for t in tanpa_peluruhan)],
         'weight_decay': PELURUHAN},
        {'params': [p for n, p in model.named_parameters()
                    if any(t in n for t in tanpa_peluruhan)],
         'weight_decay': 0.0},
    ]
    optim = torch.optim.AdamW(kelompok, lr=LAJU_BELAJAR)
    jadwal = get_linear_schedule_with_warmup(optim, int(PEMANASAN * langkah), langkah)
    skala = torch.cuda.amp.GradScaler(enabled=perangkat.type == 'cuda')

    mulai = time.time()
    for ep in range(1, EPOCH + 1):
        model.train()
        total, n = 0.0, 0
        t0 = time.time()
        for batch in loader:
            batch = {k: v.to(perangkat) for k, v in batch.items()}
            optim.zero_grad(set_to_none=True)
            with torch.autocast('cuda', enabled=perangkat.type == 'cuda'):
                rugi = model(**batch).loss
            skala.scale(rugi).backward()
            skala.unscale_(optim)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            skala.step(optim)
            skala.update()
            jadwal.step()
            total += rugi.item()
            n += 1
        catat('  epoch %d/%d  loss latih %.4f  (%.0f detik)'
              % (ep, EPOCH, total / n, time.time() - t0))
    lama = time.time() - mulai
    return model, tok, pengumpul, lama


def main():
    tetapkan_seed(SEED)
    KELUAR.mkdir(parents=True, exist_ok=True)
    perangkat = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    data = pd.read_csv(FOLDER / 'label_final.csv', dtype=str, keep_default_na=False)
    manual = pd.read_csv(FOLDER / 'label_manual_final.csv', dtype=str,
                         keep_default_na=False)
    latih_df = data[data['split'] == 'latih'].reset_index(drop=True)
    uji_df = data[data['split'] == 'uji'].reset_index(drop=True)
    if CEPAT:
        latih_df = latih_df.sample(256, random_state=SEED).reset_index(drop=True)
        uji_df = uji_df.sample(256, random_state=SEED).reset_index(drop=True)
    val = manual[manual['tujuan'] == 'validasi'].merge(data, on='kunci')

    baris = []

    def catat(teks=''):
        print(teks, flush=True)
        baris.append(teks)

    catat('FINE-TUNE INDOBERT DAN PEMBANDING SIAP PAKAI')
    catat('=' * 66)
    catat('Perangkat   : %s' % (torch.cuda.get_device_name(0)
                                if perangkat.type == 'cuda' else 'CPU'))
    catat('Data        : latih %d teks, uji %d teks, validasi manual %d teks'
          % (len(latih_df), len(uji_df), len(val)))
    catat('Sebaran latih: ' + ', '.join(
        '%s %.1f%%' % (k, 100.0 * (latih_df['label_final'] == k).mean()) for k in KATEGORI))
    catat('Model latih : %s, masukan (teks, konteks)' % MODEL_LATIH)
    catat('Parameter   : epoch %d, lr %.0e, batch %d, panjang maks %d, '
          'warmup %.0f%%, weight decay %.2f, fp16, seed %d'
          % (EPOCH, LAJU_BELAJAR, BATCH, PANJANG_MAKS, 100 * PEMANASAN,
             PELURUHAN, SEED))
    catat('')
    catat('Melatih...')
    model, tok, pengumpul, lama_latih = latih(latih_df, perangkat, catat)
    catat('  total waktu latih: %.1f menit' % (lama_latih / 60.0))
    model.save_pretrained(KELUAR / 'model')
    tok.save_pretrained(KELUAR / 'model')

    t0 = time.time()
    uji_loader = DataLoader(Teks(uji_df, tok), batch_size=64, collate_fn=pengumpul)
    uji_df['pred_finetune'] = prediksi(model, uji_loader, perangkat)
    lama_inferensi = time.time() - t0
    val_loader = DataLoader(Teks(val, tok, dengan_label=False), batch_size=64,
                            collate_fn=pengumpul)
    val['pred_finetune'] = prediksi(model, val_loader, perangkat)
    del model
    torch.cuda.empty_cache()

    # pembanding siap pakai: hanya teks, label generik dipetakan lewat konfig
    tok_b = AutoTokenizer.from_pretrained(MODEL_PEMBANDING, local_files_only=True)
    model_b = AutoModelForSequenceClassification.from_pretrained(
        MODEL_PEMBANDING, local_files_only=True).to(perangkat)
    peta = {i: K.PETA_LABEL[nama] for i, nama in model_b.config.id2label.items()}
    kumpul_b = DataCollatorWithPadding(tok_b)
    uji_df['pred_mdhugol'] = prediksi(
        model_b, DataLoader(Teks(uji_df, tok_b, pakai_konteks=False), batch_size=64,
                            collate_fn=kumpul_b), perangkat, peta)
    val['pred_mdhugol'] = prediksi(
        model_b, DataLoader(Teks(val, tok_b, pakai_konteks=False, dengan_label=False),
                            batch_size=64, collate_fn=kumpul_b), perangkat, peta)

    catat('')
    catat('Waktu inferensi fine-tune pada %d teks uji: %.1f detik'
          % (len(uji_df), lama_inferensi))
    catat('')
    for judul, frame, acuan in (
            ('DATA UJI vs label final (voting 3 LLM + seri manual)', uji_df, 'label_final'),
            ('VALIDASI 150 vs label manual peneliti', val, 'label_manual'),
            ('VALIDASI, hanya teks asli dibaca, vs label manual',
             val[val['teks_asli_dibaca'] == 'True'], 'label_manual')):
        catat('%s (n = %d)' % (judul, len(frame)))
        catat('  %-34s %8s %9s %8s' % ('model', 'akurasi', 'F1 makro', 'kappa'))
        for nama, kol in (('IndoBERT fine-tune', 'pred_finetune'),
                          ('mdhugol siap pakai (pembanding)', 'pred_mdhugol')):
            h = ukur(frame[acuan], frame[kol])
            catat('  %-34s %8.3f %9.3f %8.3f' % (nama, h['akurasi'],
                                                  h['f1_makro'], h['kappa']))
        if acuan == 'label_final':
            catat('')
            catat('  Rincian per kelas, IndoBERT fine-tune:')
            for b in classification_report(frame[acuan], frame['pred_finetune'],
                                           labels=KATEGORI, digits=3,
                                           zero_division=0).splitlines():
                catat('    ' + b)
            cm = confusion_matrix(frame[acuan], frame['pred_finetune'], labels=KATEGORI)
            catat('  Matriks kekeliruan fine-tune (baris = label final, kolom = prediksi):')
            catat('  %10s' % '' + ''.join('%9s' % k for k in KATEGORI))
            for k, isi in zip(KATEGORI, cm):
                catat('  %10s' % k + ''.join('%9d' % v for v in isi))
        catat('')

    uji_df[['kunci', 'jenis', 'teks', 'konteks', 'label_final', 'sumber_label',
            'pred_finetune', 'pred_mdhugol']].to_csv(
        KELUAR / 'prediksi_uji.csv', index=False, encoding='utf-8-sig')
    (KELUAR / 'laporan_indobert.txt').write_text('\n'.join(baris) + '\n',
                                                encoding='utf-8')
    print('Tersimpan di', KELUAR)


if __name__ == '__main__':
    main()
