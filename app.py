import os
import re
import html
import time
from datetime import datetime

import numpy as np
import streamlit as st
from pypdf import PdfReader
from docx import Document
from sentence_transformers import SentenceTransformer

from database import simpan_riwayat, baca_riwayat, hapus_riwayat
from gaya import CSS

# ---------------- Kunci API dari file .env (tidak ikut ke git) ----------------
def muat_env(path=".env"):
    """Baca baris KEY=VALUE dari .env ke environment. Variabel yang sudah diset di terminal tetap diutamakan."""
    if not os.path.exists(path):
        return
    for baris in open(path, encoding="utf-8"):
        baris = baris.strip()
        if baris and not baris.startswith("#") and "=" in baris:
            k, v = baris.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


muat_env()

# ---------------- Konfigurasi ----------------
EMBED_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"
CHUNK_WORDS = 200
OVERLAP = 40
TOP_K = 4
MIN_SCORE = 0.15  # di bawah ini dianggap "tidak ditemukan"
# Nama model Groq bisa berubah; ganti lewat variabel lingkungan GROQ_MODEL
LLM_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
TIDAK_DITEMUKAN = "Tidak ditemukan di dokumen."
MAKS_MB = 10       # batas ukuran file
MAKS_KARAKTER = 500  # batas panjang pertanyaan
LOG_WAKTU = "log_waktu.csv"
OCR_MIN_WORDS = 25  # halaman PDF dengan teks lebih sedikit dari ini dianggap gambar -> di-OCR
OCR_SCALE = 2.0     # resolusi render halaman untuk OCR (lebih besar = lebih akurat, lebih lambat)

SARAN_PERTANYAAN = [
    "Apa isi utama dokumen ini?",
    "Sebutkan poin-poin penting dokumen ini.",
    "Apa kesimpulan atau rekomendasinya?",
]

st.set_page_config(page_title="Tanya Dokumen", page_icon="💬", layout="wide")

# ---------------- Tampilan (CSS) ----------------
st.markdown(CSS, unsafe_allow_html=True)


# ---------------- Model embedding ----------------
@st.cache_resource(show_spinner="Memuat model embedding...")
def load_embedder():
    return SentenceTransformer(EMBED_MODEL)


# ---------------- Ekstraksi & chunking ----------------
def ocr_halaman_pdf(data_pdf, nomor_halaman):
    """OCR satu halaman PDF (nomor mulai 0) memakai Tesseract. Return teks."""
    import pypdfium2 as pdfium
    import pytesseract

    pdf = pdfium.PdfDocument(data_pdf)
    gambar = pdf[nomor_halaman].render(scale=OCR_SCALE).to_pil().convert("RGB")
    try:
        return pytesseract.image_to_string(gambar, lang="ind+eng")
    except pytesseract.TesseractError:
        # paket bahasa Indonesia belum terpasang -> pakai Inggris saja
        return pytesseract.image_to_string(gambar, lang="eng")


def teks_tabel(tabel):
    """Ubah tabel jadi kalimat per baris: 'Kolom1: isi; Kolom2: isi.'"""
    def sel_unik(row):
        hasil, terlihat = [], set()
        for c in row.cells:  # sel gabungan muncul berulang, ambil sekali
            if id(c._tc) in terlihat:
                continue
            terlihat.add(id(c._tc))
            hasil.append(" ".join(c.text.split()))
        return hasil

    baris = [sel_unik(r) for r in tabel.rows]
    if not baris:
        return ""
    header = baris[0]
    out = []
    for r in baris[1:] if len(baris) > 1 else baris:
        pasangan = [
            f"{header[i]}: {v}" if i < len(header) and header[i] and len(baris) > 1 else v
            for i, v in enumerate(r)
            if v
        ]
        if pasangan:
            out.append("; ".join(pasangan).rstrip(".") + ".")
    return "\n".join(out)


def ekstrak_docx(file):
    """Baca DOCX lengkap (paragraf DAN tabel, sesuai urutan). Return list (bagian, teks).
    DOCX tidak punya nomor halaman, jadi lokasi dicatat sebagai judul bagian terdekat."""
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    doc = Document(file)
    bagian, judul, buf = [], "Awal dokumen", []

    def tutup():
        if buf:
            bagian.append((judul, "\n".join(buf)))

    for el in doc.element.body.iterchildren():
        if el.tag.endswith("}p"):
            p = Paragraph(el, doc)
            teks = p.text.strip()
            if not teks:
                continue
            runs = [r for r in p.runs if r.text.strip()]
            tebal = bool(runs) and all(r.bold for r in runs) and len(teks) <= 90
            if tebal or (p.style.name or "").lower().startswith(("heading", "title")):
                tutup()
                judul, buf = teks[:80], []
            else:
                buf.append(teks)
        elif el.tag.endswith("}tbl"):
            t = teks_tabel(Table(el, doc))
            if t:
                buf.append(t)
    tutup()
    return bagian or [("Awal dokumen", "")]


def kapital(t):
    return t[:1].upper() + t[1:]


def lokasi(h):
    """Angka -> 'hal. 3'; teks -> nama bagian dokumen."""
    h = str(h)
    return f"hal. {h}" if re.fullmatch(r"\d+(-\d+)?", h) else f"bagian “{h}”"


def ekstrak_teks(file, ocr=True):
    """Return list of (halaman, teks). Halaman PDF yang hampir tanpa teks di-OCR."""
    nama = file.name.lower()
    if nama.endswith(".pdf"):
        file.seek(0)
        data = file.read()
        file.seek(0)
        reader = PdfReader(file)
        hasil = []
        butuh_ocr = []
        for i, p in enumerate(reader.pages):
            t = p.extract_text() or ""
            hasil.append([i + 1, t])
            if len(t.split()) < OCR_MIN_WORDS:
                butuh_ocr.append(i)
        if ocr and butuh_ocr:
            try:
                bar = st.progress(0.0, text=f"OCR {len(butuh_ocr)} halaman berbasis gambar...")
                for n, i in enumerate(butuh_ocr, 1):
                    teks_ocr = ocr_halaman_pdf(data, i)
                    hasil[i][1] = (hasil[i][1] + "\n" + teks_ocr).strip()
                    bar.progress(n / len(butuh_ocr), text=f"OCR halaman {i + 1} ({n}/{len(butuh_ocr)})")
                bar.empty()
            except ImportError:
                st.warning(
                    "Dokumen ini berisi halaman gambar, tapi OCR belum terpasang. "
                    "Jalankan: pip install pytesseract pypdfium2"
                )
            except Exception as e:
                if type(e).__name__ == "TesseractNotFoundError":
                    st.warning(
                        "Program Tesseract belum terpasang. Jalankan: "
                        "sudo apt install tesseract-ocr tesseract-ocr-ind"
                    )
                else:
                    st.warning(f"OCR gagal ({type(e).__name__}: {e}).")
        return [(h, t) for h, t in hasil]
    if nama.endswith(".docx"):
        return ekstrak_docx(file)
    return [(1, file.read().decode("utf-8", errors="ignore"))]


def buat_chunk(halaman_teks):
    """PDF: teks seluruh dokumen digabung lintas halaman (slide yang teksnya sedikit tetap
    terbaca), nomor halaman dilacak per kata. DOCX: dipotong per bagian agar label akurat."""
    kata = []  # list of (kata, lokasi)
    for lok, teks in halaman_teks:
        kata.extend((k, lok) for k in teks.split())
    if not kata:
        return []
    per_bagian = any(isinstance(lok, str) for _, lok in kata)

    if per_bagian:  # kelompokkan kata yang berurutan dengan lokasi sama
        kelompok, sekarang = [], [kata[0]]
        for item in kata[1:]:
            if item[1] == sekarang[-1][1]:
                sekarang.append(item)
            else:
                kelompok.append(sekarang)
                sekarang = [item]
        kelompok.append(sekarang)
    else:
        kelompok = [kata]

    chunks = []
    langkah = CHUNK_WORDS - OVERLAP
    for grup in kelompok:
        for mulai in range(0, len(grup), langkah):
            bagian = grup[mulai : mulai + CHUNK_WORDS]
            if len(bagian) < 3:
                continue
            h1, h2 = bagian[0][1], bagian[-1][1]
            label = str(h1) if (h1 == h2 or per_bagian) else f"{h1}-{h2}"
            chunks.append({"halaman": label, "teks": " ".join(k for k, _ in bagian)})
            if mulai + CHUNK_WORDS >= len(grup):
                break
    return chunks


def indeks_dokumen(file):
    chunks = buat_chunk(ekstrak_teks(file))
    if not chunks:
        return None
    emb = load_embedder().encode(
        [c["teks"] for c in chunks], normalize_embeddings=True, show_progress_bar=False
    )
    return {"chunks": chunks, "emb": np.array(emb)}


def diagnosa(file):
    """Cari tahu kenapa dokumen tidak terbaca, supaya pesan errornya spesifik."""
    try:
        file.seek(0)
        hal = ekstrak_teks(file, ocr=False)
    except Exception as e:
        return f"file tidak bisa dibuka ({type(e).__name__}). Mungkin terkunci password atau rusak."
    jml_kata = sum(len(t.split()) for _, t in hal)
    if jml_kata == 0:
        return (f"{len(hal)} halaman terbuka tapi tidak ada teks sama sekali. Isinya kemungkinan gambar "
                "(hasil scan, atau slide yang diekspor sebagai gambar). Perlu OCR.")
    return f"hanya {jml_kata} kata terbaca dari {len(hal)} halaman, terlalu sedikit untuk diindeks."


# ---------------- Retrieval & jawaban ----------------
def cari(pertanyaan, indeks):
    q = load_embedder().encode([pertanyaan], normalize_embeddings=True)[0]
    skor = indeks["emb"] @ q
    urut = np.argsort(-skor)[:TOP_K]
    return [(indeks["chunks"][i], float(skor[i])) for i in urut]


def jawab_llm(pertanyaan, hasil):
    from groq import Groq

    konteks = "\n\n".join(
        f"[{n + 1}] ({lokasi(c['halaman'])}) {c['teks']}" for n, (c, _) in enumerate(hasil)
    )
    system = (
        "Kamu asisten tanya-jawab dokumen. Jawab HANYA berdasarkan konteks yang diberikan, "
        "dalam bahasa Indonesia. Langsung ke inti: maksimal 3 kalimat, tanpa pembuka, "
        "tanpa pengulangan pertanyaan, tanpa penutup. Untuk daftar, tulis poin singkat (maksimal 5). "
        "Tambahkan nomor sumber seperti [1] di akhir kalimat yang relevan. "
        f"Jika jawabannya tidak ada di konteks, jawab persis: '{TIDAK_DITEMUKAN}'"
    )
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    resp = client.chat.completions.create(
        model=LLM_MODEL,
        temperature=0.2,
        max_tokens=800,  # model gpt-oss berpikir dulu; ruang ekstra agar jawaban tidak terpotong
        extra_body={"reasoning_effort": "low"},
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": f"Konteks:\n{konteks}\n\nPertanyaan: {pertanyaan}"},
        ],
    )
    teks = (resp.choices[0].message.content or "").strip()
    if not teks:
        raise ValueError("model mengembalikan jawaban kosong")
    return teks


def jawab(pertanyaan, indeks):
    hasil = cari(pertanyaan, indeks)
    skor_terbaik = hasil[0][1]
    if skor_terbaik < MIN_SCORE:
        return TIDAK_DITEMUKAN, hasil, skor_terbaik
    if os.getenv("GROQ_API_KEY"):
        try:
            return jawab_llm(pertanyaan, hasil), hasil, skor_terbaik
        except Exception as e:
            st.warning(f"LLM gagal ({e}). Menampilkan jawaban ekstraktif.")
    return jawab_ekstraktif(pertanyaan, hasil), hasil, skor_terbaik


def jawab_ekstraktif(pertanyaan, hasil):
    """Tanpa LLM: ambil 1-3 kalimat yang paling mirip dengan pertanyaan."""
    kalimat = []  # (kalimat, lokasi)
    for c, _ in hasil[:2]:
        for k in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9"“(])|\n', c["teks"]):
            if len(k.split()) >= 4:
                kalimat.append((k.strip(), c["halaman"]))
    if not kalimat:
        c = hasil[0][0]
        return f"{c['teks'][:300]}...\n\n*{kapital(lokasi(c['halaman']))}*"
    emb = load_embedder().encode([k for k, _ in kalimat], normalize_embeddings=True, show_progress_bar=False)
    q = load_embedder().encode([pertanyaan], normalize_embeddings=True)[0]
    skor = np.array(emb) @ q
    terbaik = skor.max()
    pilih = [i for i in np.argsort(-skor)[:3] if skor[i] >= terbaik * 0.6]
    pilih.sort()  # urutan asli dokumen
    isi = "\n".join(f"- {kalimat[i][0]}" for i in pilih)
    return f"{isi}\n\n*{kapital(lokasi(kalimat[pilih[0]][1]))}*"


def catat_waktu(durasi):
    baru = not os.path.exists(LOG_WAKTU)
    with open(LOG_WAKTU, "a", encoding="utf-8") as f:
        if baru:
            f.write("waktu,durasi_detik,mode\n")
        mode = "llm" if os.getenv("GROQ_API_KEY") else "ekstraktif"
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S},{durasi:.2f},{mode}\n")


# ---------------- Komponen tampilan ----------------
def judul_halaman(judul, deskripsi):
    st.markdown(
        f'<div class="page-title">{html.escape(judul)}</div>'
        f'<div class="page-desc">{html.escape(deskripsi)}</div>',
        unsafe_allow_html=True,
    )


def tampil_sumber(sumber):
    with st.expander(f"Lihat sumber ({len(sumber)})"):
        for n, (c, s) in enumerate(sumber, 1):
            pct = max(0, min(100, int(s * 100)))
            cuplikan = html.escape(c["teks"][:380]) + ("..." if len(c["teks"]) > 380 else "")
            st.markdown(
                f"""<div class="src">
                <div class="src-head"><span class="src-no">[{n}]</span>
                <span>{html.escape(kapital(lokasi(c['halaman'])))}</span>
                <span class="src-score">kemiripan {pct}%</span></div>
                <div class="bar"><span style="width:{pct}%"></span></div>
                <p>{cuplikan}</p></div>""",
                unsafe_allow_html=True,
            )


def kartu_dokumen(nama, jumlah):
    ext = html.escape(nama.rsplit(".", 1)[-1].upper()) if "." in nama else "DOC"
    st.markdown(
        f"""<div class="doc-card">
        <div class="doc-ext">{ext}</div>
        <div><div class="doc-name">{html.escape(nama)}</div>
        <div class="doc-meta">Siap ditanya</div></div>
        <div class="doc-badge">{jumlah} potongan</div></div>""",
        unsafe_allow_html=True,
    )


# ---------------- State ----------------
if "docs" not in st.session_state:
    st.session_state.docs = {}  # nama -> indeks
if "pesan" not in st.session_state:
    st.session_state.pesan = []  # riwayat chat sesi ini
if "pending" not in st.session_state:
    st.session_state.pending = None  # pertanyaan dari tombol saran

# ---------------- Sidebar ----------------
with st.sidebar:
    st.markdown(
        """<div class="brand"><div class="brand-name">Tanya<i>Dokumen</i></div>
        <div class="brand-sub">Asisten untuk dokumenmu</div></div>
        <div class="side-label">Menu</div>""",
        unsafe_allow_html=True,
    )
    halaman = st.radio(
        "Menu",
        ["Upload Dokumen", "Chat", "Riwayat"],
        label_visibility="collapsed",
    )

    st.markdown('<div class="side-label" style="margin-top:26px">Dokumen aktif</div>', unsafe_allow_html=True)
    if st.session_state.docs:
        for n in st.session_state.docs:
            ext = html.escape(n.rsplit(".", 1)[-1].upper()) if "." in n else "DOC"
            st.markdown(
                f'<div class="side-doc"><span class="ext">{ext}</span><span class="nm">{html.escape(n)}</span></div>',
                unsafe_allow_html=True,
            )
    else:
        st.markdown('<div class="side-empty">Belum ada dokumen.</div>', unsafe_allow_html=True)

    if os.getenv("GROQ_API_KEY"):
        st.markdown(
            f'<div class="status"><div class="row"><span class="dot ok"></span>AI aktif</div>'
            f'<div class="sub">{html.escape(LLM_MODEL)}</div></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="status"><div class="row"><span class="dot warn"></span>Mode ekstraktif</div>'
            '<div class="sub">Isi GROQ_API_KEY untuk jawaban AI.</div></div>',
            unsafe_allow_html=True,
        )

# ---------------- Halaman 1: Upload ----------------
if halaman == "Upload Dokumen":
    judul_halaman(
        "Upload dokumen",
        "Unggah PDF, DOCX, atau TXT. Setelah diproses, kamu bisa bertanya di menu Chat.",
    )
    files = st.file_uploader(
        "Pilih dokumen",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )
    if files and st.button("Proses dokumen", type="primary"):
        for f in files:
            if f.size > MAKS_MB * 1024 * 1024:
                st.error(f"{f.name}: ukuran melebihi {MAKS_MB} MB.")
                continue
            with st.spinner(f"Membaca {f.name}..."):
                try:
                    idx = indeks_dokumen(f)
                except Exception as e:
                    st.error(f"{f.name}: gagal dibaca ({type(e).__name__}: {e}).")
                    continue
            if idx is None:
                st.error(f"{f.name}: {diagnosa(f)}")
            else:
                st.session_state.docs[f.name] = idx
                st.success(f"{f.name} siap ditanya.")

    if st.session_state.docs:
        st.markdown("&nbsp;", unsafe_allow_html=True)
        st.subheader("Dokumen terindeks")
        for n, d in st.session_state.docs.items():
            kartu_dokumen(n, len(d["chunks"]))

# ---------------- Halaman 2: Chat ----------------
elif halaman == "Chat":
    if not st.session_state.docs:
        judul_halaman("Chat", "Tanyakan apa saja tentang isi dokumenmu.")
        st.info("Belum ada dokumen. Upload dan proses dokumen di menu Upload Dokumen.")
    else:
        top1, top2 = st.columns([3, 1])
        with top1:
            judul_halaman("Chat", "Jawaban diambil dari isi dokumen yang kamu pilih.")
        with top2:
            daftar = list(st.session_state.docs.keys())
            sebelumnya = st.session_state.get("doc_aktif")
            posisi = daftar.index(sebelumnya) if sebelumnya in daftar else 0
            nama_doc = st.selectbox("Dokumen", daftar, index=posisi)
        if st.session_state.get("doc_aktif") != nama_doc:
            st.session_state.doc_aktif = nama_doc
            st.session_state.pesan = []  # ganti dokumen = chat baru

        for p in st.session_state.pesan:
            with st.chat_message(p["role"]):
                st.markdown(p["isi"])
                if p.get("sumber"):
                    tampil_sumber(p["sumber"])

        # Kondisi kosong: sapaan + saran pertanyaan
        slot = st.empty()
        if not st.session_state.pesan:
            with slot.container():
                st.markdown(
                    f"""<div class="hero">
                    <h2>Mau tahu apa dari dokumen ini?</h2>
                    <p>Aku akan menjawab berdasarkan isi <b>{html.escape(nama_doc)}</b> lengkap dengan sumbernya.</p></div>""",
                    unsafe_allow_html=True,
                )
                cols = st.columns(len(SARAN_PERTANYAAN))
                for i, saran in enumerate(SARAN_PERTANYAAN):
                    if cols[i].button(saran, key=f"saran_{i}", use_container_width=True):
                        st.session_state.pending = saran
                        st.rerun()

        pertanyaan = st.chat_input("Tulis pertanyaan tentang dokumen...", max_chars=MAKS_KARAKTER)
        if not pertanyaan and st.session_state.pending:
            pertanyaan = st.session_state.pending
        st.session_state.pending = None

        if pertanyaan and not pertanyaan.strip():
            st.warning("Pertanyaan tidak boleh kosong.")
            pertanyaan = None

        if pertanyaan:
            slot.empty()
            st.session_state.pesan.append({"role": "user", "isi": pertanyaan})
            with st.chat_message("user"):
                st.markdown(pertanyaan)

            with st.chat_message("assistant"):
                mulai = time.perf_counter()
                try:
                    with st.spinner("Membaca dokumen..."):
                        teks, hasil, skor = jawab(pertanyaan, st.session_state.docs[nama_doc])
                except Exception as e:
                    st.error(f"Gagal memproses pertanyaan ({type(e).__name__}: {e}).")
                    st.stop()
                durasi = time.perf_counter() - mulai
                st.markdown(teks)
                st.caption(f"Waktu respons: {durasi:.2f} detik")
                tampil_sumber(hasil)
                catat_waktu(durasi)

            st.session_state.pesan.append({"role": "assistant", "isi": teks, "sumber": hasil})
            ringkas_sumber = "; ".join(f"{lokasi(c['halaman'])} ({s:.2f})" for c, s in hasil)
            simpan_riwayat(nama_doc, pertanyaan, teks, ringkas_sumber, skor)

        if st.session_state.pesan and st.button("Mulai chat baru"):
            st.session_state.pesan = []
            st.rerun()

# ---------------- Halaman 3: Riwayat ----------------
else:
    judul_halaman("Riwayat", "Semua pertanyaan yang pernah kamu ajukan, tersimpan permanen.")
    df = baca_riwayat()
    if df.empty:
        st.info("Belum ada riwayat. Pertanyaan yang kamu ajukan di Chat akan muncul di sini.")
    else:
        c1, c2 = st.columns(2)
        c1.metric("Total pertanyaan", len(df))
        c2.metric("Tidak ditemukan", int((df["jawaban"] == TIDAK_DITEMUKAN).sum()))
        st.markdown("&nbsp;", unsafe_allow_html=True)
        st.dataframe(df, width="stretch")
        b1, b2, _ = st.columns([1, 1, 3])
        b1.download_button("Unduh CSV", df.to_csv(index=False), "riwayat.csv", "text/csv")
        if b2.button("Hapus semua riwayat"):
            hapus_riwayat()
            st.rerun()
