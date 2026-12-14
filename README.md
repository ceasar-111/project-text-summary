# Tóm tắt văn bản tiếng Việt – A* + ViT5

Quy trình:

```
Văn bản ──► Tách câu, lấy từ khóa ──► A* chọn k câu tối ưu ──► ViT5 viết lại ──► Bản tóm tắt
```

- **A\*** chọn ra k câu sao cho bao phủ được nhiều từ khóa quan trọng nhất (mỗi từ chỉ tính 1 lần,
  nên không chọn các câu trùng ý). Heuristic là cận trên lạc quan nên kết quả luôn tối ưu.
- **ViT5** (`VietAI/vit5-base-vietnews-summarization`) viết lại các câu đã chọn thành đoạn văn liền mạch.

## Các file

| File | Vai trò |
|---|---|
| `app.py` | Giao diện web (Streamlit) |
| `summarizer_astar.py` | Tiền xử lý, hàm mục tiêu, heuristic và thuật toán A* |
| `vit5_rewriter.py` | Tải mô hình ViT5 và viết lại bản tóm tắt |
| `tom_tat.py` | Chạy toàn bộ quy trình bằng dòng lệnh |
| `sample_vi.txt` | Văn bản mẫu để thử |
| `requirements.txt` | Danh sách thư viện |
| `chay_app.bat` | Bấm đúp để mở giao diện web trên Windows |
| `.streamlit/config.toml` | Màu giao diện (luôn dùng nền sáng, chữ tương phản cao) |

## Cài đặt (một lần)

Mở terminal **tại thư mục này** (trong VS Code: *File → Open Folder…* chọn thư mục này, rồi mở Terminal):

```bash
pip install -r requirements.txt
```

Lần đầu tóm tắt, chương trình sẽ tải mô hình ViT5 khoảng 1 GB (cần mạng).

## Chạy

Giao diện web (trình duyệt mở http://localhost:8501):

```bash
streamlit run app.py
```

hoặc bấm đúp `chay_app.bat`. Tắt bằng **Ctrl + C** trong terminal.

Dòng lệnh:

```bash
python tom_tat.py -f sample_vi.txt -k 3                   # A* + ViT5
python summarizer_astar.py -f sample_vi.txt -k 3          # chỉ A*
python summarizer_astar.py -f sample_vi.txt -k 3 --trace  # in từng bước A*
```

## Lỗi thường gặp

| Lỗi | Cách sửa |
|---|---|
| `File does not exist: app.py` | Terminal đang ở sai thư mục → `cd "đường dẫn tới thư mục này"` |
| `'streamlit' is not recognized` | Dùng `python -m streamlit run app.py` |
| `the following arguments are required: -f/--file` | Không bấm nút ▶ Run; gõ lệnh có `-f sample_vi.txt` trong terminal |
| App báo "Chưa cài thư viện cho ViT5" | `pip install transformers torch sentencepiece` |
