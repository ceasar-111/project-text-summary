

from summarizer_astar import split_sentences

DEFAULT_MODEL = "VietAI/vit5-base-vietnews-summarization"


class ViT5Rewriter:
    def __init__(self, model_name=DEFAULT_MODEL, device=None):
        try:
            import torch
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
        except ImportError as e:
            raise ImportError("Cần cài: pip install transformers torch sentencepiece") from e

        self.torch = torch
        self.model_name = model_name
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(model_name).to(self.device).eval()

    def _generate(self, text, max_len=150, min_len=30):
        # Model ViT5 vietnews được huấn luyện với tiền tố "vietnews: "
        enc = self.tokenizer("vietnews: " + text + " </s>", return_tensors="pt",
                             truncation=True, max_length=1024).to(self.device)
        with self.torch.no_grad():
            out = self.model.generate(
                **enc,
                max_length=max_len, min_length=min_len,
                num_beams=4,                 # beam search: giữ 4 phương án tốt nhất song song
                no_repeat_ngram_size=3,      # cấm lặp lại cụm 3 từ
                early_stopping=True,
            )
        return self.tokenizer.decode(out[0], skip_special_tokens=True).strip()

    def rewrite(self, text, chunk_words=600):
        """Đoạn ngắn: viết lại một lần.
        Đoạn dài: chia thành từng phần <= chunk_words từ, viết lại từng phần rồi gộp lại."""
        if len(text.split()) <= chunk_words:
            return self._generate(text)

        chunks, cur = [], []
        for s in split_sentences(text):
            if cur and len(" ".join(cur + [s]).split()) > chunk_words:
                chunks.append(" ".join(cur))
                cur = []
            cur.append(s)
        if cur:
            chunks.append(" ".join(cur))

        partial = " ".join(self._generate(c, min_len=15) for c in chunks)
        return self.rewrite(partial, chunk_words)
