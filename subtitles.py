"""
subtitles.py — Subgroup D, subtitle and timing engineer (Aroniyo Favour).

Turns segments from Subgroup B into subtitles people can read in time and
saves them as files any player can open (.srt and .vtt, UTF-8).

Input (shared hand-off format, times in seconds from the start of the video):
    [{"id": 1, "start": 12.48, "end": 15.92, "lang": "ha",
      "text": "...", "source_text": "..."}]
Only "start", "end" and "text" are needed; "lang" names the output files.

Public functions
    to_cues(segment, prev_end=None, video_end=None)
        One segment -> list of {"start", "end", "text"} for the live player
        (head-start version, used by Okewu Jeremiah and Oryiman).
    build_cues(segments, video_end=None)
        All segments of a video -> one clean list of cues (whole-video version).
    save_files(cues, base_name, out_dir=None)
        Writes <base_name>.srt and <base_name>.vtt; base_name is "<video>.<lang>".
    make_subtitles(segments, video_path, lang=None, out_dir=None)
        Convenience for pipeline.py: build cues and save both files.
    check_cues(cues)
        Lists every place a cue breaks a reading rule (used in testing).
    mux_command(video_path, tracks, out_path)
        FFmpeg command that puts all language tracks into one .mkv for VLC.

Reading rules come from config.py (SUB_* values). Based on Aiwansoba Eric's
make_subtitles.py (Subgroup A, 5 Dec), extended with the agreed rules.

Command line:
    python subtitles.py <segments.json> --video <clip.mp4> [--out DIR]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import unicodedata
from pathlib import Path

if __package__:
    from . import config
else:
    import config  # Standalone CLI


def _cfg(name, default):
    return getattr(config, name, default) if config is not None else default


MAX_LINES = _cfg("SUB_MAX_LINES", 2)
MAX_LINE = _cfg("SUB_MAX_LINE_CHARS", 42)
MIN_DUR = _cfg("SUB_MIN_DURATION_S", 1.0)
MAX_DUR = _cfg("SUB_MAX_DURATION_S", 7.0)
MAX_CPS = _cfg("SUB_MAX_CPS", 17.0)
GAP = _cfg("SUB_GAP_S", 0.1)
MAX_EARLY = _cfg("SUB_MAX_EARLY_S", 0.5)
MAX_DELAY = _cfg("SUB_MAX_DELAY_S", 4.0)
LOOP_MAX = _cfg("SUB_LOOP_MAX_REPEATS", 3)
TRACK_LANG = _cfg("SUB_TRACK_LANG", {"en": "eng", "yo": "yor", "ig": "ibo", "ha": "hau"})
LANG_NAMES = _cfg("LANGUAGE_NAMES", {"en": "Nigerian English", "yo": "Yoruba",
                                     "ig": "Igbo", "ha": "Hausa"})
MAX_CUE = MAX_LINE * MAX_LINES  # characters that fit in one subtitle


# ---------------------------------------------------------------------------
# 1. Text clean-up (safe for tone marks and Hausa hooked letters)
# ---------------------------------------------------------------------------
def clean(text: str) -> str:
    """Tidy one segment's text without changing its words.

    * NFC normalisation, so a tone mark stored as two code points shows as one
      letter in every player (Yoruba ẹ́, Igbo ụ̀; Hausa ƙ ɗ ɓ are untouched).
    * Collapse whitespace and line breaks; remove the SRT arrow "-->".
    * Put a space after . ! ? when the model glued two sentences ("later.it").
    * Cut a speech-model loop (one word repeated many times) to 3 words + "…".
    """
    text = unicodedata.normalize("NFC", text or "")
    text = text.replace("-->", "→")
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"([!?])\.(?=\s|$)", r"\1", text)        # "fire?." -> "fire?"
    text = re.sub(r"([.!?])(?=[^\s\d\"')\].!?…,;:])", r"\1 ", text)
    words, out, i = text.split(" "), [], 0
    while i < len(words):
        j = i
        key = words[i].strip(",.!?").lower()
        while j < len(words) and words[j].strip(",.!?").lower() == key:
            j += 1
        if j - i > LOOP_MAX and key:
            out += words[i:i + LOOP_MAX] + ["…"]
        else:
            out += words[i:j]
        i = j
    return " ".join(out).replace(" …", "…").strip()


# ---------------------------------------------------------------------------
# 2. Splitting a segment into subtitle-sized pieces
# ---------------------------------------------------------------------------
_STRONG = ".!?…"
_WEAK = ",;:"


def _break_penalty(word: str) -> int:
    """How bad it is to end a subtitle after this word (punctuation first)."""
    if word and word[-1] in _STRONG:
        return 0
    if word and word[-1] in _WEAK:
        return 120
    return 400


def _fits_lines(words: list[str]) -> bool:
    """True if these words can be shown in MAX_LINES lines of MAX_LINE chars."""
    lines, cur = 1, -1
    for w in words:  # greedy fill is optimal for "fits in N lines?"
        if cur + 1 + len(w) <= MAX_LINE:
            cur += 1 + len(w)
        else:
            lines, cur = lines + 1, len(w)
            if len(w) > MAX_LINE or lines > MAX_LINES:
                return False
    return True


def _split_words(words: list[str], k: int) -> list[str] | None:
    """Best split of words into exactly k pieces, each <= MAX_CUE characters.

    Pieces should be close to equal length and end at punctuation where
    possible. Returns None if no split into k pieces fits.
    """
    n = len(words)
    if k > n:
        return None
    lens = [len(w) for w in words]
    total = sum(lens) + n - 1
    target = total / k
    pre = [0]
    for L in lens:
        pre.append(pre[-1] + L)

    def plen(a, b):  # characters of words[a:b] joined by spaces
        return pre[b] - pre[a] + (b - a - 1)

    INF = float("inf")
    best = [[INF] * (n + 1) for _ in range(k + 1)]
    back = [[-1] * (n + 1) for _ in range(k + 1)]
    best[0][0] = 0.0
    for p in range(1, k + 1):
        for b in range(p, n + 1):
            for a in range(p - 1, b):
                if best[p - 1][a] == INF:
                    continue
                L = plen(a, b)
                if L > MAX_CUE or not _fits_lines(words[a:b]):
                    continue
                cost = best[p - 1][a] + (L - target) ** 2
                if b < n:
                    cost += _break_penalty(words[b - 1])
                if cost < best[p][b]:
                    best[p][b], back[p][b] = cost, a
    if best[k][n] == INF:
        return None
    pieces, b = [], n
    for p in range(k, 0, -1):
        a = back[p][b]
        pieces.append(" ".join(words[a:b]))
        b = a
    return pieces[::-1]


def split_text(text: str, duration: float) -> list[str]:
    """Split text into the fewest pieces that respect length and duration.

    A piece must fit in 2 lines of 42 characters, and a long segment (for
    example 15 s) is cut so that no piece needs more than 7 s on screen.
    """
    words = [w for w in text.split(" ") if w]
    if not words:
        return []
    need = max(1, math.ceil(len(text) / MAX_CUE), math.ceil(duration / MAX_DUR))
    for k in range(min(need, len(words)), len(words) + 1):
        pieces = _split_words(words, k)
        if pieces:
            return pieces
    # a single "word" longer than 84 characters: hard-cut it
    return [text[i:i + MAX_CUE] for i in range(0, len(text), MAX_CUE)]


def two_lines(text: str) -> str:
    """Break a subtitle into two lines near the middle, at a space."""
    if len(text) <= MAX_LINE:
        return text
    spaces = [i for i, ch in enumerate(text) if ch == " "]
    if not spaces:
        return text

    def score(i):
        longest = max(i, len(text) - i - 1)
        bonus = -2 if text[i - 1] in _STRONG + _WEAK else 0  # after punctuation
        return (longest > MAX_LINE, longest + bonus)

    i = min(spaces, key=score)
    return text[:i] + "\n" + text[i + 1:]


# ---------------------------------------------------------------------------
# 3. Cues for one segment (live player) and for a whole video
# ---------------------------------------------------------------------------
def to_cues(segment: dict, prev_end: float | None = None,
            video_end: float | None = None) -> list[dict]:
    """Turn ONE segment into subtitle cues: [{"start", "end", "text"}, ...].

    Used by the head-start player as each segment arrives. Pass prev_end (the
    end time of the last cue already shown) so the new cues never overlap it,
    and video_end to keep cues inside the video.
    """
    text = clean(segment.get("text", ""))
    start, end = float(segment["start"]), float(segment["end"])
    if not text or end <= start:
        return []
    pieces = split_text(text, end - start)
    total = sum(len(p) for p in pieces) or 1
    cues, t, span = [], start, end - start
    for k, p in enumerate(pieces):  # share the time by text length
        e = end if k == len(pieces) - 1 else t + span * len(p) / total
        cues.append({"start": t, "end": e, "text": p})
        t = e
    for c in cues:  # a collapsed model loop needs little time on screen
        if c["text"].endswith("…") and len(c["text"]) < 30:
            c["end"] = min(c["end"], c["start"] + 3.0)
    cues = fix_timing(cues, video_end=video_end, prev_end=prev_end)
    return cues


def build_cues(segments: list[dict], video_end: float | None = None) -> list[dict]:
    """All segments of one video -> final cue list (whole-video version)."""
    segs = sorted(segments, key=lambda s: (float(s["start"]), float(s["end"])))
    cues = []
    for s in segs:
        cues += to_cues(s)  # neighbours are fixed together below
    return fix_timing(merge_repeats(cues), video_end=video_end)


def _key(text: str) -> str:
    return re.sub(r"[^\w]+", " ", text.casefold()).strip()


def merge_repeats(cues: list[dict]) -> list[dict]:
    """Join back-to-back cues with the same words (e.g. "da gaske." twice
    within a second, as the speech model wrote it) into one longer cue."""
    out = []
    for c in sorted(cues, key=lambda c: c["start"]):
        if out and _key(out[-1]["text"]) == _key(c["text"]) and c["start"] - out[-1]["end"] < 1.0:
            out[-1]["end"] = max(out[-1]["end"], c["end"])
        else:
            out.append(dict(c))
    return out


def _need(text: str) -> float:
    """Seconds a cue needs on screen: reading speed, but 1-7 s."""
    flat = text.replace("\n", " ")
    return min(MAX_DUR, max(MIN_DUR, len(flat) / MAX_CPS))


def fix_timing(cues: list[dict], video_end: float | None = None,
               prev_end: float | None = None) -> list[dict]:
    """Apply the timing rules to a list of cues.

    1. keep every cue inside the video (0 .. video_end), drop empty cues
    2. forward pass: no overlaps (GAP seconds between cues) and give each cue
       its reading time (>= MIN_DUR and <= MAX_CPS) by ending it later and,
       if needed, starting the next cue a little later (at most MAX_DELAY s
       after its own time; ASR times inside a chunk are only estimates)
    3. backward pass: keep cues inside the video and, when a cue still lacks
       time, start it up to MAX_EARLY s early if the cue before can spare it
    4. no cue longer than MAX_DUR; split each cue into at most two lines
    A cue whose speech is simply too dense to read stays faster than
    MAX_CPS; check_cues() reports it.
    """
    lo = 0.0 if prev_end is None else prev_end + GAP
    hi = float("inf") if video_end is None else float(video_end)
    cues = sorted((dict(c) for c in cues if c["text"].strip()), key=lambda c: c["start"])
    cues = [c for c in cues if c["start"] < hi - 0.2 and c["end"] > lo]
    if not cues:
        return []
    n = len(cues)
    os_ = [max(c["start"], lo) for c in cues]            # original starts
    oe = [min(c["end"], hi) for c in cues]                # original ends
    need = [_need(c["text"]) for c in cues]
    s, e = os_[:], oe[:]

    t = lo                                                # 2. forward pass
    for i in range(n):
        s[i] = max(os_[i], t)
        base = oe[i] if i + 1 == n else min(oe[i], os_[i + 1] - GAP)
        e[i] = min(max(base, s[i] + need[i], s[i] + 0.2), s[i] + MAX_DUR)
        if i + 1 < n:                                     # limit drift of the next cue
            latest_next = max(os_[i + 1] + MAX_DELAY, s[i] + 0.2 + GAP)
            e[i] = min(e[i], latest_next - GAP)
        t = e[i] + GAP

    for i in range(n - 1, -1, -1):                        # 3. backward pass
        limit = hi if i + 1 == n else s[i + 1] - GAP
        e[i] = min(e[i], limit)
        if e[i] - s[i] < need[i]:
            floor = max(os_[i] - MAX_EARLY, lo, 0.0)
            if i > 0:
                floor = max(floor, s[i - 1] + need[i - 1] + GAP)
            s[i] = max(min(s[i], e[i] - need[i]), min(floor, s[i]))
        s[i] = max(min(s[i], e[i] - 0.2), lo)
    for i in range(n):                                    # 4. tidy
        e[i] = min(e[i], s[i] + MAX_DUR)
        cues[i]["start"], cues[i]["end"] = round(s[i], 3), round(e[i], 3)
        cues[i]["text"] = two_lines(cues[i]["text"].replace("\n", " "))
    return cues


# ---------------------------------------------------------------------------
# 4. Checking cues against the rules (for testing and the report)
# ---------------------------------------------------------------------------
def check_cues(cues: list[dict], video_end: float | None = None) -> list[str]:
    """Return a list of readable problems; an empty list means all rules pass."""
    probs = []
    for i, c in enumerate(cues, 1):
        lines = c["text"].split("\n")
        flat = c["text"].replace("\n", " ")
        d = c["end"] - c["start"]
        if len(lines) > MAX_LINES:
            probs.append(f"cue {i}: {len(lines)} lines")
        for L in lines:
            if len(L) > MAX_LINE:
                probs.append(f"cue {i}: line of {len(L)} characters")
        if d > MAX_DUR + 1e-6:
            probs.append(f"cue {i}: on screen {d:.2f} s (> {MAX_DUR})")
        if d < MIN_DUR - 1e-6:
            probs.append(f"cue {i}: on screen {d:.2f} s (< {MIN_DUR})")
        if d > 0 and len(flat) / d > MAX_CPS + 0.05:
            probs.append(f"cue {i}: {len(flat) / d:.1f} characters per second")
        if i > 1 and c["start"] - cues[i - 2]["end"] < GAP - 1e-6:
            probs.append(f"cue {i}: gap {c['start'] - cues[i - 2]['end']:.2f} s before it")
        if c["start"] < 0 or (video_end is not None and c["end"] > video_end + 1e-6):
            probs.append(f"cue {i}: outside the video")
    return probs


# ---------------------------------------------------------------------------
# 5. Writing .srt and .vtt (UTF-8)
# ---------------------------------------------------------------------------
def format_timestamp(sec: float, sep: str) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def to_srt(cues: list[dict], position: str = "bottom") -> str:
    """SRT: number, 00:01:02,500 --> 00:01:04,000 (comma), text, blank line.
    position="top" adds the {\\an8} tag that VLC and most players understand."""
    tag = "{\\an8}" if position == "top" else ""
    return "".join(f"{i}\n{format_timestamp(c['start'], ',')} --> {format_timestamp(c['end'], ',')}\n{tag}{c['text']}\n\n"
                   for i, c in enumerate(cues, 1))


def to_vtt(cues: list[dict], position: str = "bottom") -> str:
    """WebVTT: 'WEBVTT' header, 00:01:02.500 (dot), & < > escaped.
    position="top" adds the cue setting "line:5%" (top of the picture)."""
    esc = lambda t: t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    setting = " line:5%" if position == "top" else ""
    body = "".join(f"{i}\n{format_timestamp(c['start'], '.')} --> {format_timestamp(c['end'], '.')}{setting}\n{esc(c['text'])}\n\n"
                   for i, c in enumerate(cues, 1))
    return "WEBVTT\n\n" + body


def save_files(cues: list[dict], base_name: str, out_dir=None,
               position: str | None = None) -> tuple[Path, Path]:
    """Write <base_name>.srt and <base_name>.vtt in UTF-8.

    base_name should be "<video>.<lang>", for example "yoruba_clip1_final.en",
    so VLC loads the file automatically when it sits next to the video.
    out_dir defaults to config.SUBTITLE_DIR (or the current folder).
    position: "bottom" (default) or "top", for clips that already have
    captions burned into the picture (see config.SUB_TOP_POSITION_VIDEOS).
    """
    if position is None:
        top = _cfg("SUB_TOP_POSITION_VIDEOS", [])
        position = "top" if any(str(base_name).startswith(v) for v in top) else "bottom"
    out = Path(out_dir) if out_dir is not None else Path(_cfg("SUBTITLE_DIR", "."))
    out.mkdir(parents=True, exist_ok=True)
    srt, vtt = out / f"{base_name}.srt", out / f"{base_name}.vtt"
    srt.write_text(to_srt(cues, position), encoding="utf-8", newline="\n")
    vtt.write_text(to_vtt(cues, position), encoding="utf-8", newline="\n")
    return srt, vtt


# ---------------------------------------------------------------------------
# 6. Helpers for pipeline.py and testing
# ---------------------------------------------------------------------------
def video_duration(video_path) -> float | None:
    """Length of a video in seconds (needs ffprobe); None if unknown."""
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", str(video_path)],
            capture_output=True, text=True, check=True).stdout.strip()
        return float(out)
    except Exception:
        return None


def load_segments(path) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def make_subtitles(segments, video_path, lang=None, out_dir=None):
    """Build cues for one video + language and save both files.

    segments: list of segment dicts or a path to a JSON file.
    Returns (cues, srt_path, vtt_path).
    """
    if isinstance(segments, (str, Path)):
        segments = load_segments(segments)
    lang = lang or (segments[0].get("lang") if segments else "xx")
    cues = build_cues(segments, video_end=video_duration(video_path))
    srt, vtt = save_files(cues, f"{Path(video_path).stem}.{lang}", out_dir)
    return cues, srt, vtt


def mux_command(video_path, tracks, out_path) -> list[str]:
    """FFmpeg command that puts every subtitle track into one .mkv file.

    tracks: list of (subtitle_path, lang_code) e.g. [("v.yo.srt", "yo"), ...]
    In VLC: Subtitle > Sub Track to switch language. Nothing is re-encoded.
    """
    cmd = ["ffmpeg", "-y", "-i", str(video_path)]
    for p, _ in tracks:
        cmd += ["-sub_charenc", "UTF-8", "-i", str(p)]
    cmd += ["-map", "0:v", "-map", "0:a?"]
    for k in range(len(tracks)):
        cmd += ["-map", str(k + 1)]
    cmd += ["-c:v", "copy", "-c:a", "copy", "-c:s", "srt"]
    for k, (_, lang) in enumerate(tracks):
        cmd += [f"-metadata:s:s:{k}", f"language={TRACK_LANG.get(lang, lang)}",
                f"-metadata:s:s:{k}", f"title={LANG_NAMES.get(lang, lang)}"]
    if tracks:
        cmd += ["-disposition:s:0", "default"]
    return cmd + [str(out_path)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Segments JSON -> .srt and .vtt")
    ap.add_argument("segments", help="JSON file in the shared hand-off format")
    ap.add_argument("--video", required=True, help="the video the segments belong to")
    ap.add_argument("--lang", help="language code (default: from the segments)")
    ap.add_argument("--out", help="output folder (default: config.SUBTITLE_DIR)")
    a = ap.parse_args()
    cues, srt, vtt = make_subtitles(a.segments, a.video, a.lang, a.out)
    probs = check_cues(cues, video_duration(a.video))
    print(f"{len(cues)} cues -> {srt.name}, {vtt.name}")
    print("all reading rules pass" if not probs else "\n".join(probs))
