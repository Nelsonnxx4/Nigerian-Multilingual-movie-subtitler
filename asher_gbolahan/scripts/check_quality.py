"""
tools/check_quality.py — Aiwansoba Eric.

Spot-check ASR output against Abdullahi Labaran's reference transcript and note
the common error types (missing tone marks, names, Pidgin words) so Subgroup B's
cleanup knows what to fix. This is a quick sanity check, not the formal
evaluation (that is Member 6's evaluate.py).

Usage:
  python tools/check_quality.py <asr_segments.json> <reference.txt|.json>

The reference may be plain text or a list of segments in the shared format.
"""

import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def _load_text(path):
    path = Path(path)
    raw = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        data = json.loads(raw)
        return " ".join(seg.get("text", "") for seg in data)
    return raw


def _norm(text):
    """Lowercase, strip punctuation, collapse spaces (keep diacritics)."""
    text = text.lower()
    text = re.sub(r"[^\w\sàáèéìíòóùúẹọṣń/]", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def _strip_marks(text):
    """Remove combining tone/diacritic marks (to measure tone-mark loss)."""
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def main():
    if len(sys.argv) < 3:
        print("usage: python tools/check_quality.py <asr.json> <reference.txt|.json>")
        raise SystemExit(1)

    from jiwer import cer, wer

    hyp = _norm(_load_text(sys.argv[1]))
    ref = _norm(_load_text(sys.argv[2]))

    w = wer(ref, hyp)
    c = cer(ref, hyp)

    print("\n================ QUALITY SPOT-CHECK ================")
    print(f"reference words : {len(ref.split())}")
    print(f"hypothesis words: {len(hyp.split())}")
    print(f"WER : {w:6.1%}   (word error rate)")
    print(f"CER : {c:6.1%}   (character error rate, tone-mark sensitive)")

    # Tone-mark loss: how much error disappears once marks are ignored.
    c_stripped = cer(_strip_marks(ref), _strip_marks(hyp))
    gap = c - c_stripped
    print(f"CER without tone marks : {c_stripped:6.1%}  "
          f"(tone-mark loss accounts for ~{max(gap, 0):.1%})")

    # Surface words in the reference the ASR missed entirely (names, Pidgin...).
    ref_words = set(ref.split())
    hyp_words = set(hyp.split())
    missed = sorted(ref_words - hyp_words)
    print(f"\nwords in reference not produced by ASR ({len(missed)}):")
    print("  " + ", ".join(missed[:40]) + (" ..." if len(missed) > 40 else ""))
    print("note for Subgroup B: check the above for names, tone marks and "
          "Pidgin spellings.")
    print("===================================================")


if __name__ == "__main__":
    main()
