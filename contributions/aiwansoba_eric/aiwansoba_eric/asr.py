"""
asr.py — Aiwansoba Eric (speech recognition, part 2 of 2).

Turn each VAD chunk into timed text in the shared hand-off format:

    {"id": 1, "start": 12.48, "end": 15.92, "lang": "yo", "text": "..."}

Two public functions with the SAME output segments:
  * transcribe_all(wav_path, lang)    -> list[segment]   (process-first build)
  * transcribe_stream(wav_path, lang) -> generator       (head-start build,
                                          yields segments in time order)

The model for a language is loaded once, on the GPU in half precision, and kept
in memory. If the model exposes word/sentence timestamps, long chunks are split
into shorter segments.
"""

import time

from .config import (
    ASR_BEAM_SIZE,
    ASR_FP16,
    ASR_LOOP_MIN_REPEATS,
    ASR_MAX_NEW_TOKENS,
    ASR_MODELS,
    ASR_NO_REPEAT_NGRAM,
    ASR_RETRY_BEAMS,
    ASR_RETRY_ON_LOOP,
    ASR_USE_GPU,
    LANGUAGES,
    SAMPLE_RATE,
    VAD_TARGET_CHUNK_S,
)
from .vad import get_chunks

# Longest segment we are happy to show on screen before trying to split it.
_MAX_SEGMENT_S = 8.0

# Cache of loaded models, keyed by language code.
_models = {}


# ---------------------------------------------------------------------------
# Model loading
# ---------------------------------------------------------------------------
def _device_and_dtype():
    import torch

    if ASR_USE_GPU and torch.cuda.is_available():
        dtype = torch.float16 if ASR_FP16 else torch.float32
        return "cuda:0", dtype, 0
    return "cpu", torch.float32, -1


def _load_model(lang):
    """Load (and cache) the model for `lang`. Falls back to the backup repo."""
    if lang not in ASR_MODELS:
        raise ValueError(f"unsupported language {lang!r}; use one of {LANGUAGES}")
    if lang in _models:
        return _models[lang]

    from transformers import (
        AutoModelForCTC,
        AutoModelForSpeechSeq2Seq,
        AutoProcessor,
    )

    cfg = ASR_MODELS[lang]
    device, dtype, _ = _device_and_dtype()

    last_err = None
    for repo in (cfg["repo"], cfg.get("fallback")):
        if not repo:
            continue
        try:
            processor = AutoProcessor.from_pretrained(repo)
            if cfg["kind"] == "ctc":
                model = AutoModelForCTC.from_pretrained(repo, torch_dtype=dtype)
            else:
                model = AutoModelForSpeechSeq2Seq.from_pretrained(
                    repo, torch_dtype=dtype
                )
            model.to(device).eval()
            entry = {
                "repo": repo,
                "kind": cfg["kind"],
                "asr_lang": cfg.get("asr_lang"),
                "processor": processor,
                "model": model,
                "device": device,
                "dtype": dtype,
            }
            if repo != cfg["repo"]:
                print(f"[asr] NCAIR model unavailable for {lang!r}; "
                      f"using fallback {repo!r}")
            _models[lang] = entry
            return entry
        except Exception as exc:                # noqa: BLE001 - report and try backup
            last_err = exc
            print(f"[asr] could not load {repo!r} for {lang!r}: {exc}")

    raise RuntimeError(f"no working ASR model for {lang!r}") from last_err


# ---------------------------------------------------------------------------
# Audio helpers
# ---------------------------------------------------------------------------
def _read_wav(wav_path):
    """Load the whole clip once as a float32 mono array at SAMPLE_RATE."""
    import librosa

    audio, _ = librosa.load(str(wav_path), sr=SAMPLE_RATE, mono=True)
    return audio


def _slice(audio, start_s, end_s):
    a = int(start_s * SAMPLE_RATE)
    b = int(end_s * SAMPLE_RATE)
    return audio[max(0, a):b]


# ---------------------------------------------------------------------------
# Repetition guard
# ---------------------------------------------------------------------------
def _norm(w):
    return w.strip(",.!?;:\"'").lower()


def _has_loop(text, min_repeats=None):
    """True if a word, or a 2-3 word phrase, repeats `min_repeats`+ times in a row."""
    n_rep = min_repeats or ASR_LOOP_MIN_REPEATS
    words = [_norm(w) for w in text.split()]
    for size in (1, 2, 3):
        if len(words) < size * n_rep:
            continue
        for i in range(len(words) - size * n_rep + 1):
            unit = words[i:i + size]
            if all(words[i + k * size:i + (k + 1) * size] == unit for k in range(n_rep)):
                return True
    return False


def _collapse_loops(text, keep=2):
    """Cut a run of one repeated word down to `keep` copies plus an ellipsis."""
    words, out, i = text.split(), [], 0
    while i < len(words):
        j = i
        while j < len(words) and _norm(words[j]) == _norm(words[i]):
            j += 1
        if j - i > ASR_LOOP_MIN_REPEATS:
            out += words[i:i + keep] + ["..."]
        else:
            out += words[i:j]
        i = j
    return " ".join(out).replace(" ...", "...")


# ---------------------------------------------------------------------------
# Transcribing one chunk
# ---------------------------------------------------------------------------
def _transcribe_chunk(entry, audio_slice):
    """Return (text, words) for one audio slice.

    `words` is a list of {"start", "end", "word"} relative to the slice start,
    or None when the model cannot produce word timestamps.
    """
    import torch

    processor = entry["processor"]
    model = entry["model"]
    device = entry["device"]
    dtype = entry["dtype"]

    inputs = processor(
        audio_slice,
        sampling_rate=SAMPLE_RATE,
        return_tensors="pt",
    )
    input_features = inputs.get("input_features", inputs.get("input_values"))
    input_features = input_features.to(device, dtype)

    if entry["kind"] == "ctc":
        with torch.no_grad():
            logits = model(input_features).logits
        pred_ids = torch.argmax(logits, dim=-1)
        text = processor.batch_decode(pred_ids)[0]
        return text.strip(), None

    # Whisper-style seq2seq.
    gen_kwargs = {
        "max_new_tokens": ASR_MAX_NEW_TOKENS,
        "num_beams": ASR_BEAM_SIZE,
    }
    forced = None
    if entry.get("asr_lang"):
        try:
            forced = processor.get_decoder_prompt_ids(
                language=entry["asr_lang"], task="transcribe"
            )
        except Exception:                       # model may be single-language
            forced = None
    if forced is not None:
        gen_kwargs["forced_decoder_ids"] = forced

    def _decode(extra=None):
        kw = dict(gen_kwargs)
        kw.update(extra or {})
        with torch.no_grad():
            generated = model.generate(input_features, **kw)
        return processor.batch_decode(generated, skip_special_tokens=True)[0].strip()

    text = _decode()
    if ASR_RETRY_ON_LOOP and _has_loop(text):
        retry_kw = {"num_beams": ASR_RETRY_BEAMS}
        if ASR_NO_REPEAT_NGRAM:
            retry_kw["no_repeat_ngram_size"] = ASR_NO_REPEAT_NGRAM
        print("[asr] loop detected in a chunk; decoding it again with beam search")
        text = _decode(retry_kw)
    if _has_loop(text):                      # still looping: keep the text readable
        text = _collapse_loops(text)
    return text, None


# ---------------------------------------------------------------------------
# Splitting a long chunk into shorter on-screen segments
# ---------------------------------------------------------------------------
def _split_long(text, start, end):
    """Split a long chunk into readable segments on sentence punctuation.

    Used when the model gives no word timestamps: we keep the chunk's start/end
    accurate at the boundaries and distribute inner cuts proportionally to text
    length so timing stays monotonic.
    """
    import re

    if (end - start) <= _MAX_SEGMENT_S or not text:
        return [(start, end, text)]

    parts = [p.strip() for p in re.split(r"(?<=[.!?。])\s+", text) if p.strip()]
    if len(parts) <= 1:
        return [(start, end, text)]

    total_chars = sum(len(p) for p in parts)
    out = []
    cursor = start
    for i, part in enumerate(parts):
        share = (end - start) * (len(part) / total_chars)
        seg_end = end if i == len(parts) - 1 else cursor + share
        out.append((round(cursor, 3), round(seg_end, 3), part))
        cursor = seg_end
    return out


# ---------------------------------------------------------------------------
# Core generator shared by both public functions
# ---------------------------------------------------------------------------
def _iter_segments(wav_path, lang, log=True):
    if lang not in LANGUAGES:
        raise ValueError(f"unsupported language {lang!r}; use one of {LANGUAGES}")

    entry = _load_model(lang)
    audio = _read_wav(wav_path)
    chunks = get_chunks(wav_path)

    seg_id = 0
    total_audio = 0.0
    t_start = time.perf_counter()

    for ci, chunk in enumerate(chunks, start=1):
        c_start, c_end = chunk["start"], chunk["end"]
        total_audio += (c_end - c_start)

        t0 = time.perf_counter()
        text, _words = _transcribe_chunk(entry, _slice(audio, c_start, c_end))
        dt = time.perf_counter() - t0

        if log:
            print(f"[asr] chunk {ci:>3}/{len(chunks)}  "
                  f"{c_start:7.2f}-{c_end:7.2f}  {dt:5.2f}s  "
                  f"'{text[:48]}'")

        if not text:
            continue

        for s, e, piece in _split_long(text, c_start, c_end):
            if not piece:
                continue
            seg_id += 1
            yield {
                "id": seg_id,
                "start": round(s, 2),
                "end": round(e, 2),
                "lang": lang,
                "text": piece,
            }

    if log:
        elapsed = time.perf_counter() - t_start
        rtf = (elapsed / total_audio) if total_audio else 0.0
        print(f"[asr] {lang}: {seg_id} segments, {total_audio:.1f}s audio in "
              f"{elapsed:.1f}s  (x{rtf:.2f} real-time)")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def transcribe_all(wav_path, lang):
    """Return every segment at once (process-first version)."""
    return list(_iter_segments(wav_path, lang, log=True))


def transcribe_stream(wav_path, lang):
    """Yield segments chunk by chunk in time order (head-start version)."""
    yield from _iter_segments(wav_path, lang, log=True)


if __name__ == "__main__":
    import json
    import sys

    if len(sys.argv) < 3:
        print("usage: python asr.py <wav_path> <lang>")
        raise SystemExit(1)

    segments = transcribe_all(sys.argv[1], sys.argv[2])
    print(json.dumps(segments, ensure_ascii=False, indent=2))
