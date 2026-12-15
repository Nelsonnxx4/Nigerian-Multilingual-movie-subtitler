"""N-ATLaS translation for the pipeline (from Ire's notebook): translate_all / translate_stream."""

import csv
import difflib
import os
import re
import time
import unicodedata

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
ROOT = os.environ.get("SUBTITLER_ROOT", "/content/drive/MyDrive/subtitler")
_MODEL_CANDIDATES = [f"{ROOT}/SubgroupB/models/N-ATLaS.Q4_K_M.gguf",   # where Ire's notebook saved it
                     f"{ROOT}/models/N-ATLaS.Q4_K_M.gguf"]
MODEL_PATH = os.environ.get("NATLAS_MODEL") or next(
    (p for p in _MODEL_CANDIDATES if os.path.exists(p)), _MODEL_CANDIDATES[0])
GLOSSARY_PATHS = [
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "glossary.csv"),
    f"{ROOT}/SubgroupB/Abdullahi_SubgroupB/glossary.csv",
]

LANG = {"en": "Nigerian English", "yo": "Yoruba", "ha": "Hausa"}
BATCH = 5              # chosen in Ire's Step 8 test (5, 10, 15)
CTX = 2                # context lines before and after each batch
TEMPERATURE = 0        # same input -> same output
REPEAT_PENALTY = 1.15  # NEW: discourages repeating earlier text
LINE_RETRIES = 2        # single-line retries for untranslated / repeated lines
SAME_RATIO = 0.80      # output this similar to the input counts as "not translated"

stats = {"ok": 0, "retried": 0, "fallback_lines": 0,
         "line_retries": 0, "fixed_by_retry": 0, "still_flagged": 0}
batch_log = []
_llm = None


# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------
def load_model(path=MODEL_PATH, n_ctx=8192, n_gpu_layers=-1, verbose=False):
    """Load N-ATLaS once onto the GPU (about a minute on a Colab T4)."""
    global _llm
    if _llm is None:
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"N-ATLaS model not found at {path}. Run Part 1.3 of Ire's notebook once to download it.")
        from llama_cpp import Llama
        _llm = Llama(model_path=path, n_gpu_layers=n_gpu_layers, n_ctx=n_ctx, verbose=verbose)
    return _llm


# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------
def normalize_text(t):
    """NFC for tone marks, a space after punctuation, single spaces."""
    t = unicodedata.normalize("NFC", t or "")
    t = re.sub(r"([.!?,;:])(?=[^\W\d_])", r"\1 ", t)
    return re.sub(r"\s+", " ", t).strip()


def collapse_loops(t, keep=2, limit=3):
    """'dari dari dari dari dari' -> 'dari dari...' (ASR loop, not real speech)."""
    words, out, i = t.split(), [], 0
    key = lambda w: w.strip(".,!?;:\"'").lower()
    while i < len(words):
        j = i
        while j < len(words) and key(words[j]) == key(words[i]):
            j += 1
        out += words[i:i + keep] + ["..."] if j - i > limit else words[i:j]
        i = j
    return " ".join(out).replace(" ...", "...")


def _words(t):
    return [w.strip(".,!?;:\"'()").lower() for w in t.split() if w.strip(".,!?;:\"'()")]


def looks_repetitive(text, prev_text=""):
    """Same as the previous line, or one word pair repeated 3+ times (Ire's rule)."""
    words = _words(text)
    pairs = [words[i] + " " + words[i + 1] for i in range(len(words) - 1)]
    same_as_prev = bool(words) and text.strip().lower() == prev_text.strip().lower()
    return same_as_prev or (bool(pairs) and max(pairs.count(p) for p in pairs) >= 3)


# common English words, used to tell if a line is in English
_EN = set("""the a an and or but if so to of in on at for from with by about as is are was were be been being
am do does did have has had will would can could should may might must not no yes it its this that these those
i you he she we they me him her us them my your his our their what who when where why how which all some
any there here then than too very just now up out down off over again more most only also please come go
going get got know see say said tell think want like make take give let good well back one two time day
okay ok really don't i'm it's that's you're i'll i've can't won't didn't isn't let's""".split())


def english_share(text):
    w = _words(text)
    return sum(x in _EN for x in w) / len(w) if w else 0.0


def looks_untranslated(src_line, out_line, src, tgt):
    """True if src != tgt and the output is the input copied back, or is still not in the target language.
    The second check catches lines the model reworded but left in the source language."""
    if src == tgt:
        return False
    a, b = _words(src_line), _words(out_line)
    if len(a) <= 2 or len(b) <= 2:        # "Fatima!" or "Hmm" can legitimately stay the same
        return False
    if difflib.SequenceMatcher(None, a, b).ratio() >= SAME_RATIO:
        return True
    if len(b) >= 4:
        share = english_share(out_line)
        if tgt == "en" and share < 0.2:   # should be English, but hardly any English words
            return True
        if tgt != "en" and src == "en" and share > 0.5:   # should be Yoruba/Hausa, but mostly English
            return True
    return False


# ---------------------------------------------------------------------------
# Glossary (Abdullahi)
# ---------------------------------------------------------------------------
_glossary = None


def load_glossary(path=None):
    global _glossary
    if _glossary is not None and path is None:
        return _glossary
    rows = []
    for p in ([path] if path else GLOSSARY_PATHS):
        if p and os.path.exists(p):
            with open(p, encoding="utf-8-sig") as f:
                rows = list(csv.DictReader(f))
            break
    _glossary = rows
    return rows


def glossary_terms(lines):
    """Approved spellings that appear in these lines and must not be translated."""
    text = " " + " ".join(lines).lower() + " "
    keep = []
    for r in load_glossary():
        term = (r.get("term_as_heard") or "").strip()
        if term and (r.get("do_not_translate") or "").strip().lower() == "yes":
            if re.search(r"(?<!\w)" + re.escape(term.lower()) + r"(?!\w)", text):
                keep.append((r.get("approved_spelling") or term).strip())
    return sorted(set(keep))


# ---------------------------------------------------------------------------
# Prompt (Ire's prompt, plus the glossary line and a stronger "translate" rule)
# ---------------------------------------------------------------------------
def build_messages(lines, before, after, src, tgt):
    if src == tgt:
        task = (
            f"The lines are in {LANG[src]}. Do NOT translate. "
            "These lines come from automatic speech recognition, so they contain mistakes. "
            "Correct misheard or misspelled words, wrong homophones, missing tone marks (Yoruba), "
            "missing special letters (Hausa: ɓ ɗ ƙ ƴ) and missing punctuation, "
            f"and keep the language as {LANG[src]}. "
            "Nigerian Pidgin is NOT a mistake: words like dey, wetin, abeg, na, don, no fit, sef, "
            "wahala and sabi are correct and must stay exactly as written. Never convert Pidgin into standard English. "
            "Only copy a line unchanged if it has no mistakes.\n"
            "Examples:\n"
            "'1. i will meet you at de station' becomes '1. I will meet you at the station.'\n"
            "'2. he went too the market' becomes '2. He went to the market.'\n"
            "'3. abeg wetin dey happen for here' becomes '3. Abeg, wetin dey happen for here?' "
            "(Pidgin kept, only punctuation fixed).\n"
            "'4. i no fit come, my body dey hurt me' becomes '4. I no fit come, my body dey hurt me.' "
            "(Pidgin kept, nothing else to fix).\n"
        )
    else:
        task = (
            f"Translate every numbered line from {LANG[src]} into {LANG[tgt]}. "
            f"Every output line MUST be written in {LANG[tgt]}; never copy the {LANG[src]} line back. "
            "Fix obvious speech-recognition errors in ordinary words only. "
            "Write the result with the correct tone marks (Yoruba) or special letters (Hausa: ɓ ɗ ƙ ƴ). "
        )
    system = (
        "You are a subtitle editor and translator. " + task +
        "The lines come from speech recognition and may mix languages (for example English phrases inside Yoruba); "
        "keep that mixing natural. "
        "Always process every line, even if the recognition is poor or you are unsure: give your best result. "
        "Only if a line has no recognisable words at all, copy it unchanged. "
        "Never add information that is not in the line. "
        "IMPORTANT: personal names (people, places, brands) must be copied EXACTLY as written, "
        "even if they look like ordinary words in the target language. Never translate, replace or respell a name. "
        "Output ONLY the resulting lines, numbered with the same numbers, one per input line. "
        "No explanations, no extra lines, no notes.\n\n"
        "Example of the name rule: the input '1. Emeka, come here now.' must keep 'Emeka' unchanged "
        "in the output, whatever the target language."
    )
    terms = glossary_terms(lines)
    if terms:
        system += "\nKeep these names and terms exactly as written: " + ", ".join(terms) + "."
    numbered = "\n".join(f"{i + 1}. {t}" for i, t in enumerate(lines))
    user = (
        f"Context before (for understanding only, do NOT output):\n{chr(10).join(before) or '(none)'}\n\n"
        f"Lines to process:\n{numbered}\n\n"
        f"Context after (for understanding only, do NOT output):\n{chr(10).join(after) or '(none)'}"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def run_batch(lines, before, after, src, tgt):
    """One call to N-ATLaS. Returns the raw reply, or '' if it was cut off."""
    llm = load_model()
    t0 = time.time()
    budget = min(3000, max(256, 2 * sum(len(l) for l in lines)))
    out = llm.create_chat_completion(
        messages=build_messages(lines, before, after, src, tgt),
        temperature=TEMPERATURE,
        repeat_penalty=REPEAT_PENALTY,
        max_tokens=budget,
    )
    choice = out["choices"][0]
    cut = choice.get("finish_reason") == "length"
    batch_log.append({"lines": len(lines), "seconds": round(time.time() - t0, 2), "cut_off": cut})
    return "" if cut else choice["message"]["content"]


def parse_numbered(text, n):
    """List of n lines from a '1. ...' reply, or None if numbers/count are wrong."""
    pairs = []
    for line in (text or "").splitlines():
        m = re.match(r"^\s*(\d+)[\.\)]\s*(.+?)\s*$", line)
        if m:
            pairs.append((int(m.group(1)), m.group(2)))
    if [p[0] for p in pairs] == list(range(1, n + 1)):
        return [p[1] for p in pairs]
    return None


# ---------------------------------------------------------------------------
# One batch: try, split-and-retry, fallback (Ire), then per-line checks (NEW)
# ---------------------------------------------------------------------------
def _batch_once(lines, before, after, src, tgt, generate):
    result = parse_numbered(generate(lines, before, after, src, tgt), len(lines))
    if result is not None:
        stats["ok"] += 1
        return result
    if len(lines) == 1:
        stats["fallback_lines"] += 1
        return list(lines)
    stats["retried"] += 1
    mid = len(lines) // 2
    out = []
    for part, b, a in ((lines[:mid], before, lines[mid:mid + 2]),
                       (lines[mid:], lines[max(0, mid - 2):mid], after)):
        r = parse_numbered(generate(part, b, a, src, tgt), len(part))
        if r is None:
            stats["fallback_lines"] += len(part)
        out.extend(r if r is not None else part)
    return out


def _bad(i, lines, result, prev_out, src, tgt):
    if looks_untranslated(lines[i], result[i], src, tgt):
        return "untranslated"
    prev = result[i - 1] if i > 0 else prev_out
    # repeated output for a source line that is NOT itself a repeat
    if prev and result[i].strip().lower() == prev.strip().lower() \
            and lines[i].strip().lower() != (lines[i - 1] if i > 0 else "").strip().lower():
        return "repetitive"
    return ""


def translate_batch(lines, before, after, src, tgt, generate=None, prev_out=""):
    """Returns (texts, flags) for one batch."""
    generate = generate or run_batch
    result = _batch_once(lines, before, after, src, tgt, generate)
    flags = [_bad(i, lines, result, prev_out, src, tgt) for i in range(len(lines))]
    for i, f in enumerate(flags):
        tries = 0
        while f and tries < LINE_RETRIES:
            tries += 1
            stats["line_retries"] += 1
            b = (before + lines)[max(0, len(before) + i - CTX):len(before) + i]
            a = (lines + after)[i + 1:i + 1 + CTX]
            r = parse_numbered(generate([lines[i]], b, a, src, tgt), 1)
            if r is not None:
                result[i] = r[0]
                f = _bad(i, lines, result, prev_out, src, tgt)
                if not f:
                    stats["fixed_by_retry"] += 1
        flags[i] = f
        if f:
            stats["still_flagged"] += 1
    return result, flags


# ---------------------------------------------------------------------------
# Public functions
# ---------------------------------------------------------------------------
def check_langs(src, tgt):
    if not isinstance(tgt, str) or tgt not in LANG or src not in LANG:
        raise ValueError(f"src and tgt must each be one of {list(LANG)}; got src={src!r}, tgt={tgt!r}")


def _prep(seg):
    return collapse_loops(normalize_text(seg["text"]))


def _finish(seg, text, flag, tgt):
    return {**seg, "text": unicodedata.normalize("NFC", text), "lang": tgt,
            "orig_text": seg["text"], "flag": flag}


def translate_all(segments, src, tgt, cleanup=True, generate=None):
    """Translate (or clean up, if src == tgt) a whole list of segments."""
    check_langs(src, tgt)
    segments = list(segments)
    if src == tgt and not cleanup:
        return [dict(s) for s in segments]
    texts = [_prep(s) for s in segments]
    out, flags = [], []
    for i in range(0, len(texts), BATCH):
        r, f = translate_batch(texts[i:i + BATCH], texts[max(0, i - CTX):i],
                               texts[i + BATCH:i + BATCH + CTX], src, tgt, generate,
                               prev_out=out[-1] if out else "")
        out += r
        flags += f
    return [_finish(s, t, f, tgt) for s, t, f in zip(segments, out, flags)]


def translate_stream(segments, src, tgt, cleanup=True, generate=None):
    """Same output as translate_all, but yields each batch as soon as it is ready."""
    check_langs(src, tgt)
    if src == tgt and not cleanup:
        for s in segments:
            yield dict(s)
        return
    segs, texts, done = [], [], 0
    last = [""]

    def emit(lo, hi):
        r, f = translate_batch(texts[lo:hi], texts[max(0, lo - CTX):lo], texts[hi:hi + CTX],
                               src, tgt, generate, prev_out=last[0])
        last[0] = r[-1] if r else last[0]
        for s, t, fl in zip(segs[lo:hi], r, f):
            yield _finish(s, t, fl, tgt)

    for seg in segments:
        segs.append(seg)
        texts.append(_prep(seg))
        while len(texts) >= done + BATCH + CTX:
            yield from emit(done, done + BATCH)
            done += BATCH
    while done < len(texts):
        hi = min(done + BATCH, len(texts))
        yield from emit(done, hi)
        done = hi


def reset_stats():
    for k in stats:
        stats[k] = 0
    batch_log.clear()
