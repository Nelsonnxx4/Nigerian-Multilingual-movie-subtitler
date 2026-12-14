"""
tools/time_clip.py — Aiwansoba Eric.

Measure how long transcribe_all takes on one clip and print the headline number
to send Surrayyah Abubakar: total processing seconds for a ~5-minute clip on a
free Colab T4. That decides how long the head start must be.

Usage:  python tools/time_clip.py audio/yo_news_01.wav yo
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from asr import transcribe_all                                       # noqa: E402
from config import SAMPLE_RATE                                       # noqa: E402


def _audio_seconds(wav_path):
    import librosa
    return librosa.get_duration(path=str(wav_path))


def main():
    if len(sys.argv) < 3:
        print("usage: python tools/time_clip.py <wav_path> <lang>")
        raise SystemExit(1)

    wav_path, lang = sys.argv[1], sys.argv[2]
    audio_s = _audio_seconds(wav_path)

    t0 = time.perf_counter()
    segments = transcribe_all(wav_path, lang)
    elapsed = time.perf_counter() - t0

    rtf = elapsed / audio_s if audio_s else 0.0
    per_5min = rtf * 300
    print("\n================ TIMING FOR SURRAYYAH ================")
    print(f"clip            : {wav_path}  ({lang})")
    print(f"audio length    : {audio_s:6.1f} s")
    print(f"processing time : {elapsed:6.1f} s  ({len(segments)} segments)")
    print(f"real-time factor: x{rtf:4.2f}  (processing / audio)")
    print(f"=> est. for a 5-minute clip: {per_5min:6.1f} s "
          f"(~{per_5min/60:.1f} min) on this GPU")
    print(f"=> suggested head start: >= {per_5min * 0.25:5.0f} s "
          "(a quarter of the clip, tune after a full run)")
    print("=====================================================")


if __name__ == "__main__":
    main()
