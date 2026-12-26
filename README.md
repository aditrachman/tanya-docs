# Tanya Dokumen

Aplikasi tanya-jawab isi dokumen (PDF, DOCX, TXT) berbasis NLP dengan pendekatan RAG:
chunking, embedding (SentenceTransformer), pencarian kemiripan, lalu jawaban dari LLM (Groq).

## Menjalankan lokal (Windows)

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Set-Content .env "GROQ_API_KEY=isi_kunci_di_sini"
streamlit run app.py
```

## Menjalankan lokal (Linux)

Contoh untuk Ubuntu/Debian, jalankan dari folder proyek:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip tesseract-ocr tesseract-ocr-ind
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # lalu isi GROQ_API_KEY
streamlit run app.py
```

Buka http://localhost:8501 di browser. Paket `tesseract-ocr` hanya diperlukan untuk OCR.

Tanpa `GROQ_API_KEY`, aplikasi tetap jalan dalam mode ekstraktif (tanpa LLM).
OCR untuk PDF gambar butuh Tesseract (opsional).

Di Windows, pasang Tesseract lewat installer (sertakan bahasa Indonesia), lalu tambahkan foldernya ke PATH.

## Struktur folder

```
app.py                 antarmuka, ekstraksi, retrieval, jawaban
database.py            riwayat (SQLite)
gaya.py                CSS
.streamlit/config.toml tema
requirements.txt       dependensi Python
packages.txt           dependensi sistem (deploy)
.env.example           contoh konfigurasi
```

## Konfigurasi model

| Bagian | Nilai |
|---|---|
| Embedding | paraphrase-multilingual-MiniLM-L12-v2 (pretrained, tanpa fine-tuning) |
| LLM | openai/gpt-oss-120b via Groq (ganti dengan `GROQ_MODEL`) |
| Chunk / overlap | 200 / 40 kata |
| Top-K | 4 |
| Skor minimum | 0.15 |

## Privasi dan keterbatasan

- Jika LLM aktif, pertanyaan dan potongan dokumen dikirim ke Groq. Jangan unggah dokumen rahasia.
- Riwayat disimpan di `riwayat.db` tanpa login. Pada server bersama, semua pengguna bisa melihat dan menghapusnya.
- Jawaban bisa salah atau tidak lengkap, jadi periksa sumbernya.
- Hanya 4 potongan teratas yang dibaca, sehingga ringkasan dokumen panjang tidak mencakup semuanya.
- Akurasi OCR bergantung pada kualitas gambar.
- Batas: file 10 MB, pertanyaan 500 karakter.
