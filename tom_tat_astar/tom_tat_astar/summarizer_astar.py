"""
Tóm tắt văn bản bằng thuật toán A* - chỉ dùng Python thuần (thư viện chuẩn).

Mô hình hóa bài toán:
  - Trạng thái  : tập các câu đã chọn (lưu dạng tuple chỉ số tăng dần)
  - Hành động   : thêm 1 câu có chỉ số lớn hơn câu cuối (tránh trùng trạng thái)
  - Đích        : đã chọn đủ k câu
  - Hàm mục tiêu: tổng trọng số các TỪ KHÓA được bao phủ (mỗi từ tính 1 lần)
                  + điểm thưởng nhỏ cho câu ở đầu văn bản
    => 2 câu nói cùng một ý không được cộng điểm 2 lần (tự chống trùng lặp).

Thuật toán A* (bài toán CỰC ĐẠI):
  - g(n) = điểm thật của các câu đã chọn
  - h(n) = ước lượng LẠC QUAN điểm còn kiếm thêm được
           = tổng (k - số câu đã chọn) mức tăng điểm lớn nhất của các câu còn lại
  - f(n) = g(n) + h(n); luôn mở trạng thái có f LỚN NHẤT trước.
  - Thêm câu thì từ khóa đã bao phủ nhiều hơn => mức tăng của câu khác chỉ GIẢM
    => h không bao giờ đánh giá thấp (heuristic CHẤP NHẬN ĐƯỢC)
    => trạng thái ĐÍCH đầu tiên lấy ra khỏi hàng đợi là lời giải TỐI ƯU.

Chạy:
  python summarizer_astar.py -f sample_vi.txt -k 3
  python summarizer_astar.py -f sample_vi.txt -k 3 --trace     # in từng bước A*
"""

import argparse
import heapq
import math
import re
import time
from collections import Counter

# ---------------------------------------------------------------------------
# 1. Tiền xử lý
# ---------------------------------------------------------------------------

STOPWORDS = set("""
và là của có được cho các những một này đó với trong khi đã sẽ đang thì mà để
từ về theo tại như nhưng hay hoặc nếu vì do bởi nên cũng rất lại ra vào lên
không chưa còn đều chỉ nhiều ít hơn nhất người việc năm ngày tháng ông bà anh
chị em họ chúng tôi ta mình nó kia ấy nào gì sao thế vậy rằng
a an the and or but if of to in on at by for with from as is are was were be
been this that these those it its they we you not no so very can will
has have had do does did about into also just more most which who
""".split())
# Lưu ý: đã bỏ "than" khỏi stopword tiếng Anh vì trùng với "than" (than đá) tiếng Việt.


def split_sentences(text):
    """Tách câu theo dấu . ! ? … và chữ in hoa/số/ngoặc mở ở đầu câu sau."""
    text = re.sub(r"\s+", " ", text.strip())
    parts = re.split(r"(?<=[.!?…])\s+(?=[A-ZÀ-Ỹ0-9\"“(])", text)
    return [p.strip() for p in parts if len(p.strip()) > 1]


def tokenize(sentence):
    """Chữ thường, bỏ stopword, bỏ số và từ 1 ký tự."""
    words = re.findall(r"[\wÀ-ỹ]+", sentence.lower())
    return [w for w in words if w not in STOPWORDS and not w.isdigit() and len(w) > 1]


# ---------------------------------------------------------------------------
# 2. Bài toán: hàm mục tiêu, mức tăng (gain) và heuristic
# ---------------------------------------------------------------------------

class Problem:
    def __init__(self, text, k, position_weight=0.05):
        self.sentences = split_sentences(text)
        self.n = len(self.sentences)
        self.k = min(k, self.n)
        self.words = [set(tokenize(s)) for s in self.sentences]

        # Trọng số từ = tần suất / tần suất lớn nhất  (0..1)
        freq = Counter(w for s in self.sentences for w in tokenize(s))
        top = max(freq.values()) if freq else 1
        self.weight = {w: c / top for w, c in freq.items()}

        # Thưởng vị trí: câu càng ở đầu càng được cộng nhiều
        total = sum(self.weight.values()) or 1
        self.bonus = [position_weight * total / (i + 2) for i in range(self.n)]

    def score(self, chosen):
        """Điểm của một tổ hợp câu: mỗi từ khóa chỉ được tính 1 lần."""
        covered = set()
        for i in chosen:
            covered |= self.words[i]
        return sum(self.weight[w] for w in covered) + sum(self.bonus[i] for i in chosen)

    def gain(self, covered, i):
        """Điểm TĂNG THÊM khi thêm câu i: chỉ tính các từ chưa được bao phủ."""
        return sum(self.weight[w] for w in self.words[i] - covered) + self.bonus[i]

    def heuristic(self, chosen, covered):
        """h = tổng (k - |chosen|) mức tăng lớn nhất trong các câu còn được chọn.
        Đây là cận trên lạc quan => A* vẫn cho lời giải tối ưu."""
        need = self.k - len(chosen)
        if need <= 0:
            return 0.0
        start = chosen[-1] + 1 if chosen else 0
        gains = sorted((self.gain(covered, i) for i in range(start, self.n)), reverse=True)
        return sum(gains[:need])


# ---------------------------------------------------------------------------
# 3. Thuật toán A*
# ---------------------------------------------------------------------------

def greedy(p):
    """Tham lam: mỗi bước thêm câu có mức tăng điểm lớn nhất. Rất nhanh, gần tối ưu."""
    chosen, covered = [], set()
    for _ in range(p.k):
        i = max((i for i in range(p.n) if i not in chosen), key=lambda i: p.gain(covered, i))
        chosen.append(i)
        covered |= p.words[i]
    chosen = tuple(sorted(chosen))
    return chosen, p.score(chosen)


def astar(p, trace=False, time_limit=None):
    """Trả về (tuple chỉ số câu tối ưu, điểm, số nút đã lấy ra khỏi hàng đợi).

    time_limit (giây): văn bản dài và k lớn có quá nhiều tổ hợp. Nếu hết giờ mà A* chưa
    tới đích thì trả về lời giải tham lam và đặt p.optimal = False."""
    p.optimal = True
    if p.n <= p.k:                                 # lấy hết các câu, không cần tìm kiếm
        chosen = tuple(range(p.n))
        return chosen, p.score(chosen), 0
    deadline = time.perf_counter() + time_limit if time_limit else math.inf
    # Phần tử trong hàng đợi: (-f, thứ_tự, chosen, covered, g)
    # heapq lấy phần tử NHỎ nhất nên lưu -f để lấy f LỚN nhất.
    # "thứ_tự" giúp phá hòa khi hai trạng thái có cùng f.
    counter = 0
    h0 = p.heuristic((), set())
    heap = [(-h0, counter, (), frozenset(), 0.0)]
    nodes = 0

    while heap:
        neg_f, _, chosen, covered, g = heapq.heappop(heap)
        nodes += 1
        if time.perf_counter() > deadline:
            p.optimal = False
            chosen, best = greedy(p)
            return chosen, best, nodes
        if trace:
            print(f"LẤY RA {str(list(chosen)):<12} g={g:7.3f}  f={-neg_f:7.3f}")

        # ĐÍCH: đủ k câu. Vì h chấp nhận được nên đây chắc chắn là tối ưu.
        if len(chosen) == p.k:
            return chosen, g, nodes

        # Sinh trạng thái con: thêm 1 câu có chỉ số lớn hơn câu cuối
        first = chosen[-1] + 1 if chosen else 0
        for i in range(first, p.n):
            if p.n - i < p.k - len(chosen):        # không còn đủ câu phía sau
                break
            child = chosen + (i,)
            g2 = g + p.gain(covered, i)
            new_cov = covered | p.words[i]
            h2 = p.heuristic(child, new_cov)
            counter += 1
            heapq.heappush(heap, (-(g2 + h2), counter, child, new_cov, g2))
            if trace:
                print(f"   thêm {str(list(child)):<12} g={g2:7.3f}  h={h2:7.3f}  f={g2 + h2:7.3f}")

    return (), 0.0, nodes


def summarize(text, k=3):
    """Hàm tiện dùng từ file khác: đưa văn bản vào, nhận bản tóm tắt."""
    p = Problem(text, k)
    chosen, _, _ = astar(p, time_limit=10)
    return " ".join(p.sentences[i] for i in chosen)


# ---------------------------------------------------------------------------
# 4. Chạy thử
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="Tóm tắt bằng thuật toán A*")
    ap.add_argument("-f", "--file", required=True, help="File văn bản (UTF-8)")
    ap.add_argument("-k", type=int, default=3, help="Số câu tóm tắt")
    ap.add_argument("--trace", action="store_true", help="In từng bước của A*")
    ap.add_argument("--time", type=float, default=10, help="Giới hạn thời gian (giây)")
    args = ap.parse_args()

    with open(args.file, encoding="utf-8") as f:
        p = Problem(f.read(), args.k)

    if p.n == 0:
        print("Văn bản rỗng.")
        return
    print(f"Văn bản có {p.n} câu, chọn {p.k} câu "
          f"=> {math.comb(p.n, p.k):,} tổ hợp có thể.\n")

    t = time.perf_counter()
    chosen, best, nodes = astar(p, trace=args.trace, time_limit=args.time)
    ms = (time.perf_counter() - t) * 1000

    print(f"\nA* lấy ra {nodes:,} nút, mất {ms:.2f} ms.")
    if not p.optimal:
        print("Hết thời gian: dùng lời giải tham lam (gần tối ưu).")
    print(f"Câu chọn: {list(chosen)}   Điểm: {best:.3f}")
    print("\nBản tóm tắt:\n")
    print(" ".join(p.sentences[i] for i in chosen))


if __name__ == "__main__":
    main()
