"""Tampilan (CSS) aplikasi."""
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

:root {
    --bg: #0B0D12;
    --side: #0E1016;
    --card: #12151C;
    --card-2: #171B24;
    --line: #232834;
    --ink: #E8EAF0;
    --muted: #8A91A5;
    --accent: #2DD4BF;
    --accent-ink: #04211D;
    --accent-soft: rgba(45, 212, 191, .12);
    --warn: #FBBF24;
    --warn-soft: rgba(251, 191, 36, .12);
}

html, body, [class*="css"], .stApp, button, input, textarea {
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
}
.stApp { background: var(--bg); color: var(--ink); }
.stApp p, .stApp li, .stApp label, .stApp span, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp div[data-testid="stMarkdownContainer"] { color: var(--ink); }
.stApp [data-testid="stCaptionContainer"], .stApp small { color: var(--muted); }
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stBottom"], [data-testid="stBottom"] > div { background: var(--bg); }
.block-container { padding-top: 2.2rem; padding-bottom: 7rem; max-width: 880px; }

/* Sidebar */
section[data-testid="stSidebar"] { background: var(--side); border-right: 1px solid var(--line); }
section[data-testid="stSidebar"] > div:first-child { padding-top: 1.2rem; }
.brand { padding: 0 6px; margin-bottom: 26px; }
.brand-name { font-weight: 700; font-size: 1.2rem; letter-spacing: -.02em; color: var(--ink); }
.brand-name i { font-style: normal; color: var(--accent); }
.brand-sub { font-size: .78rem; color: var(--muted) !important; margin-top: 3px; }
.side-label { padding: 0 6px; margin: 0 0 8px 0; font-size: .74rem; font-weight: 600; color: var(--muted) !important; }

/* Menu navigasi: radio disulap jadi daftar menu */
section[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] { gap: 4px; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label {
    width: 100%; padding: 10px 12px; border-radius: 10px; cursor: pointer;
    border: 1px solid transparent; transition: background .15s;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label > div:first-child { display: none; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label p { color: var(--muted); font-weight: 500; font-size: .95rem; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background: var(--card-2); }
section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover p { color: var(--ink); }
section[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
    background: var(--accent-soft); border-color: rgba(45, 212, 191, .25);
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p { color: var(--accent); font-weight: 600; }

/* Daftar dokumen & status di sidebar */
.side-doc {
    display: flex; align-items: center; gap: 8px; padding: 7px 8px; border-radius: 8px;
    font-size: .84rem; color: var(--ink);
}
.side-doc .ext { font-size: .64rem; font-weight: 700; color: var(--accent); background: var(--accent-soft); border-radius: 4px; padding: 2px 5px; }
.side-doc .nm { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--ink) !important; }
.side-empty { padding: 0 6px; font-size: .84rem; color: var(--muted) !important; }
.status {
    margin: 22px 6px 0 6px; padding: 12px; border: 1px solid var(--line); border-radius: 10px;
    background: var(--card); font-size: .8rem;
}
.status .row { display: flex; align-items: center; gap: 8px; font-weight: 600; color: var(--ink); }
.status .dot { width: 8px; height: 8px; border-radius: 50%; flex: none; }
.status .dot.ok { background: var(--accent); }
.status .dot.warn { background: var(--warn); }
.status .sub { margin-top: 4px; color: var(--muted) !important; word-break: break-all; }

/* Judul halaman */
.page-title { font-size: 1.6rem; font-weight: 700; letter-spacing: -.02em; margin: 0 0 4px 0; color: var(--ink); }
.page-desc { color: var(--muted) !important; margin: 0 0 24px 0; font-size: .95rem; }

/* Kondisi kosong di Chat */
.hero { padding: 54px 0 22px 0; }
.hero h2 { font-size: 2rem; font-weight: 700; letter-spacing: -.03em; line-height: 1.15; margin: 0 0 10px 0; color: var(--ink); }
.hero p { color: var(--muted) !important; margin: 0; font-size: 1rem; }
.hero b { color: var(--ink); font-weight: 600; }

/* Kartu dokumen */
.doc-card {
    display: flex; align-items: center; gap: 14px;
    background: var(--card); border: 1px solid var(--line);
    border-radius: 12px; padding: 14px 16px; margin-bottom: 10px;
}
.doc-ext {
    min-width: 44px; height: 36px; border-radius: 8px; padding: 0 8px;
    background: var(--accent-soft); color: var(--accent);
    display: flex; align-items: center; justify-content: center;
    font-size: .72rem; font-weight: 700; letter-spacing: .04em;
}
.doc-name { font-weight: 600; color: var(--ink); word-break: break-all; }
.doc-meta { font-size: .8rem; color: var(--muted) !important; }
.doc-badge { margin-left: auto; font-size: .78rem; font-weight: 600; color: var(--muted) !important; white-space: nowrap; }

/* Pesan chat: jawaban polos, pertanyaan dalam kotak halus */
[data-testid="stChatMessage"] {
    background: transparent; border: none; padding: 10px 0; margin-bottom: 6px;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background: var(--card); border: 1px solid var(--line);
    border-radius: 14px; padding: 12px 16px;
}
[data-testid="stChatMessage"] p { line-height: 1.7; color: var(--ink); }
[data-testid="stChatMessageAvatarAssistant"] { background: var(--accent) !important; color: var(--accent-ink) !important; }
[data-testid="stChatMessageAvatarUser"] { background: var(--card-2) !important; color: var(--ink) !important; }

/* Kolom input */
[data-testid="stChatInput"] {
    background: var(--card); border: 1px solid var(--line); border-radius: 16px;
}
[data-testid="stChatInput"]:focus-within { border-color: var(--accent); }
[data-testid="stChatInput"] textarea { color: var(--ink); background: transparent; }
[data-testid="stChatInput"] textarea::placeholder { color: var(--muted); }

/* Tombol */
.stButton > button, .stDownloadButton > button {
    border-radius: 10px; font-weight: 600;
    background: var(--card); color: var(--ink); border: 1px solid var(--line);
}
.stButton > button:hover, .stDownloadButton > button:hover {
    border-color: var(--accent); color: var(--accent); background: var(--card);
}
.stButton > button[kind="primary"] { background: var(--accent); color: var(--accent-ink); border: none; }
.stButton > button[kind="primary"]:hover { color: var(--accent-ink); background: var(--accent); filter: brightness(1.08); }
.stButton > button p { color: inherit; }
.stButton > button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

/* Sumber jawaban */
.src { background: var(--card-2); border: 1px solid var(--line); border-radius: 10px; padding: 12px 14px; margin-bottom: 10px; }
.src-head { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; font-size: .84rem; font-weight: 600; color: var(--ink); }
.src-no { background: var(--accent-soft); color: var(--accent); border-radius: 6px; padding: 1px 8px; font-weight: 700; }
.src-score { margin-left: auto; color: var(--muted) !important; font-weight: 500; }
.bar { height: 4px; background: var(--line); border-radius: 99px; overflow: hidden; margin-bottom: 10px; }
.bar > span { display: block; height: 100%; background: var(--accent); border-radius: 99px; }
.src p { margin: 0; font-size: .85rem; color: var(--muted) !important; line-height: 1.6; }

/* Expander, metrik, uploader */
[data-testid="stExpander"] { background: var(--card); border: 1px solid var(--line); border-radius: 12px; }
[data-testid="stExpander"] summary p { color: var(--ink); font-weight: 600; }
[data-testid="stMetric"] { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 14px 18px; }
[data-testid="stMetricValue"] { color: var(--ink); font-weight: 700; }
[data-testid="stMetricLabel"] p { color: var(--muted); }
[data-testid="stFileUploaderDropzone"] { background: var(--card); border: 1.5px dashed #343B4D; border-radius: 14px; }
[data-testid="stFileUploaderDropzone"] * { color: var(--ink); }
[data-testid="stFileUploaderDropzone"] small { color: var(--muted); }
[data-baseweb="select"] > div { background: var(--card); border-color: var(--line); }

@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
</style>
"""
