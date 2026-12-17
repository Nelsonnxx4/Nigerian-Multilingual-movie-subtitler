"""WER, CER and chrF."""

import re
import unicodedata
from collections import Counter


def normalize(text):
    """Lower case, NFC (tone marks), no punctuation, single spaces.
    Used for WER/CER so that capitals and commas are not counted as errors."""
    t = unicodedata.normalize("NFC", text or "").lower()
    t = re.sub(r"[^\w\s']", " ", t)          # keep letters (incl. ẹ ọ ṣ ɓ ɗ ƙ ƴ), digits, apostrophes
    return re.sub(r"\s+", " ", t).strip()


def edit_distance(ref, hyp):
    """Levenshtein distance between two sequences (lists of words or characters)."""
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        cur = [i] + [0] * len(hyp)
        for j, h in enumerate(hyp, 1):
            cur[j] = min(prev[j] + 1,               # deletion
                         cur[j - 1] + 1,            # insertion
                         prev[j - 1] + (r != h))    # substitution (0 if equal)
        prev = cur
    return prev[-1]


def wer_counts(ref, hyp):
    r, h = normalize(ref).split(), normalize(hyp).split()
    return edit_distance(r, h), len(r)


def cer_counts(ref, hyp):
    r, h = list(normalize(ref).replace(" ", "")), list(normalize(hyp).replace(" ", ""))
    return edit_distance(r, h), len(r)


def corpus_rate(pairs, counter):
    """Total errors / total reference length over all (ref, hyp) pairs."""
    errs = total = 0
    for ref, hyp in pairs:
        e, n = counter(ref, hyp)
        errs += e
        total += n
    return errs / total if total else float("nan")


def _char_ngrams(text, n):
    s = text.replace(" ", "")
    return Counter(s[i:i + n] for i in range(len(s) - n + 1))


def chrf(hyps, refs, n_max=6, beta=2.0):
    """Corpus chrF (0-100): n-gram statistics are summed over all lines first."""
    match = [0] * n_max
    hyp_tot = [0] * n_max
    ref_tot = [0] * n_max
    for h, r in zip(hyps, refs):
        h = unicodedata.normalize("NFC", h or "")
        r = unicodedata.normalize("NFC", r or "")
        for n in range(1, n_max + 1):
            hc, rc = _char_ngrams(h, n), _char_ngrams(r, n)
            match[n - 1] += sum((hc & rc).values())
            hyp_tot[n - 1] += sum(hc.values())
            ref_tot[n - 1] += sum(rc.values())
    precs, recs = [], []
    for n in range(n_max):
        if hyp_tot[n] and ref_tot[n]:
            precs.append(match[n] / hyp_tot[n])
            recs.append(match[n] / ref_tot[n])
    if not precs:
        return 0.0
    p, r = sum(precs) / len(precs), sum(recs) / len(recs)
    if p + r == 0:
        return 0.0
    b2 = beta * beta
    return 100 * (1 + b2) * p * r / (b2 * p + r)


def same_as_source(src, out, threshold=0.8):
    """True if a 'translation' is basically the source copied back (untranslated line)."""
    import difflib
    a, b = normalize(src).split(), normalize(out).split()
    if len(a) <= 2:
        return False
    return difflib.SequenceMatcher(None, a, b).ratio() >= threshold


def repeated_lines(texts):
    """How many lines are identical to the line before them."""
    return sum(1 for a, b in zip(texts, texts[1:]) if normalize(a) and normalize(a) == normalize(b))


_EN = set("""the a an and or but if so to of in on at for from with by about as is are was were be been being
am do does did have has had will would can could should may might must not no yes it its this that these those
i you he she we they me him her us them my your his our their what who when where why how which all some
any there here then than too very just now up out down off over again more most only also please come go
going get got know see say said tell think want like make take give let good well back one two time day
okay ok really don't i'm it's that's you're i'll i've can't won't didn't isn't let's""".split())


def english_share(text):
    w = normalize(text).split()
    return sum(x in _EN for x in w) / len(w) if w else 0.0


def not_translated(src_text, out_text, src, tgt):
    """Copied back, or still not in the target language (same rule as translate.py)."""
    if src == tgt:
        return False
    if same_as_source(src_text, out_text):
        return True
    w = normalize(out_text).split()
    if len(w) >= 4 and len(normalize(src_text).split()) > 2:
        share = english_share(out_text)
        if tgt == "en" and share < 0.2:
            return True
        if tgt != "en" and src == "en" and share > 0.5:
            return True
    return False
