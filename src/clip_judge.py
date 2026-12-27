"""Looks at preview stills with a small open image model on the runner's own processor: no key, no request to an AI service, no limit.

  j = Judge("models/clip-b32"); v = j.images([PIL, ...]); t = j.texts(["steam engine", ...]); v @ t.T = how well picture and words fit
Both give rows of length 1. Models are ONNX exports on Hugging Face (Xenova/..., CLIP: MIT licence, SigLIP: Apache 2); get(name, dir) downloads one.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

HF = "https://huggingface.co/{repo}/resolve/main/{file}"
MODELS = {  # name: (repo, vision file, text file)
    "clip-b32": ("Xenova/clip-vit-base-patch32", "onnx/vision_model_quantized.onnx", "onnx/text_model_quantized.onnx"),
    "clip-b16": ("Xenova/clip-vit-base-patch16", "onnx/vision_model_quantized.onnx", "onnx/text_model_quantized.onnx"),
    "clip-l14": ("Xenova/clip-vit-large-patch14", "onnx/vision_model_quantized.onnx", "onnx/text_model_quantized.onnx"),
    "siglip-b16": ("Xenova/siglip-base-patch16-224", "onnx/vision_model_quantized.onnx", "onnx/text_model_quantized.onnx"),
}


def get(name, folder):
    """Downloads a model once; returns its folder. A half file is never left behind."""
    import requests
    repo, vis, txt = MODELS[name]; d = Path(folder) / name; d.mkdir(parents=True, exist_ok=True)
    for file, to in ((vis, "vision.onnx"), (txt, "text.onnx"), ("tokenizer.json", "tokenizer.json"), ("preprocessor_config.json", "pre.json")):
        if (d / to).exists(): continue
        part = d / (to + ".part")
        with requests.get(HF.format(repo=repo, file=file), stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(part, "wb") as f:
                for b in r.iter_content(1 << 20): f.write(b)
        part.rename(d / to)
    return d


def _norm(x):
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)


class Judge:
    def __init__(self, folder):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        d = Path(folder); self.siglip = "siglip" in d.name
        self.v = ort.InferenceSession(str(d / "vision.onnx"), providers=["CPUExecutionProvider"])
        self.t = ort.InferenceSession(str(d / "text.onnx"), providers=["CPUExecutionProvider"])
        self.tok = Tokenizer.from_file(str(d / "tokenizer.json")); p = json.loads((d / "pre.json").read_text())
        self.mean, self.std = (np.array(p[k], np.float32) for k in ("image_mean", "image_std"))
        size = p.get("size", 224); self.size = size if isinstance(size, int) else size.get("shortest_edge") or size["height"]
        self.len = 64 if self.siglip else 77

    def _out(self, sess, want, feed):
        names = [o.name for o in sess.get_outputs()]; name = next((n for n in want if n in names), None)
        if name is None: raise RuntimeError(f"model has none of {want}, only {names}")
        return sess.run([name], feed)[0]

    def _pic(self, im):
        n = self.size; im = im.convert("RGB")
        if self.siglip: im = im.resize((n, n), Image.BICUBIC)
        else:
            s = n / min(im.size); w, h = max(n, round(im.width * s)), max(n, round(im.height * s)); im = im.resize((w, h), Image.BICUBIC)
            l, t = (w - n) // 2, (h - n) // 2; im = im.crop((l, t, l + n, t + n))
        return ((np.asarray(im, np.float32) / 255 - self.mean) / self.std).transpose(2, 0, 1)

    def images(self, pics, batch=16):
        out = [self._out(self.v, ("image_embeds", "pooler_output"), {self.v.get_inputs()[0].name: np.stack([self._pic(p) for p in pics[i:i + batch]]).astype(np.float32)})
               for i in range(0, len(pics), batch)]
        return _norm(np.concatenate(out).astype(np.float32))

    def texts(self, words, batch=32):
        out = []
        self.tok.no_padding(); self.tok.enable_truncation(self.len)
        need = {i.name for i in self.t.get_inputs()}
        for w in words:  # one at a time: padding differs per model and would change the answer
            e = self.tok.encode(w.lower()); ids = list(e.ids)
            if self.siglip: ids = (ids + [1] * self.len)[:self.len]
            feed = {"input_ids": np.array([ids], np.int64), "attention_mask": np.ones((1, len(ids)), np.int64)}
            out.append(self._out(self.t, ("text_embeds", "pooler_output"), {k: v for k, v in feed.items() if k in need}))
        return _norm(np.concatenate(out).astype(np.float32))
