"""
smoke_test.py — Subgroup A end-to-end check (Asher + Eric).

Runs the whole Subgroup A path on ONE input and prints the JSON hand-off that
goes to Ire David in Subgroup B:

    video/audio --audio.py--> 16 kHz wav --vad.py--> chunks --asr.py--> segments

Usage:
  python smoke_test.py <video_or_wav> <lang>        # full transcribe_all
  python smoke_test.py <video_or_wav> <lang> stream # head-start generator

Examples:
  python smoke_test.py clips/yo_news_01.mp4 yo
  python smoke_test.py audio/yo_news_01.wav yo stream
"""

import json
import sys
from pathlib import Path

from asr import transcribe_all, transcribe_stream
from audio import extract_audio
from config import LANGUAGES
from vad import get_chunks


def _ensure_wav(path):
    """If given a video, extract audio first; a .wav passes straight through."""
    path = Path(path)
    if path.suffix.lower() == ".wav":
        return path
    print(f"[1/3] extracting audio from {path.name} ...")
    wav = extract_audio(path)
    print(f"      -> {wav}")
    return wav


def main():
    if len(sys.argv) < 3:
        print("usage: python smoke_test.py <video_or_wav> <lang> [stream]")
        raise SystemExit(1)

    src, lang = sys.argv[1], sys.argv[2]
    mode = sys.argv[3] if len(sys.argv) > 3 else "all"
    if lang not in LANGUAGES:
        print(f"lang must be one of {LANGUAGES}")
        raise SystemExit(1)

    wav = _ensure_wav(src)

    print("[2/3] segmenting with Silero VAD ...")
    chunks = get_chunks(wav)
    print(f"      -> {len(chunks)} chunks "
          f"(longest {max((c['end'] - c['start'] for c in chunks), default=0):.1f}s)")

    print(f"[3/3] transcribing ({mode}) ...")
    if mode == "stream":
        segments = []
        for seg in transcribe_stream(wav, lang):
            segments.append(seg)
            print(f"      stream> [{seg['start']:.2f}-{seg['end']:.2f}] "
                  f"{seg['text']}")
    else:
        segments = transcribe_all(wav, lang)

    print("\n================ HAND-OFF JSON (-> Subgroup B) ================")
    print(json.dumps(segments, ensure_ascii=False, indent=2))

    # Validate the shared contract before handing off.
    ok = all(
        set(s) >= {"id", "start", "end", "lang", "text"}
        and s["lang"] == lang and s["end"] >= s["start"]
        for s in segments
    )
    print(f"\ncontract check: {'PASS' if ok else 'FAIL'} "
          f"({len(segments)} segments, all in shared format)")


if __name__ == "__main__":
    main()
