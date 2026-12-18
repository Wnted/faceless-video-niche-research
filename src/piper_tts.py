"""Offline Piper voices (VITS .onnx) for languages kokoro has no voice for (German).

No piper package needed (piper1 is GPL): we run the voice with onnxruntime and phonemize with espeak-ng
through phonemizer + espeakng_loader, both already installed by kokoro-onnx. Voices are CC0 (Thorsten, Kerstin).
Models: models/piper/<voice>.onnx + .onnx.json from huggingface.co/rhasspy/piper-voices (python src/piper_tts.py --download <voice>).
"""
import json, re, unicodedata
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
HF = "https://huggingface.co/rhasspy/piper-voices/resolve/main"


def url(voice):
    """de_DE-thorsten-high -> HF path of the model (append .json for the config)."""
    lang, name, q = voice.split("-")
    return f"{HF}/{lang.split('_')[0]}/{lang}/{name}/{q}/{voice}.onnx"


class Piper:
    def __init__(self, voice, models=ROOT / "models" / "piper"):
        import onnxruntime as ort, espeakng_loader
        from phonemizer.backend.espeak.wrapper import EspeakWrapper
        EspeakWrapper.set_library(espeakng_loader.get_library_path())
        EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
        from phonemizer.backend import EspeakBackend
        p = Path(models) / f"{voice}.onnx"
        self.cfg = json.loads(Path(str(p) + ".json").read_text(encoding="utf-8"))
        self.sess = ort.InferenceSession(str(p), providers=["CPUExecutionProvider"])
        self.ids = self.cfg["phoneme_id_map"]
        self.sr = self.cfg["audio"]["sample_rate"]
        self.esp = EspeakBackend(self.cfg["espeak"]["voice"], preserve_punctuation=True, with_stress=True,
                                 language_switch="remove-flags")

    def _ids(self, phonemes):
        out = self.ids["^"] + self.ids["_"]
        for ch in unicodedata.normalize("NFD", phonemes):
            if ch in self.ids:
                out += self.ids[ch] + self.ids["_"]
        return out + self.ids["$"]

    def __call__(self, text, speed=1.0, out_sr=24000):
        inf = self.cfg["inference"]
        parts = []
        for sent in [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]:
            ph = self.esp.phonemize([sent], strip=True)[0]
            x = np.array([self._ids(ph)], dtype=np.int64)
            feed = {"input": x, "input_lengths": np.array([x.shape[1]], dtype=np.int64),
                    "scales": np.array([inf["noise_scale"], inf["length_scale"] / speed, inf["noise_w"]], dtype=np.float32)}
            if self.cfg.get("num_speakers", 1) > 1:
                feed["sid"] = np.array([0], dtype=np.int64)
            a = self.sess.run(None, feed)[0].squeeze().astype(np.float32)
            parts += [a, np.zeros(int(self.sr * 0.12), np.float32)]
        a = np.concatenate(parts[:-1]) if parts else np.zeros(1, np.float32)
        if out_sr != self.sr:  # linear resample to the mixer rate (render.SR)
            n = int(len(a) * out_sr / self.sr)
            a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
        return a / max(1e-6, float(np.abs(a).max())) * 0.9


def download(voice, models=ROOT / "models" / "piper"):
    import urllib.request
    models = Path(models); models.mkdir(parents=True, exist_ok=True)
    for ext in (".onnx", ".onnx.json"):
        f = models / f"{voice}{ext}"
        if not f.exists():
            urllib.request.urlretrieve(url(voice) + ext[5:], f)


def factory(speed=1.0):
    """Same tts(text, voice) -> float32 @ 24 kHz interface as make_video.tts_factory, for Piper voice names."""
    cache = {}
    def tts(text, voice):
        if voice not in cache:
            download(voice); cache[voice] = Piper(voice)
        return cache[voice](text, speed) * 0.95
    return tts


if __name__ == "__main__":  # --download <voice> | <voice> "Text" out.wav [models dir]
    import sys
    if sys.argv[1] == "--download":
        download(sys.argv[2])
    else:
        import soundfile as sf
        v = Piper(sys.argv[1], Path(sys.argv[4]) if len(sys.argv) > 4 else ROOT / "models" / "piper")
        sf.write(sys.argv[3], v(sys.argv[2]), 24000)
