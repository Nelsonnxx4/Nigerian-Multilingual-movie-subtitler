"""make_subtitles.py: turn Subgroup A transcript JSON into .srt and .vtt.

usage: python make_subtitles.py <transcripts_dir> <out_dir>
Input : [{"id","start","end","lang","text"}, ...]   (seconds from clip start)
Output: <name>_final.srt and <name>_final.vtt per JSON file.

Subtitle rules used
  * max 42 characters per line, max 2 lines per cue (84 characters)
  * long segments are split at sentence marks, then commas, then spaces;
    the segment's time span is shared between the pieces in proportion to
    their length (ESTIMATED timing: the model gives no word timestamps)
  * cues never overlap (an earlier cue is trimmed to end where the next begins)
  * runs of one word repeated more than 3 times (a known speech-model loop)
    are cut to 3 words plus an ellipsis
  * a space is added after . ! ? when the model glued two sentences together
"""
import json, re, sys
from pathlib import Path

MAX_LINE, MAX_LINES = 42, 2
MAX_CUE = MAX_LINE * MAX_LINES
MIN_DUR = 0.8


def clean(text):
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"([.!?])(?=[^\s\d\"')\]\.!?])", r"\1 ", text)
    words, out, i = text.split(" "), [], 0
    while i < len(words):
        j = i
        while j < len(words) and words[j].strip(",.!?").lower() == words[i].strip(",.!?").lower():
            j += 1
        if j - i > 3:
            out += words[i:i + 3] + ["…"]
        else:
            out += words[i:j]
        i = j
    return " ".join(out).replace(" …", "…")


def pack(parts, limit):
    cues, cur = [], ""
    for p in parts:
        if cur and len(cur) + 1 + len(p) > limit:
            cues.append(cur); cur = p
        else:
            cur = f"{cur} {p}".strip()
    if cur:
        cues.append(cur)
    return cues


def split_text(text):
    if len(text) <= MAX_CUE:
        return [text]
    parts = [p for p in re.split(r"(?<=[.!?…])\s+", text) if p]
    out = []
    for p in parts:
        if len(p) <= MAX_CUE:
            out.append(p); continue
        sub = [s for s in re.split(r"(?<=[,;:])\s+", p) if s]
        for s in sub:
            out += [s] if len(s) <= MAX_CUE else pack(s.split(" "), MAX_CUE)
    return pack(out, MAX_CUE)


def two_lines(text):
    if len(text) <= MAX_LINE:
        return text
    mid, best = len(text) // 2, None
    for i, ch in enumerate(text):
        if ch == " " and (best is None or abs(i - mid) < abs(best - mid)):
            best = i
    return text if best is None else text[:best] + "\n" + text[best + 1:]


def build_cues(segs):
    cues = []
    for s in segs:
        pieces = split_text(clean(s["text"]))
        total = sum(len(p) for p in pieces) or 1
        t, span = s["start"], s["end"] - s["start"]
        for k, p in enumerate(pieces):
            e = s["end"] if k == len(pieces) - 1 else t + span * len(p) / total
            cues.append({"start": t, "end": e, "text": two_lines(p)})
            t = e
    for c in cues:                                  # a collapsed loop needs little screen time
        if c["text"].endswith("…") and len(c["text"]) < 30 and c["end"] - c["start"] > 3.0:
            c["end"] = c["start"] + 3.0
    cues.sort(key=lambda c: c["start"])
    for a, b in zip(cues, cues[1:]):               # no overlaps
        if a["end"] > b["start"]:
            a["end"] = b["start"]
    for c in cues:                                  # minimum on-screen time
        if c["end"] - c["start"] < MIN_DUR:
            c["end"] = c["start"] + MIN_DUR
    for a, b in zip(cues, cues[1:]):
        if a["end"] > b["start"]:
            a["end"] = max(a["start"] + 0.2, b["start"])
    return [c for c in cues if c["text"].strip()]


def ts(sec, comma):
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{',' if comma else '.'}{ms:03d}"


def to_srt(cues):
    return "".join(f"{i}\n{ts(c['start'],True)} --> {ts(c['end'],True)}\n{c['text']}\n\n"
                   for i, c in enumerate(cues, 1))


def to_vtt(cues):
    esc = lambda t: t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return "WEBVTT\n\n" + "".join(
        f"{i}\n{ts(c['start'],False)} --> {ts(c['end'],False)}\n{esc(c['text'])}\n\n"
        for i, c in enumerate(cues, 1))


if __name__ == "__main__":
    src, dst = Path(sys.argv[1]), Path(sys.argv[2]); dst.mkdir(parents=True, exist_ok=True)
    for f in sorted(src.glob("*.json")):
        cues = build_cues(json.loads(f.read_text(encoding="utf-8")))
        stem = f.stem + "_final"
        (dst / f"{stem}.srt").write_text(to_srt(cues), encoding="utf-8")
        (dst / f"{stem}.vtt").write_text(to_vtt(cues), encoding="utf-8")
        print(f"{stem}: {len(cues)} cues")
