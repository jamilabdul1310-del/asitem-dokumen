# Asisten Dokumen (Chatbot RAG)

Aplikasi percakapan untuk bertanya dan mencari di dalam dokumen PDF, DOCX, XLSX, atau TXT.
Demo: https://asistendokumen.streamlit.app

## Fitur
- **Tanya AI**: jawaban berdasarkan isi dokumen, disertai sumber dan latensi.
- **Cari kata / nama**: pencarian persis untuk menemukan dan menghitung nama atau NIM.
- Pertanyaan lokasi ("halaman berapa ...") dijawab lewat pencarian persis.
- Tombol stop untuk menghentikan proses jawaban.

## Menjalankan di komputer
```
git clone https://github.com/jamilabdul1310-del/asitem-dokumen.git
cd asitem-dokumen
pip install -r requirements.txt
```
Buat file `.streamlit/secrets.toml` berisi `GEMINI_API_KEY = "kunci-anda"`
(kunci dari https://aistudio.google.com/apikey), lalu:
```
streamlit run app.py
```

## Struktur
- `app.py`: antarmuka Streamlit
- `rag.py`: pembacaan dokumen, chunking, pencarian, dan RAG
- `data/contoh_fiktif.txt`: data contoh fiktif

## Konfigurasi
| Komponen | Nilai |
|---|---|
| LLM | gemini-3.5-flash-lite (temperature 0.2) |
| Embedding | gemini-embedding-001 |
| Vector DB | ChromaDB di memori (cosine, top-k 4) |
| Chunk | 1000 karakter, overlap 150 |

## Batasan dan privasi
- Belum ada OCR, sehingga PDF hasil pindai tidak terbaca.
- File Word tidak memiliki nomor halaman.
- AI hanya membaca potongan paling relevan; untuk daftar lengkap pakai pencarian.
- Isi dokumen dikirim ke Google Gemini. Jangan unggah data pribadi atau rahasia.
