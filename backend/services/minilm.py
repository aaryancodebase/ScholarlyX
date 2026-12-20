"""One pinned encoder for both offline documents and live queries."""
from pathlib import Path
from functools import lru_cache
import hashlib
import numpy as np

REV = "751bff37182d3f1213fa05d7196b954e230abad9"
ROOT = Path(__file__).resolve().parents[1] / ".minilm"
FILES = {
    "tokenizer.json": "da0e79933b9ed51798a3ae27893d3c5fa4a201126cef75586296df9b4d2c62a0",
    "onnx/model_quantized.onnx": "afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1",
}


def fetch():
    from urllib.request import urlopen
    ROOT.mkdir(exist_ok=True)
    for name, digest in FILES.items():
        target = ROOT / Path(name).name
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
            continue
        url = f"https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/{REV}/{name}"
        with urlopen(url, timeout=120) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError(f"Unexpected file digest for {name}")
        target.write_bytes(data)


@lru_cache(maxsize=1)
def encoder():
    import onnxruntime as ort
    from tokenizers import Tokenizer
    tokenizer = Tokenizer.from_file(str(ROOT / "tokenizer.json"))
    tokenizer.no_padding()
    tokenizer.enable_truncation(max_length=256)
    options = ort.SessionOptions()
    options.intra_op_num_threads = options.inter_op_num_threads = 1
    options.enable_cpu_mem_arena = False
    options.enable_mem_pattern = False
    session = ort.InferenceSession(str(ROOT / "model_quantized.onnx"), options,
                                   providers=["CPUExecutionProvider"])
    return tokenizer, session


def encode(text):
    tokenizer, session = encoder()
    ids = np.asarray([tokenizer.encode(text).ids], dtype=np.int64)
    states = session.run(None, {"input_ids": ids, "attention_mask": np.ones_like(ids),
                                "token_type_ids": np.zeros_like(ids)})[0]
    vector = states[0].mean(axis=0)
    return vector / max(float(np.linalg.norm(vector)), 1e-12)


if __name__ == "__main__":
    fetch()
    assert encode("ScholarlyX").shape == (384,)
    print("MiniLM ready")
