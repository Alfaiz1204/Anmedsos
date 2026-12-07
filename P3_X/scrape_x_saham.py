# Scraper percakapan saham di X (twikit + cookie). Cara pakai: P3_X/README.md.

import asyncio
import csv
import json
import os
import random
import re
import sys
from datetime import datetime, timedelta, timezone

if sys.version_info < (3, 10):
    sys.exit("Butuh Python 3.10+ (twifork tidak jalan di versi lebih lama).")

from twikit import Client

try:  # letak kelas error sempat berpindah antar versi
    from twikit.errors import TooManyRequests, TwitterException
except ImportError:
    from twikit import TooManyRequests, TwitterException


# ===== KONFIGURASI =====

FOLDER = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(FOLDER)
CACHE = os.path.join(FOLDER, ".cache_x")

FILE_COOKIE = os.path.join(FOLDER, "cookies.json")
FILE_POSTS = os.path.join(ROOT, "x_saham_posts_3months.csv")
FILE_REPLIES = os.path.join(ROOT, "x_saham_replies_3months.csv")

RENTANG_HARI = 90
BAHASA = ""  # "" = tanpa filter: deteksi bahasa X sering salah pada cuitan pendek
MIN_BALASAN_CARI = 0  # 0 = mati; penyaringan dilakukan di sisi klien
LEWATI_TANPA_BALASAN = True  # tetap dicatat di CSV post, tanpa memanggil TweetDetail
POST_PER_KEYWORD = 40
MAKS_BALASAN_PER_POST = 200
MAKS_KEDALAMAN = 3  # 1 = komentar saja, 2 = + balasan, 3 = + balasan dari balasan
PENDALAMAN = False  # True: +1 permintaan per cabang terpotong (mahal)
JEDA = (5.0, 9.0)  # detik; di bawah ~4 detik X memutus koneksi diam-diam
PERCOBAAN = 2  # percobaan ulang per permintaan
AMBANG_ISTIRAHAT = 5  # kegagalan beruntun sebelum istirahat panjang
ISTIRAHAT = 900  # detik

WIB = timezone(timedelta(hours=7))
HARI_ID = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]

KEYWORD_GROUPS = {
    "Emiten_Bluechip": [
        "$BBCA", "$BBRI", "$BMRI", "$TLKM", "$ASII",
        "$BBNI", "$AMMN", "$BREN", "$TPIA", "$ICBP",
        # varian tanpa $: banyak trader menulis kode emiten polos
        "saham BBCA", "saham BBRI", "saham BMRI", "saham TLKM", "saham ASII",
        "BBCA IHSG", "BBRI IHSG", "BMRI IHSG", "TLKM IHSG",
    ],
    "Emiten_Volatil": [
        "$GOTO", "$BUMI", "$CUAN", "$PANI", "$BRPT",
        "$DEWA", "$RAJA", "$COCO", "$SQMI",
        "saham GOTO", "saham BUMI", "saham CUAN", "saham PANI", "saham BRPT",
        "GOTO saham", "BUMI saham", "CUAN saham",
    ],
    "Makro_Pasar": [
        "IHSG", "IHSG hari ini", "Bursa Efek Indonesia", "BEI saham",
        "pasar saham Indonesia", "saham Indonesia hari ini",
        "indeks harga saham gabungan",
    ],
    "Geopolitik_Ekonomi": [
        "suku bunga The Fed IHSG", "inflasi saham Indonesia", "geopolitik IHSG",
        "perang dampak saham Indonesia", "tarif Trump IHSG",
        "rupiah melemah saham", "BI rate saham",
    ],
    "Slang_Sentimen": [
        "IHSG merah", "IHSG hijau", "saham nyangkut", "cut loss saham",
        "pom pom saham", "bandar saham", "serok saham murah",
        "ARA saham", "ARB saham", "saham gorengan",
    ],
}

# untuk finance_score: makin banyak istilah pasar modal, makin yakin bukan homonim
ISTILAH_FINANSIAL = [
    "ihsg", "saham", "bursa", "emiten", "bei", "idx", "investor", "trading",
    "trader", "dividen", "rupiah", "indeks", "bullish", "bearish", "cuan",
    "nyangkut", "cutloss", "cut loss", "ara", "arb", "pasar modal", "lot",
    "portofolio", "analisa teknikal", "fundamental", "the fed", "suku bunga",
    "inflasi", "capital gain", "right issue", "ipo",
]


# ===== UTILITAS =====

def potong(teks, n=500):
    """Rapikan teks jadi satu baris dan potong supaya CSV tidak membengkak."""
    return re.sub(r"\s+", " ", str(teks or "")).strip()[:n]


def akun(user):
    """Samakan format nama akun dengan dataset YouTube: selalu diawali '@'."""
    nama = getattr(user, "screen_name", None) if user else None
    return "@" + nama if nama else ""


def ambil(obj, nama, bawaan=None):
    """getattr yang tahan banting. Atribut twikit berupa property yang bisa melempar error."""
    try:
        nilai = getattr(obj, nama, bawaan)
    except Exception:
        return bawaan
    return bawaan if nilai is None else nilai


def waktu_utc(tweet):
    """Waktu tweet sebagai datetime UTC naive, apa pun format yang dikembalikan twikit."""
    dt = ambil(tweet, "created_at_datetime")
    if isinstance(dt, datetime):
        return dt.astimezone(timezone.utc).replace(tzinfo=None) if dt.tzinfo else dt

    mentah = ambil(tweet, "created_at")
    if isinstance(mentah, str):
        for pola in ("%a %b %d %H:%M:%S %z %Y", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d %H:%M:%S"):
            try:
                dt = datetime.strptime(mentah, pola)
                return dt.astimezone(timezone.utc).replace(tzinfo=None) if dt.tzinfo else dt
            except ValueError:
                continue
    return None


def ke_wib(dt):
    """(string WIB, jam, nama hari). Dikembalikan kosong kalau waktunya tidak terbaca."""
    if dt is None:
        return "", "", ""
    lokal = dt.replace(tzinfo=timezone.utc).astimezone(WIB)
    return lokal.strftime("%Y-%m-%d %H:%M:%S"), lokal.hour, HARI_ID[lokal.weekday()]


def selisih_jam(awal, akhir):
    """Jarak dua waktu dalam jam, dibulatkan 2 desimal. Dipakai untuk delay balasan."""
    if awal is None or akhir is None:
        return ""
    return round((akhir - awal).total_seconds() / 3600, 2)


def skor_finansial(teks):
    rendah = str(teks or "").lower()
    return sum(1 for kata in ISTILAH_FINANSIAL if kata in rendah)


def teks_tweet(tweet):
    """full_text lebih lengkap daripada text, tapi tidak selalu ada."""
    return ambil(tweet, "full_text") or ambil(tweet, "text") or ""


def daftar_mention(teks):
    """Balasan di X hampir selalu diawali @mention. Dipakai untuk kolom reply_mention."""
    return " | ".join(dict.fromkeys(re.findall(r"@(\w{1,15})", str(teks or ""))))


def tulis_csv(path, baris, kolom):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=kolom, extrasaction="ignore")
        w.writeheader()
        w.writerows(baris)


# ===== PEMANGGILAN API =====

# None = tweet memang tidak ada (catat kosong); GAGAL = permintaan gagal (jangan
# dicatat, coba lagi). Tanpa pembedaan ini, kegagalan jaringan terbaca "tanpa balasan".
GAGAL = object()

_beruntun = 0


async def panggil(fungsi, *args, **kwargs):
    """
    Bungkus satu permintaan ke X. Menangani empat hal:
    - rate limit 429: tidur sampai jendela limit direset, lalu ulangi
    - error jaringan sementara: diulang beberapa kali dengan jeda menanjak
    - tweet terhapus/diprotect: kembalikan None
    - kegagalan beruntun: istirahat panjang, karena itu tanda X sedang mencekik koneksi
    """
    global _beruntun

    for percobaan in range(1, PERCOBAAN + 1):
        try:
            hasil = await fungsi(*args, **kwargs)
            _beruntun = 0
            await asyncio.sleep(random.uniform(*JEDA))
            return hasil
        except TooManyRequests as e:
            reset = getattr(e, "rate_limit_reset", None)
            jeda = 60
            if reset:
                detik = reset.timestamp() if isinstance(reset, datetime) else float(reset)
                jeda = max(10, int(detik - datetime.now(timezone.utc).timestamp()) + 5)
            print(f"    [limit] tidur {jeda} detik...", flush=True)
            await asyncio.sleep(jeda)
        except TwitterException as e:
            print(f"    [lewati] {type(e).__name__}: {str(e)[:90]}", flush=True)
            return None
        except Exception as e:
            print(f"    [ulang {percobaan}/{PERCOBAAN}] {type(e).__name__}: {str(e)[:70]}",
                  flush=True)
            await asyncio.sleep(5 * percobaan)

    # timeout beruntun = X menolak diam-diam; istirahat agar akun tidak dibatasi
    _beruntun += 1
    if _beruntun >= AMBANG_ISTIRAHAT:
        print(f"    [istirahat] {_beruntun} kegagalan beruntun, berhenti "
              f"{ISTIRAHAT // 60} menit supaya tidak kena blokir.", flush=True)
        await asyncio.sleep(ISTIRAHAT)
        _beruntun = 0
    return GAGAL


async def halaman_penuh(hasil, maks):
    """Kumpulkan Result twikit lintas halaman sampai mencapai `maks` atau habis."""
    if hasil is GAGAL or not hasil:
        return []
    kumpulan = list(hasil)
    while len(kumpulan) < maks:
        berikut = await panggil(hasil.next)
        if berikut is GAGAL or not berikut:
            break
        kumpulan.extend(berikut)
        hasil = berikut
    return kumpulan[:maks]


# ===== TAHAP 1: KUMPULKAN POST =====

def rakit_query(keyword, sejak, sampai):
    """
    Query X Search. Dua filter yang selalu dipakai:
    -filter:replies  -> hanya post akar, bukan balasan orang lain
    -filter:retweets -> retweet tidak membawa relasi baru, hanya menggandakan node

    lang: dan min_replies: sengaja dimatikan secara bawaan. Keduanya memangkas hasil
    jauh lebih banyak daripada yang terlihat: deteksi bahasa X meleset pada cuitan
    pendek berisi kode emiten, dan min_replies: membuang post yang balasannya baru
    muncul setelah tweet diindeks. Jalankan cek_query.py untuk melihat selisihnya.
    """
    bagian = [keyword, "-filter:replies", "-filter:retweets"]
    if BAHASA:
        bagian.append(f"lang:{BAHASA}")
    if MIN_BALASAN_CARI:
        bagian.append(f"min_replies:{MIN_BALASAN_CARI}")
    bagian.append(f"since:{sejak:%Y-%m-%d}")
    bagian.append(f"until:{sampai:%Y-%m-%d}")
    return " ".join(bagian)


async def cari_post(client):
    """Telusuri semua kata kunci, kembalikan dict {tweet_id: info post}."""
    sampai = datetime.now(timezone.utc)
    sejak = sampai - timedelta(days=RENTANG_HARI)
    kumpulan = {}

    for grup, keywords in KEYWORD_GROUPS.items():
        for keyword in keywords:
            query = rakit_query(keyword, sejak, sampai)
            print(f"[cari] {grup} :: {keyword}", flush=True)

            hasil = await panggil(client.search_tweet, query, "Latest", 20)
            tweets = await halaman_penuh(hasil, POST_PER_KEYWORD)

            baru = 0
            for t in tweets:
                tid = str(ambil(t, "id", ""))
                if not tid:
                    continue

                if tid in kumpulan:
                    # post yang tertangkap beberapa kata kunci: kelompok pertama dipertahankan
                    kumpulan[tid]["matched"].add(keyword)
                    continue

                kumpulan[tid] = {
                    "tweet": t,
                    "grup": grup,
                    "query": keyword,
                    "matched": {keyword},
                }
                baru += 1

            print(f"       {len(tweets)} tweet, {baru} baru (total {len(kumpulan)})", flush=True)

    return kumpulan


# ===== TAHAP 2: KUMPULKAN BALASAN =====

async def pohon_balasan(client, post_id):
    """
    Susun percakapan satu post jadi pohon.

    Respons TweetDetail X sudah memuat balasan bersarang dalam satu daftar datar,
    jadi strukturnya direkonstruksi lewat in_reply_to, bukan dengan satu panggilan
    API per balasan. Panggilan tambahan hanya dilakukan untuk cabang yang jelas
    masih terpotong, supaya hemat kuota.

    Kembalian: daftar (tweet, level, parent_id) dengan level 1 = balasan langsung,
    atau None kalau post-nya gagal diambil sama sekali.
    """
    detail = await panggil(client.get_tweet_by_id, post_id)
    if detail is GAGAL:
        return None          # dibedakan dari [] supaya bisa dicoba ulang nanti
    if detail is None:
        return []

    datar = {}
    for t in await halaman_penuh(ambil(detail, "replies"), MAKS_BALASAN_PER_POST):
        tid = str(ambil(t, "id", ""))
        if tid:
            datar[tid] = t

    # balasan yang induknya tidak terambil digantung ke akar supaya tidak hilang
    terpakai, hasil, antrean = set(), [], [(post_id, 0)]
    while antrean:
        induk_id, level = antrean.pop(0)
        if level >= MAKS_KEDALAMAN:
            continue
        for tid, t in datar.items():
            if tid in terpakai or str(ambil(t, "in_reply_to", "")) != str(induk_id):
                continue
            terpakai.add(tid)
            hasil.append((t, level + 1, induk_id))
            antrean.append((tid, level + 1))

    for tid, t in datar.items():
        if tid not in terpakai:
            terpakai.add(tid)
            hasil.append((t, 1, post_id))

    if not PENDALAMAN:
        return hasil

    # cabang yang punya balasan tapi tanpa anak = terpotong paginasi; ambil ulang
    anak_ada = {str(ambil(t, "in_reply_to", "")) for t, _, _ in hasil}
    for t, level, _ in list(hasil):
        tid = str(ambil(t, "id", ""))
        if level >= MAKS_KEDALAMAN or tid in anak_ada:
            continue
        if int(ambil(t, "reply_count", 0) or 0) <= 0:
            continue

        cabang = await panggil(client.get_tweet_by_id, tid)
        if cabang is GAGAL or cabang is None:
            continue
        for anak in await halaman_penuh(ambil(cabang, "replies"), 40):
            aid = str(ambil(anak, "id", ""))
            if aid and aid not in terpakai:
                terpakai.add(aid)
                hasil.append((anak, level + 1, tid))

    return hasil


# ===== PERAKITAN BARIS CSV =====

KOLOM_POST = [
    "tweet_id", "nama_akun", "judul_postingan", "published_date", "view_count",
    "like_count", "retweet_count", "quote_count", "reply_count", "bookmark_count",
    "follower_count", "following_count", "akun_verified", "akun_dibuat",
    "isi_postingan", "tweet_url", "user_id", "profile_url",
    "published_at_utc", "published_at_wib", "publish_jam_wib", "publish_hari_wib",
    "post_umur_hari", "lang", "is_quote", "punya_media", "media_count",
    "hashtags", "hashtag_count", "mentions", "mention_count",
    "teks_panjang_char", "teks_jumlah_kata",
    "komentar_terambil", "reply_terambil", "kedalaman_reply_maks", "comment_status",
    "keyword_group", "query_category", "matched_keywords", "finance_score",
]

KOLOM_REPLY = [
    "tweet_id", "id_komentar", "nama_akun_komentar", "nama_akun", "isi_komentar",
    "waktu_komentar", "judul_postingan", "like_komentar", "isi_reply",
    "isi_postingan", "waktu_reply", "akun_reply", "row_id", "thread_id",
    "reply_level", "is_reply", "parent_comment_id", "parent_author", "reply_path",
    "reply_mention", "direct_reply_count", "thread_total_reply_count",
    "komentar_user_id", "reply_user_id", "reply_profile_url",
    "is_creator_komentar", "is_creator_reply", "reply_like_count",
    "komentar_panjang_char", "komentar_jumlah_kata", "reply_panjang_char",
    "reply_jumlah_kata", "jam_komentar_wib", "hari_komentar_wib",
    "delay_komentar_jam", "delay_reply_jam", "waktu_komentar_utc", "waktu_reply_utc",
    "tweet_url", "tweet_published_date", "tweet_view_count",
    "keyword_group", "query_category",
]


def baris_post(info, statistik):
    """Satu baris pada x_saham_posts_3months.csv."""
    t = info["tweet"]
    user = ambil(t, "user")
    tid = str(ambil(t, "id", ""))
    teks = teks_tweet(t)

    utc = waktu_utc(t)
    wib, jam, hari = ke_wib(utc)
    umur = (datetime.now(timezone.utc).replace(tzinfo=None) - utc).days if utc else ""

    hashtags = [str(h) for h in (ambil(t, "hashtags", []) or [])]
    mentions = daftar_mention(teks)
    media = ambil(t, "media", []) or []
    screen = getattr(user, "screen_name", "") if user else ""

    return {
        "tweet_id": tid,
        # nama kolom mengikuti dataset YouTube; isinya cuplikan teks tweet
        "judul_postingan": potong(teks, 120),
        "nama_akun": akun(user),
        "published_date": utc.strftime("%Y-%m-%d") if utc else "",
        "view_count": ambil(t, "view_count", 0),
        "like_count": ambil(t, "favorite_count", 0),
        "retweet_count": ambil(t, "retweet_count", 0),
        "quote_count": ambil(t, "quote_count", 0),
        "reply_count": ambil(t, "reply_count", 0),
        "bookmark_count": ambil(t, "bookmark_count", 0),
        "follower_count": ambil(user, "followers_count", 0),
        "following_count": ambil(user, "following_count", 0),
        "akun_verified": bool(ambil(user, "is_blue_verified", False) or ambil(user, "verified", False)),
        "akun_dibuat": ambil(user, "created_at", ""),
        "isi_postingan": potong(teks, 500),
        "tweet_url": f"https://x.com/{screen}/status/{tid}" if screen else "",
        "user_id": ambil(user, "id", ""),
        "profile_url": f"https://x.com/{screen}" if screen else "",
        "published_at_utc": utc.strftime("%Y-%m-%dT%H:%M:%SZ") if utc else "",
        "published_at_wib": wib,
        "publish_jam_wib": jam,
        "publish_hari_wib": hari,
        "post_umur_hari": umur,
        "lang": ambil(t, "lang", ""),
        "is_quote": bool(ambil(t, "is_quote_status", False)),
        "punya_media": bool(media),
        "media_count": len(media),
        "hashtags": " | ".join(hashtags),
        "hashtag_count": len(hashtags),
        "mentions": mentions,
        "mention_count": len(mentions.split(" | ")) if mentions else 0,
        "teks_panjang_char": len(teks),
        "teks_jumlah_kata": len(teks.split()),
        "komentar_terambil": statistik["komentar"],
        "reply_terambil": statistik["reply"],
        "kedalaman_reply_maks": statistik["kedalaman"],
        "comment_status": statistik["status"],
        "keyword_group": info["grup"],
        "query_category": info["query"],
        "matched_keywords": " | ".join(sorted(info["matched"])),
        "finance_score": skor_finansial(teks),
    }


def baris_balasan(info, simpul, nomor_awal):
    """
    Ubah pohon percakapan jadi baris CSV dengan konvensi yang sama seperti
    dataset komentar YouTube:

    - balasan tingkat 1  -> is_reply = False, isi di kolom *_komentar
    - balasan tingkat >=2 -> is_reply = True, kolom *_komentar menyimpan akar
      thread-nya dan kolom *_reply menyimpan balasannya sendiri

    Konvensi itu yang dibaca edgelist.py: dimensi Comment memakai baris
    is_reply == False, dimensi Reply memakai baris is_reply == True.
    """
    t = info["tweet"]
    post_id = str(ambil(t, "id", ""))
    post_user = ambil(t, "user")
    post_akun = akun(post_user)
    post_utc = waktu_utc(t)
    judul = potong(teks_tweet(t), 120)
    isi_post = potong(teks_tweet(t), 500)
    post_url = f"https://x.com/{getattr(post_user, 'screen_name', '')}/status/{post_id}"

    by_id = {str(ambil(x, "id", "")): x for x, _, _ in simpul}
    induk_dari = {str(ambil(x, "id", "")): str(p) for x, _, p in simpul}

    anak = {}
    for tid, p in induk_dari.items():
        anak.setdefault(p, []).append(tid)

    def rantai(tid):
        """Id dari balasan tingkat 1 sampai balasan ini. Batas putar menjaga dari siklus."""
        jalur, kursor = [], tid
        while kursor and kursor != post_id and len(jalur) <= MAKS_KEDALAMAN + 2:
            jalur.append(kursor)
            kursor = induk_dari.get(kursor)
        return list(reversed(jalur))

    total_per_thread = {}
    for tid in induk_dari:
        akar = rantai(tid)[0]
        total_per_thread[akar] = total_per_thread.get(akar, 0) + 1

    baris, nomor = [], nomor_awal
    for x, level, induk_id in sorted(simpul, key=lambda s: (s[1], str(ambil(s[0], "id", "")))):
        tid = str(ambil(x, "id", ""))
        user = ambil(x, "user")
        utc = waktu_utc(x)
        wib, jam, hari = ke_wib(utc)
        teks = teks_tweet(x)

        root_id = rantai(tid)[0]
        root = by_id.get(root_id)
        root_user = ambil(root, "user") if root else None
        root_utc = waktu_utc(root) if root else None
        root_teks = teks_tweet(root) if root else ""

        induk = by_id.get(str(induk_id))
        induk_akun = akun(ambil(induk, "user")) if induk else post_akun

        nomor += 1
        umum = {kolom: "" for kolom in KOLOM_REPLY}
        umum.update({
            "tweet_id": post_id,
            "nama_akun": post_akun,
            "judul_postingan": judul,
            "isi_postingan": isi_post,
            "row_id": nomor,
            "thread_id": root_id,
            "reply_level": level - 1,          # 0 = komentar, sama seperti YouTube
            "direct_reply_count": len(anak.get(tid, [])),
            "thread_total_reply_count": max(0, total_per_thread.get(root_id, 1) - 1),
            "tweet_url": post_url,
            "tweet_published_date": post_utc.strftime("%Y-%m-%d") if post_utc else "",
            "tweet_view_count": ambil(t, "view_count", 0),
            "keyword_group": info["grup"],
            "query_category": info["query"],
        })

        if level == 1:
            # Balasan langsung ke post = "komentar".
            umum.update({
                "id_komentar": tid,
                "nama_akun_komentar": akun(user),
                "isi_komentar": potong(teks, 500),
                "waktu_komentar": wib,
                "waktu_komentar_utc": utc.strftime("%Y-%m-%dT%H:%M:%SZ") if utc else "",
                "like_komentar": ambil(x, "favorite_count", 0),
                "is_reply": False,
                "komentar_user_id": ambil(user, "id", ""),
                "is_creator_komentar": akun(user) == post_akun,
                "komentar_panjang_char": len(teks),
                "komentar_jumlah_kata": len(teks.split()),
                "jam_komentar_wib": jam,
                "hari_komentar_wib": hari,
                "delay_komentar_jam": selisih_jam(post_utc, utc),
                "parent_comment_id": "",
                "parent_author": "",
                "reply_path": tid,
                "reply_mention": "",
            })
        else:
            # Balasan ke balasan = "reply". Kolom komentar diisi akar thread-nya.
            root_wib, root_jam, root_hari = ke_wib(root_utc)
            umum.update({
                "id_komentar": root_id,
                "nama_akun_komentar": akun(root_user),
                "isi_komentar": potong(root_teks, 500),
                "waktu_komentar": root_wib,
                "waktu_komentar_utc": root_utc.strftime("%Y-%m-%dT%H:%M:%SZ") if root_utc else "",
                "like_komentar": ambil(root, "favorite_count", 0) if root else 0,
                "komentar_user_id": ambil(root_user, "id", ""),
                "is_creator_komentar": akun(root_user) == post_akun,
                "komentar_panjang_char": len(root_teks),
                "komentar_jumlah_kata": len(root_teks.split()),
                "jam_komentar_wib": root_jam,
                "hari_komentar_wib": root_hari,
                "delay_komentar_jam": selisih_jam(post_utc, root_utc),
                "is_reply": True,
                "akun_reply": akun(user),
                "isi_reply": potong(teks, 500),
                "waktu_reply": wib,
                "waktu_reply_utc": utc.strftime("%Y-%m-%dT%H:%M:%SZ") if utc else "",
                "reply_like_count": ambil(x, "favorite_count", 0),
                "reply_user_id": ambil(user, "id", ""),
                "reply_profile_url": f"https://x.com/{getattr(user, 'screen_name', '')}" if user else "",
                "is_creator_reply": akun(user) == post_akun,
                "reply_panjang_char": len(teks),
                "reply_jumlah_kata": len(teks.split()),
                "delay_reply_jam": selisih_jam(root_utc, utc),
                # induk sebenarnya, bukan selalu akar thread
                "parent_comment_id": str(induk_id),
                "parent_author": induk_akun,
                "reply_path": " > ".join(rantai(tid)),
                "reply_mention": daftar_mention(teks),
            })

        baris.append(umum)

    return baris, nomor


# ===== ALUR UTAMA =====

async def main():
    os.makedirs(CACHE, exist_ok=True)

    if not os.path.exists(FILE_COOKIE):
        sys.exit(
            f"cookies.json tidak ditemukan di {FILE_COOKIE}\n"
            'Isi: {"auth_token": "...", "ct0": "..."} dari browser yang sudah login x.com'
        )

    client = Client("id-ID", impersonate="chrome124")
    with open(FILE_COOKIE, encoding="utf-8") as f:
        client.set_cookies(json.load(f))

    if not await client.is_logged_in():
        sys.exit("Cookie sudah kedaluwarsa. Ekspor ulang auth_token dan ct0 dari browser.")

    print("=" * 60)
    print("TAHAP 1 - kumpulkan post")
    print("=" * 60)
    posts = await cari_post(client)
    if not posts:
        sys.exit("Tidak ada post yang terkumpul. Periksa cookie atau longgarkan min_replies.")

    print()
    print("=" * 60)
    print(f"TAHAP 2 - kumpulkan balasan dari {len(posts)} post")
    print("=" * 60)

    # hasil tiap post langsung ditulis ke jejak agar proses bisa dilanjutkan
    jejak = os.path.join(CACHE, "replies.jsonl")
    selesai, baris_posts, baris_reply, nomor, gagal = set(), [], [], 0, 0

    if os.path.exists(jejak):
        with open(jejak, encoding="utf-8") as f:
            for b in f:
                if not b.strip():
                    continue
                simpan = json.loads(b)
                selesai.add(simpan["tweet_id"])
                baris_posts.append(simpan["post"])
                baris_reply.extend(simpan["replies"])
        # Nomor baris dilanjutkan supaya row_id tetap unik lintas sesi.
        nomor = max((r["row_id"] for r in baris_reply), default=0)
        print(f"Melanjutkan: {len(selesai)} post sudah diproses, {len(baris_reply)} baris dimuat.")

    for i, (pid, info) in enumerate(posts.items(), 1):
        if pid in selesai:
            continue

        # post tanpa balasan tidak perlu TweetDetail; metadatanya tetap masuk CSV post
        if LEWATI_TANPA_BALASAN and int(ambil(info["tweet"], "reply_count", 0) or 0) == 0:
            simpul, rows = [], []
        else:
            simpul = await pohon_balasan(client, pid)
            if simpul is None:
                # tidak ditulis ke jejak agar dicoba lagi; mencatatnya 0 balasan memalsukan data
                gagal += 1
                print(f"[{i}/{len(posts)}] {pid} -> gagal diambil, ditunda", flush=True)
                continue
            rows, nomor = baris_balasan(info, simpul, nomor)

        komentar = sum(1 for r in rows if not r["is_reply"])
        reply = len(rows) - komentar
        satu_post = baris_post(info, {
            "komentar": komentar,
            "reply": reply,
            "kedalaman": max([s[1] for s in simpul], default=0),
            "status": "ok" if rows else "tanpa_komentar",
        })

        baris_reply.extend(rows)
        baris_posts.append(satu_post)

        with open(jejak, "a", encoding="utf-8") as f:
            f.write(json.dumps({"tweet_id": pid, "post": satu_post, "replies": rows},
                               ensure_ascii=False) + "\n")

        print(f"[{i}/{len(posts)}] {pid} -> {komentar} komentar, {reply} reply", flush=True)

        # Simpan berkala supaya hasil separuh jalan tetap bisa dipakai.
        if i % 10 == 0:
            tulis_csv(FILE_POSTS, baris_posts, KOLOM_POST)
            tulis_csv(FILE_REPLIES, baris_reply, KOLOM_REPLY)

    tulis_csv(FILE_POSTS, baris_posts, KOLOM_POST)
    tulis_csv(FILE_REPLIES, baris_reply, KOLOM_REPLY)

    print()
    print("=" * 60)
    print(f"Post    : {len(baris_posts):>6} baris -> {FILE_POSTS}")
    print(f"Balasan : {len(baris_reply):>6} baris -> {FILE_REPLIES}")
    print(f"  komentar (is_reply=False): {sum(1 for r in baris_reply if not r['is_reply'])}")
    print(f"  reply    (is_reply=True) : {sum(1 for r in baris_reply if r['is_reply'])}")
    print(f"Akun unik: {len({r['nama_akun_komentar'] for r in baris_reply if r['nama_akun_komentar']})}")
    if gagal:
        print(f"Tertunda: {gagal} post gagal diambil. Jalankan ulang skrip ini untuk "
              f"melanjutkan; post yang sudah selesai akan dilewati.")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
