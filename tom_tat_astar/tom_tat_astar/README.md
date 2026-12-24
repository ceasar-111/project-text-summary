# Tóm tắt văn bản tiếng Việt bằng thuật toán A*

Không dùng model AI, không cần tải model, chạy được khi không có mạng.

```
Văn bản ──► Tách câu, lấy từ khóa ──► A* chọn k câu ──► Bản tóm tắt
```

Đây là tóm tắt **trích xuất**: bản tóm tắt gồm các câu nguyên văn trong bài, giữ đúng thứ tự.

## Cách hoạt động

1. Tách câu, bỏ từ dừng (và, là, của...), tính trọng số từ khóa theo tần suất.
2. Tìm k câu có tổng điểm lớn nhất. Mỗi từ khóa chỉ tính điểm 1 lần nên tránh chọn câu trùng ý;
   câu ở đầu bài được cộng thêm một ít.
3. A* mở trạng thái có `f = g + h` lớn nhất trước:
   - `g`: điểm của các câu đã chọn
   - `h`: ước lượng lạc quan số điểm còn thêm được

   `h` không bao giờ thấp hơn thực tế nên lời giải A* tìm được là tối ưu theo hàm điểm trên.
4. Văn bản dài và k lớn có quá nhiều tổ hợp. Sau 10 giây mà A* chưa xong, chương trình dùng
   lời giải tham lam: mỗi bước thêm câu tăng điểm nhiều nhất (gần tối ưu).

## Các file

| File | Vai trò |
|---|---|
| `app.py` | Giao diện web |
| `summarizer_astar.py` | Tiền xử lý, hàm điểm, heuristic, A*, chạy bằng dòng lệnh |
| `sample_vi.txt` | Văn bản mẫu |
| `requirements.txt` | Danh sách thư viện |
| `chay_app.bat` | Bấm đúp để mở giao diện trên Windows |
| `.streamlit/config.toml` | Màu giao diện |

## Cài đặt và chạy

```bash
pip install -r requirements.txt
streamlit run app.py
```

Dòng lệnh (không cần cài thư viện nào):

```bash
python summarizer_astar.py -f sample_vi.txt -k 3
python summarizer_astar.py -f sample_vi.txt -k 3 --trace   # in từng bước A*
```

## Lỗi thường gặp

| Lỗi | Cách sửa |
|---|---|
| `File does not exist: app.py` | Terminal đang ở sai thư mục, `cd` vào thư mục này |
| `'streamlit' is not recognized` | Dùng `python -m streamlit run app.py` |
