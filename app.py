import difflib
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor

import streamlit as st

import rag

st.set_page_config(page_title="Asisten Dokumen", page_icon="✨", layout="centered")
st.markdown("""<style>
[data-testid="stAppDeployButton"], [data-testid="stStatusWidget"], #MainMenu, footer {visibility: hidden;}
.hero {text-align: center; margin: 14vh 0 2rem;}
.hero h1 {font-size: 2.2rem; margin-bottom: .3rem;}
.hero p {opacity: .65;}
[data-testid="stMain"]:has([data-testid="stSpinner"]) [data-testid="stButton"] {display: none;}
/* chat pengguna di kanan, chat AI di kiri */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
  flex-direction: row-reverse; width: fit-content; max-width: 80%; margin-left: auto;
  background: #e8f0fe; color: #111; border-radius: 18px 18px 4px 18px;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) p {color: #111;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
  width: fit-content; max-width: 90%; margin-right: auto; padding-right: 1.5rem;
  background: rgba(128,128,128,.1); border-radius: 18px 18px 18px 4px;}
[data-testid="stChatMessage"]:has([data-testid="stDataFrame"]) {width: 100%; max-width: 100%;}
</style>""", unsafe_allow_html=True)

TIPE = ["pdf", "docx", "xlsx", "txt"]
SARAN = ["Apa topik utama dokumen ini?", "Apa tujuan yang disebutkan?",
         "Metode apa yang digunakan?"]


# kata pengisi yang dibuang agar tersisa kata/nama yang dicari
PENGISI = set("""apakah ada adakah nama bernama di dalam dalm file fail berkas dokumen itu ini
tersebut yang cari carikan mencari tolong coba dong ya kah atau tidak kata tulisan tertulis
tertera terterah disitu situ sana saya""".split())
TANYA = set("""siapa apa berapa bagaimana bagaiman kenapa mengapa kapan dimana mana
sebutkan jelaskan ringkas""".split())


def parse_query(text):
    """Kembalikan kata kunci, atau None jika ini pertanyaan yang lebih cocok untuk AI."""
    words = re.findall(r"[\w'.-]+", text)
    words = [w.strip(".-'") for w in words]
    if any(w.casefold() in TANYA for w in words):
        return None
    return " ".join(w for w in words if w and w.casefold() not in PENGISI) or None


LOKASI = ["halaman", "bagian", "bab", "letak", "posisi", "dimana", "mana", "hal"]


def location_query(text):
    """Untuk pertanyaan 'di halaman/bagian berapa': kembalikan nama yang dicari, selain itu None."""
    words = [w.strip(".-'") for w in re.findall(r"[\w'.-]+", text)]
    def mirip(w, daftar):  # toleran salah ketik, misalnya 'halalamn'
        return bool(difflib.get_close_matches(w.casefold(), daftar, n=1, cutoff=0.8))
    if not any(mirip(w, LOKASI) for w in words):
        return None
    buang = PENGISI | TANYA | {"dan", "pada", "nomor", "ke", "muncul", "terdapat", "letaknya"}
    return " ".join(w for w in words if w and w.casefold() not in buang and not mirip(w, LOKASI))


def get_api_key() -> str:
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
    except FileNotFoundError:
        key = ""
    key = key or os.getenv("GEMINI_API_KEY", "")
    return "" if key == "isi-api-key-anda" else key


def reset():
    st.session_state.update(messages=[], sections=[], names=[], index=None, last="")


def say(content, **extra):
    st.session_state.messages.append({"role": "assistant", "content": content, **extra})


def add_documents(files):
    sections = []
    with st.status("Mempelajari dokumen...") as status:
        for f in files:
            st.write(f"Membaca {f.name}")
            try:
                found = rag.read_file(f.name, f.getvalue())
            except Exception as e:
                say(f"**{f.name}** gagal dibaca: {e}")
                continue
            if not found:
                say(f"**{f.name}** tidak berisi teks (mungkin hasil scan).")
                continue
            sections += found
            st.session_state.names.append(f.name)
        if sections:
            st.session_state.sections += sections
            st.session_state.index = None
            names = ", ".join(st.session_state.names)
            say(f"Saya sudah membaca **{names}**. Apa yang ingin Anda cari?")
        status.update(label="Selesai", state="complete")


def search(keyword, where=False):
    hits = rag.exact_search(st.session_state.sections, keyword)
    total = sum(h["Jumlah"] for h in hits)
    st.session_state.last = keyword
    text = (f"**{keyword}** ditemukan {total} kali." if hits
            else f"**{keyword}** tidak ditemukan.")
    if hits and where:
        places = dict.fromkeys(f"{h['Lokasi']} ({h['File']})" for h in hits)
        text += "\n\nLokasi:\n" + "\n".join(f"- {p}" for p in list(places)[:10])
        if any(h["File"].lower().endswith(".docx") for h in hits):
            text += "\n\nFile Word tidak menyimpan nomor halaman. Unggah versi PDF untuk mengetahuinya."
    say(text, table=hits)


def run_stoppable(work, label):
    """Jalankan di thread lain sambil terus memperbarui layar, agar bisa dihentikan."""
    pool = ThreadPoolExecutor(max_workers=1)
    future = pool.submit(work)
    pool.shutdown(wait=False)
    note = st.empty()
    with st.spinner(label):
        while not future.done():
            note.empty()  # memberi kesempatan tombol stop menghentikan proses
            time.sleep(0.2)
    return future.result()


def ask_ai(question):
    index, sections = st.session_state.index, st.session_state.sections

    def work():
        ready = index
        if ready is None:
            ready = rag.RagIndex(API_KEY)
            ready.add(rag.chunk(sections))
        return ready, ready.answer(question)

    st.session_state.index, result = run_stoppable(work, "Mencari jawaban...")
    return result


def reply(question, mode):
    if not st.session_state.sections:
        say("Lampirkan dokumen dulu lewat ikon di kotak chat, ya.")
        return
    place = location_query(question)
    if place == "":  # pertanyaan lanjutan: pakai nama yang terakhir dicari
        place = st.session_state.last
    if place and rag.exact_search(st.session_state.sections, place):
        search(place, where=True)
    elif mode == "Cari kata / nama" and (keyword := parse_query(question)):
        search(keyword)
    else:
        try:
            text, sources, seconds = ask_ai(question)
            say(text, sources=sources, seconds=seconds)
        except Exception as e:
            say(f"Gagal menghubungi Gemini: {e}")


if "messages" not in st.session_state:
    reset()

API_KEY = get_api_key()
if not API_KEY:
    st.error("API key belum dipasang. Isi GEMINI_API_KEY di file .streamlit/secrets.toml.")
    st.stop()

with st.sidebar:
    st.header("✨ Asisten Dokumen")
    st.button("➕ Percakapan baru", on_click=reset, use_container_width=True)
    mode = st.radio("Mode", ["Tanya AI", "Cari kata / nama"])
    if st.session_state.names:
        st.subheader("Dokumen")
        for name in st.session_state.names:
            st.caption(f"📄 {name}")
    st.divider()
    st.caption("Isi dokumen dikirim ke Google Gemini. Jangan unggah data rahasia.")

prompt = st.chat_input("Lampirkan dokumen atau ketik pertanyaan...",
                       accept_file="multiple", file_type=TIPE, submit_mode="stop")
files = prompt.files if prompt else []
question = prompt.text if prompt else st.session_state.pop("pending", "")
if files:
    add_documents(files)
if question:
    st.session_state.messages.append({"role": "user", "content": question})

if not st.session_state.messages:
    st.markdown('<div class="hero"><h1>Mau cari apa di dokumen Anda?</h1>'
                '<p>Lampirkan PDF, Word, Excel, atau TXT di kotak chat di bawah.</p></div>',
                unsafe_allow_html=True)

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("table"):
            st.dataframe(m["table"], hide_index=True, use_container_width=True,
                         column_order=["Lokasi", "Baris", "Jumlah", "File"])
        if m.get("sources"):
            st.caption(f"Latensi: {m['seconds']:.1f} detik")
            with st.expander("Lihat sumber"):
                for s in m["sources"]:
                    st.markdown(f"**{s['source']}, {s['location']}**")
                    st.text(s["text"])

if question:
    with st.chat_message("assistant"):
        if prompt:  # setelah tombol stop ditekan, ganti animasi dengan keterangan
            st.html("""<style>
            body:not(:has([data-testid="stChatInputStopButton"])) [data-testid="stSpinner"] {display: none;}
            body:not(:has([data-testid="stChatInputStopButton"]))
              [data-testid="stChatMessage"]:has([data-testid="stSpinner"])
              [data-testid="stChatMessageContent"]::after {content: "Jawaban dihentikan.";}
            </style>""")
        reply(question, mode)
    st.rerun()

asked = any(m["role"] == "user" for m in st.session_state.messages)
if st.session_state.sections and not asked and not question and mode == "Tanya AI":
    for q in SARAN:
        st.button(q, on_click=st.session_state.update, kwargs={"pending": q})