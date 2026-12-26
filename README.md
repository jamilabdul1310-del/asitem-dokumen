# Chatbot Dokumen (RAG)

Unggah PDF, Word, Excel, atau TXT, lalu:
- **Tanya Jawab**: jawaban AI berdasarkan isi dokumen, disertai sumber dan latensi.
- **Cari Kata / Nama**: pencarian persis untuk menemukan dan menghitung nama atau NIM.

## Menjalankan di laptop
1. Pasang Python 3.10 atau lebih baru.
2. `pip install -r requirements.txt`
3. Buat API key di https://aistudio.google.com/apikey
4. Salin `.streamlit/secrets.toml.example` menjadi `.streamlit/secrets.toml`, isi API key.
5. `streamlit run app.py`

## Unggah ke Streamlit Community Cloud
1. Unggah folder ini ke repositori GitHub.
2. Di https://share.streamlit.io buat aplikasi baru, pilih `app.py`.
3. Isi `GEMINI_API_KEY` pada menu Secrets.

Jika API key dipasang di Secrets, semua pengunjung demo memakai kuota Anda.

## Konfigurasi (`rag.py`)
Model `gemini-3.8-flash`, embedding `gemini-embedding-001`, chunk 1000 karakter,
overlap 150, top-k 4, temperature 0.2, ChromaDB di memori.

## Batasan
- PDF hasil scan tidak terbaca (belum ada OCR).
- Tanya jawab hanya melihat potongan paling relevan. Untuk daftar lengkap, pakai pencarian.
- Pencarian mencocokkan per baris; nama yang terpotong ke dua baris bisa terlewat.
