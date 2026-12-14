"""
Giao diện web - Tóm tắt văn bản tiếng Việt: A* chọn câu + ViT5 viết lại.

Cài thư viện:  pip install -r requirements.txt
Chạy:          streamlit run app.py      (hoặc bấm đúp file chay_app.bat)
"""

import html
import io
import os
import time

import streamlit as st

from summarizer_astar import Problem, astar, split_sentences

SAMPLE_PATH = "sample_vi.txt"

st.set_page_config(page_title="Tóm tắt văn bản – A* + ViT5", page_icon="📝", layout="wide")

# ---------------------------------------------------------------------------
# Giao diện: màu tương phản cao (chữ gần đen trên nền trắng, tiêu đề trắng trên nền xanh đậm)
# ---------------------------------------------------------------------------
st.markdown("""
<style>
.stApp {background: #ffffff; color: #0a0a0a;}
.block-container {padding-top: 2rem; max-width: 1150px;}
h1, h2, h3, h4, label, p, li, .stMarkdown {color: #0a0a0a;}
.hero {background: #0b2545; color: #ffffff; padding: 1.4rem 1.8rem;
       border-radius: 14px; margin-bottom: 1.2rem;}
.hero h1 {color: #ffffff; font-size: 1.9rem; margin: 0 0 .35rem 0;}
.hero p {color: #ffffff; margin: 0; font-size: 1.02rem;}
.step {display: inline-block; background: #ffd60a; color: #000000; font-weight: 600;
       border-radius: 20px; padding: .15rem .75rem; margin: .6rem .35rem 0 0; font-size: .86rem;}
.card {border: 2px solid #0b2545; border-radius: 12px; padding: 1rem 1.2rem;
       background: #ffffff; color: #0a0a0a; height: 100%;}
.card h4 {margin: 0 0 .7rem 0; color: #0b2545; font-size: 1.12rem;}
.final {border-left: 6px solid #0b3d91; background: #eef4ff; color: #000000;
        padding: 1rem 1.2rem; border-radius: 8px; line-height: 1.8; font-size: 1.08rem;}
.extract {background: #f2f2f2; color: #111111; padding: .9rem 1.1rem;
          border-radius: 8px; line-height: 1.75;}
.doc {line-height: 1.95; font-size: 1rem; color: #111111;}
.doc .pick {background: #ffd60a; color: #000000; font-weight: 600;
            padding: 1px 4px; border-radius: 4px;}
.doc .idx {font-size: .72rem; color: #333333; font-weight: 700;
           vertical-align: super; margin-right: 2px;}
.note {color: #333333; font-size: .9rem;}
.stButton > button[kind="primary"] {background: #0b3d91; color: #ffffff;
                                    border: none; font-weight: 700; font-size: 1.05rem;}
.stButton > button[kind="primary"]:hover {background: #082c6b; color: #ffffff;}
[data-testid="stMetricValue"] {color: #0b2545;}
[data-testid="stMetricLabel"] p {color: #222222; font-weight: 600;}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# ViT5: tải model một lần, dùng lại cho các lần bấm sau
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def load_vit5():
    from vit5_rewriter import ViT5Rewriter
    return ViT5Rewriter()


# ---------------------------------------------------------------------------
# Đọc dữ liệu đầu vào
# ---------------------------------------------------------------------------
def read_upload(file):
    data = file.read()
    name = file.name.lower()
    if name.endswith(".docx"):
        from docx import Document
        return "\n".join(p.text for p in Document(io.BytesIO(data)).paragraphs)
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        return "\n".join(pg.extract_text() or "" for pg in PdfReader(io.BytesIO(data)).pages)
    return data.decode("utf-8", errors="ignore")


def sample_text():
    if os.path.exists(SAMPLE_PATH):
        with open(SAMPLE_PATH, encoding="utf-8") as f:
            return f.read()
    return ""


# ---------------------------------------------------------------------------
# Đầu trang
# ---------------------------------------------------------------------------
st.markdown("""
<div class="hero">
  <h1>📝 Tóm tắt văn bản tiếng Việt</h1>
  <p>Thuật toán A* chọn ra những câu quan trọng nhất, mô hình ViT5 viết lại thành đoạn văn mạch lạc</p>
  <span class="step">① Tách câu, lấy từ khóa</span>
  <span class="step">② A* chọn k câu tối ưu</span>
  <span class="step">③ ViT5 viết lại</span>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Nhập văn bản
# ---------------------------------------------------------------------------
if "text" not in st.session_state:
    st.session_state.text = ""

c1, c2, c3 = st.columns([2.4, 1, 1])
with c1:
    up = st.file_uploader("Tải file (.txt, .docx, .pdf)", type=["txt", "docx", "pdf"],
                          label_visibility="collapsed")
    if up is not None and st.session_state.get("upload_name") != up.name:
        st.session_state.text = read_upload(up)
        st.session_state.upload_name = up.name
with c2:
    if st.button("📄 Dùng văn bản mẫu", width="stretch"):
        st.session_state.text = sample_text()
with c3:
    k = st.number_input("Số câu tóm tắt (k)", min_value=1, max_value=15, value=3, step=1)

text = st.text_area("Văn bản cần tóm tắt", key="text", height=220,
                    placeholder="Dán văn bản vào đây, tải file lên, hoặc bấm 'Dùng văn bản mẫu'...")

if st.button("✨ Tóm tắt", type="primary", width="stretch"):
    st.session_state.run = True
if not st.session_state.get("run"):
    st.stop()

sentences = split_sentences(text)
if len(sentences) < 2:
    st.warning("Văn bản cần có ít nhất 2 câu.")
    st.stop()

# ---------------------------------------------------------------------------
# Bước 1-2: A* chọn câu
# ---------------------------------------------------------------------------
problem = Problem(text, int(k))
t0 = time.perf_counter()
if problem.n <= problem.k:
    chosen, nodes = tuple(range(problem.n)), 0
else:
    chosen, _, nodes = astar(problem)
astar_ms = (time.perf_counter() - t0) * 1000
extractive = " ".join(problem.sentences[i] for i in chosen)

# ---------------------------------------------------------------------------
# Bước 3: ViT5 viết lại
# ---------------------------------------------------------------------------
final, vit5_error, vit5_s = extractive, None, 0.0
with st.spinner("ViT5 đang viết lại bản tóm tắt (lần đầu sẽ tải model khoảng 1 GB)..."):
    t1 = time.perf_counter()
    try:
        final = load_vit5().rewrite(extractive)
    except ImportError:
        vit5_error = ("Chưa cài thư viện cho ViT5. Chạy lệnh: "
                      "`pip install transformers torch sentencepiece` rồi mở lại app.")
    except Exception as e:      # không có mạng để tải model, thiếu RAM, ...
        vit5_error = f"Không chạy được ViT5: {e}"
    vit5_s = time.perf_counter() - t1

if vit5_error:
    st.error(vit5_error + " Tạm thời hiển thị bản tóm tắt do A* chọn.")

# ---------------------------------------------------------------------------
# Kết quả
# ---------------------------------------------------------------------------
n_in, n_out = len(text.split()), len(final.split())
m = st.columns(4)
m[0].metric("Số câu", f"{problem.n} → {len(chosen)}")
m[1].metric("Số từ", f"{n_in} → {n_out}")
m[2].metric("A* duyệt", f"{nodes:,} nút · {astar_ms:.1f} ms")
m[3].metric("ViT5", f"{vit5_s:.1f} giây" if not vit5_error else "lỗi")

left, right = st.columns([1.1, 1])
with left:
    parts = []
    for i, s in enumerate(problem.sentences):
        cls = "pick" if i in chosen else ""
        parts.append(f'<span class="idx">[{i}]</span><span class="{cls}">{html.escape(s)}</span>')
    st.markdown(f'<div class="card"><h4>Văn bản gốc '
                f'<span class="note">(câu A* chọn được tô vàng)</span></h4>'
                f'<div class="doc">{" ".join(parts)}</div></div>', unsafe_allow_html=True)

with right:
    title = "Bản tóm tắt (ViT5 viết lại)" if not vit5_error else "Bản tóm tắt (A* trích xuất)"
    body = f'<h4>{title}</h4><div class="final">{html.escape(final)}</div>'
    if not vit5_error:
        body += (f'<h4 style="margin-top:1rem">Các câu A* đã chọn {list(chosen)}</h4>'
                 f'<div class="extract">{html.escape(extractive)}</div>')
    st.markdown(f'<div class="card">{body}</div>', unsafe_allow_html=True)
    st.download_button("⬇️ Tải bản tóm tắt", final, file_name="tom_tat.txt",
                       width="stretch")
