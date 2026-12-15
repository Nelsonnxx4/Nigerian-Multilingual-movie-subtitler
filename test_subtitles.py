"""Quick tests for subtitles.py — run with:  python test_subtitles.py"""
import tempfile
import unicodedata
from pathlib import Path

import subtitles as S

LONG = ("Ẹ káàbọ̀ sí ìlú wa. A ti ń retí yín fún ìgbà pípẹ́, nítorí pé ẹ ṣe pàtàkì "
        "sí wa gan-an. Ẹ jọ̀wọ́ ẹ jókòó, kí ẹ sì jẹun díẹ̀ kí a tó bẹ̀rẹ̀ ìpàdé náà.")


def test_long_segment_is_split():
    cues = S.build_cues([{"id": 1, "start": 10.0, "end": 25.0, "lang": "yo", "text": LONG}])
    assert len(cues) >= 3, cues
    assert not S.check_cues(cues), S.check_cues(cues)
    assert all(len(c["text"].split("\n")) <= 2 for c in cues)


def test_overlap_short_and_video_end():
    segs = [
        {"id": 1, "start": 0.0, "end": 2.3, "lang": "ha", "text": "Ina kwana? Lafiya ƙalau."},
        {"id": 2, "start": 2.0, "end": 2.4, "lang": "ha", "text": "Ɗan uwana!"},   # overlaps, too short
        {"id": 3, "start": 5.0, "end": 5.3, "lang": "ha", "text": "Ɓera."},        # too short, room after
        {"id": 4, "start": 9.5, "end": 12.0, "lang": "ha", "text": "Sai anjima."},  # runs past the video
    ]
    cues = S.build_cues(segs, video_end=10.0)
    assert not S.check_cues(cues, video_end=10.0), S.check_cues(cues, 10.0)
    assert cues[-1]["end"] <= 10.0


def test_loop_is_collapsed():
    cues = S.to_cues({"start": 0, "end": 9, "text": "kai " * 40 + "haba"})
    assert "…" in cues[0]["text"] and len(" ".join(c["text"] for c in cues)) < 40


def test_live_cues_respect_previous():
    first = S.to_cues({"start": 0.0, "end": 3.0, "text": "Hello there."})
    nxt = S.to_cues({"start": 2.9, "end": 6.0, "text": "How far?"}, prev_end=first[-1]["end"])
    assert nxt[0]["start"] >= first[-1]["end"] + S.GAP - 1e-9


def test_file_formats_utf8():
    cues = S.build_cues([{"start": 62.5, "end": 65.0, "text": "Ọ̀rọ̀ <b> & ɗa ƙwarai ụ̀lọ"}])
    with tempfile.TemporaryDirectory() as d:
        srt, vtt = S.save_files(cues, "demo.yo", d)
        s, v = srt.read_text(encoding="utf-8"), vtt.read_text(encoding="utf-8")
        assert srt.name == "demo.yo.srt" and vtt.name == "demo.yo.vtt"
        assert "00:01:02,500 --> 00:01:05,000" in s and unicodedata.normalize("NFC", "Ọ̀rọ̀") in s and "ƙwarai" in s
        assert v.startswith("WEBVTT\n\n") and "00:01:02.500 --> 00:01:05.000" in v
        assert "&lt;b&gt; &amp;" in v


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
