"""Scores ASR and translation outputs against the reference data. Saves SubgroupD/evaluation/results.csv."""

import csv
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import (cer_counts, chrf, corpus_rate, not_translated, repeated_lines,  # noqa: E402
                     wer_counts)

ROOT = os.environ.get("SUBTITLER_ROOT", "/content/drive/MyDrive/subtitler")
TEST_LINES = f"{ROOT}/SubgroupB/Abdullahi_SubgroupB/test_lines.csv"
LOGS = f"{ROOT}/SubgroupB/logs"
OUT_DIR = f"{ROOT}/SubgroupD/evaluation"
NAMES = {"en": "English", "ha": "Hausa", "yo": "Yoruba"}


def _has_loop(text, run=10):
    """True if one word is repeated `run` or more times in a row (an ASR decoding loop)."""
    words = text.lower().split()
    count = 1
    for a, b in zip(words, words[1:]):
        count = count + 1 if a == b else 1
        if count >= run:
            return True
    return False


def load_test_lines(path=TEST_LINES):
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def asr_scores(rows):
    """WER and CER of the raw ASR against Abdullahi's verified text, per language."""
    results = []
    for lang in ("en", "ha", "yo"):
        lines = [r for r in rows if r["language_code"] == lang]
        verified = [r for r in lines if r["verified_clean_text"].strip()]
        if not verified:
            results.append({"stage": "ASR", "item": NAMES[lang], "metric": "WER / CER",
                            "value": "not measured",
                            "note": f"{len(lines)} lines, none verified yet (needs a fluent reviewer)"})
            continue
        pairs = [(r["verified_clean_text"], r["asr_text"]) for r in verified]
        wer = corpus_rate(pairs, wer_counts)
        cer = corpus_rate(pairs, cer_counts)
        wrong = sum(1 for ref, hyp in pairs if wer_counts(ref, hyp)[0] > 0)
        results.append({"stage": "ASR", "item": NAMES[lang], "metric": "WER",
                        "value": f"{wer:.1%}", "note": f"{len(pairs)} verified lines; {wrong} with at least one error"})
        results.append({"stage": "ASR", "item": NAMES[lang], "metric": "CER",
                        "value": f"{cer:.1%}", "note": f"{len(pairs)} verified lines"})
        # A decoding loop ("dari dari dari ..." x100) adds ~100 insertions on its own.
        # Report the score without such lines too, so one broken line does not hide the rest.
        loops = [i for i, (_, hyp) in enumerate(pairs) if _has_loop(hyp)]
        if loops:
            rest = [p for i, p in enumerate(pairs) if i not in loops]
            results.append({"stage": "ASR", "item": NAMES[lang], "metric": "WER without loop lines",
                            "value": f"{corpus_rate(rest, wer_counts):.1%}",
                            "note": f"{len(loops)} line(s) where the model repeated one word over and over "
                                    f"(segment {', '.join(verified[i]['segment_id'] for i in loops)})"})
            results.append({"stage": "ASR", "item": NAMES[lang], "metric": "CER without loop lines",
                            "value": f"{corpus_rate(rest, cer_counts):.1%}", "note": ""})
    return results


def references_by_pair(rows):
    """{(src, tgt): {segment_id: reference translation}} from test_lines.csv."""
    refs = {}
    for r in rows:
        if r["target_language_code"] and r["reference_translation"].strip():
            key = (r["language_code"], r["target_language_code"])
            refs.setdefault(key, {})[int(r["segment_id"])] = r["reference_translation"]
    return refs


def translation_scores(rows, logs=LOGS):
    """chrF for every translation output in logs/ that has a matching reference."""
    refs = references_by_pair(rows)
    results = []
    for path in sorted(glob.glob(f"{logs}/*_to_*.json")):
        name = os.path.basename(path)
        try:
            segs = json.load(open(path, encoding="utf-8"))
        except (ValueError, OSError):
            continue
        if not segs or "orig_text" not in segs[0]:
            continue
        m = re.search(r"_([a-z]{2})_to_([a-z]{2})", name)
        if not m:
            continue
        src, tgt = m.group(1), m.group(2)
        texts = [s["text"] for s in segs]
        untranslated = sum(not_translated(s["orig_text"], s["text"], src, tgt) for s in segs)
        repeats = repeated_lines(texts)
        ref = refs.get((src, tgt))
        if ref:
            matched = [(s["text"], ref[s["id"]]) for s in segs if s.get("id") in ref]
            ok = [(h, r) for (h, r), s in zip(matched, [s for s in segs if s.get("id") in ref])
                  if not not_translated(s["orig_text"], s["text"], src, tgt)]
            score = chrf([h for h, _ in matched], [r for _, r in matched])
            score_ok = chrf([h for h, _ in ok], [r for _, r in ok]) if ok else float("nan")
            value = f"{score:.1f}"
            note = (f"{len(matched)} lines vs Abdullahi's reference; {score_ok:.1f} on the {len(ok)} "
                    f"lines that were actually translated")
        else:
            value = "no reference"
            note = "no reference translation for this pair yet"
        results.append({"stage": "Translation", "item": f"{NAMES.get(src, src)} -> {NAMES.get(tgt, tgt)} ({name})",
                        "metric": "chrF", "value": value, "note": note})
        results.append({"stage": "Translation", "item": f"{NAMES.get(src, src)} -> {NAMES.get(tgt, tgt)} ({name})",
                        "metric": "failed lines", "value": f"{untranslated} untranslated, {repeats} repeated",
                        "note": f"out of {len(segs)} lines"})
    return results


def speed_scores(logs=LOGS):
    path = f"{logs}/step8_summary.csv"
    if not os.path.exists(path):
        return []
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    out = []
    for r in rows:
        size = r.get("batch_size")
        val = r.get("s_per_audio_s") or r.get("seconds_per_audio_second") or ""
        out.append({"stage": "Speed", "item": f"Translation, batch size {size}", "metric": "s per s of audio",
                    "value": val, "note": "Ire's Step 8 test, Colab T4"})
    return out


def main():
    rows = load_test_lines()
    results = asr_scores(rows) + translation_scores(rows) + speed_scores()
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(f"{OUT_DIR}/results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["stage", "item", "metric", "value", "note"])
        w.writeheader()
        w.writerows(results)
    for r in results:
        print(f"{r['stage']:<12} {r['item']:<55} {r['metric']:<18} {r['value']:<28} {r['note']}")
    print(f"\nSaved {OUT_DIR}/results.csv")
    return results


if __name__ == "__main__":
    main()
