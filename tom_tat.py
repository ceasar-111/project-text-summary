
import argparse
import time

from summarizer_astar import Problem, astar


def summarize(text, k=3, rewriter=None):
    """Trả về (các câu A* chọn, bản trích xuất, bản ViT5 viết lại)."""
    p = Problem(text, k)
    if p.n <= p.k:
        chosen = tuple(range(p.n))
    else:
        chosen, _, _ = astar(p)
    extractive = " ".join(p.sentences[i] for i in chosen)

    if rewriter is None:
        from vit5_rewriter import ViT5Rewriter
        rewriter = ViT5Rewriter()
    return chosen, extractive, rewriter.rewrite(extractive)


def main():
    ap = argparse.ArgumentParser(description="Tóm tắt văn bản: A* + ViT5")
    ap.add_argument("-f", "--file", required=True, help="File văn bản (UTF-8)")
    ap.add_argument("-k", type=int, default=3, help="Số câu A* chọn")
    args = ap.parse_args()

    with open(args.file, encoding="utf-8") as f:
        text = f.read()

    print("Đang tải ViT5 ...")
    t = time.perf_counter()
    chosen, extractive, final = summarize(text, args.k)
    print(f"Xong sau {time.perf_counter() - t:.1f} giây.\n")

    print(f"A* chọn các câu: {list(chosen)}")
    print("\nBẢN TRÍCH XUẤT (A*):\n" + extractive)
    print("\nBẢN TÓM TẮT (ViT5 viết lại):\n" + final)


if __name__ == "__main__":
    main()
