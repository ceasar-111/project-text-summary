import html
import io
import traceback

import streamlit as st

from summarizer_astar import Problem, astar, split_sentences

st.set_page_config(page_title="Tóm tắt văn bản", page_icon="📝", layout="wide")

st.markdown("""
<style>
.stApp {background: #f5f7fa;}
.block-container {padding-top: 2.5rem; max-width: 1150px;}
[data-testid="stHeader"], [data-testid="stToolbar"], footer {display: none;}
h1 {color: #0b2545 !important; font-size: 1.9rem !important; padding: 0 0 .8rem 0 !important;}
h3 {color: #0b2545 !important; font-size: 1.1rem !important; padding: 0 0 .5rem 0 !important;}

.stTextArea textarea {background: #ffffff; color: #111111; caret-color: #111111;
                      font-size: 1rem; line-height: 1.7;}
.stTextArea textarea::placeholder {color: #6b7280;}
.stTextArea [data-testid="InputInstructions"] {display: none;}
[data-testid="stFileUploaderDropzone"] {background: #ffffff; border: 1px dashed #9aa8bc;}
[data-testid="stFileUploaderDropzoneInstructions"] {display: none;}
[data-testid="stFileUploaderDropzone"] > span button {background: #ffffff; color: #111111;}
[data-testid="stFileUploaderDropzone"] button {color: #7b8290;}
.stTextArea [data-baseweb="textarea"], .stTextArea div:has(> textarea) {border-color: #d5dce6;}

.stNumberInput label p {color: #0b2545;}
.stNumberInput input, .stNumberInput button {background: #ffffff; color: #111111;}
.stNumberInput [data-testid="stNumberInputContainer"] {border-color: #d5dce6; background: #ffffff;}

.stButton > button {background: #0b3d91; color: #ffffff; border: none;
                    font-weight: 600; padding: .6rem 1rem;}
.stButton > button:hover, .stButton > button:focus {background: #082c6b; color: #ffffff;}

.box {background: #ffffff; color: #111111; border: 1px solid #d5dce6; border-radius: 8px;
      padding: 1rem 1.2rem; line-height: 1.8; font-size: 1rem; overflow-wrap: anywhere;}
.result {min-height: 487px; font-size: 1.08rem;}
.box mark {background: #ffe58a; color: #111111; padding: 1px 3px; border-radius: 3px;}
</style>
""", unsafe_allow_html=True)


def read_upload(file):
    data = file.getvalue()
    name = file.name.lower()
    if name.endswith(".docx"):
        from docx import Document
        return "\n".join(p.text for p in Document(io.BytesIO(data)).paragraphs)
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        return "\n".join(pg.extract_text() or "" for pg in PdfReader(io.BytesIO(data)).pages)
    return data.decode("utf-8-sig", errors="ignore")


def run_summary(text, k):
    if len(split_sentences(text)) < 2:
        return {"warning": "Văn bản cần có ít nhất 2 câu."}

    problem = Problem(text, int(k))
    chosen, _, _ = astar(problem, time_limit=10)
    return dict(sentences=problem.sentences, chosen=chosen,
                final=" ".join(problem.sentences[i] for i in chosen))


st.title("Tóm tắt văn bản tiếng Việt")

if "text" not in st.session_state:
    st.session_state.text = ""

left, right = st.columns(2, gap="large")

with left:
    st.subheader("Văn bản", anchor=False)
    up = st.file_uploader("Tải file", type=["txt", "docx", "pdf"], label_visibility="collapsed")
    if up is not None and st.session_state.get("upload_id") != up.file_id:
        st.session_state.upload_id = up.file_id
        try:
            st.session_state.text = read_upload(up)
        except Exception as e:
            traceback.print_exc()
            st.error(f"Không đọc được file: {e}")
    text = st.text_area("Văn bản", key="text", height=320, label_visibility="collapsed",
                        placeholder="Nhập hoặc dán văn bản")
    c1, c2 = st.columns([1, 2], vertical_alignment="bottom")
    with c1:
        k = st.number_input("Số câu", min_value=1, max_value=15, value=3, step=1)
    with c2:
        clicked = st.button("Tóm tắt", width="stretch")

with right:
    st.subheader("Bản tóm tắt", anchor=False)
    if clicked:
        with st.spinner("Đang tóm tắt..."):
            st.session_state.result = run_summary(text, k)
    res = st.session_state.get("result") or {}
    if res.get("warning"):
        st.warning(res["warning"])
    st.html(f'<div class="box result">{html.escape(res.get("final", ""))}</div>')

if res.get("sentences"):
    st.subheader("Các câu được chọn", anchor=False)
    doc = " ".join(f"<mark>{html.escape(s)}</mark>" if i in res["chosen"] else html.escape(s)
                   for i, s in enumerate(res["sentences"]))
    st.html(f'<div class="box">{doc}</div>')
