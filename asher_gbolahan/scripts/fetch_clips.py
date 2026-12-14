"""
tools/fetch_clips.py — Asher Gbolahan.

Drive the whole data-sourcing step from data/manifest.csv:
  1. download just the needed section of each clip with yt-dlp (needs FFmpeg),
  2. convert it to 16 kHz mono with audio.extract_audio,
  3. fill in duration_s for rows that are missing it.

Rows whose source_url still contains REPLACE_ME are skipped (not filled in yet).
Run from the repo root:  python tools/fetch_clips.py
"""

import csv
import subprocess
import sys
from pathlib import Path

# Allow running as `python tools/fetch_clips.py` from the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from audio import extract_audio                                      # noqa: E402
from config import CLIPS_DIR, MANIFEST_CSV                           # noqa: E402


def _section_to_range(section):
    """'00:01:00-00:04:00' -> '*00:01:00-00:04:00' for yt-dlp --download-sections."""
    return "*" + section.strip()


def _wav_duration_s(wav_path):
    """Seconds of audio in a wav, via ffprobe (returns None if unavailable)."""
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(wav_path)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        return round(float(out.stdout.strip()))
    except Exception:
        return None


def _download_section(url, section, stem):
    """Download the requested section to CLIPS_DIR/<stem>.<ext>; return the path."""
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    out_tmpl = str(CLIPS_DIR / f"{stem}.%(ext)s")
    cmd = [
        "yt-dlp",
        "-f", "bv*[height<=480]+ba/b[height<=480]",
        "--download-sections", _section_to_range(section),
        "-o", out_tmpl,
        url,
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True)
    if result.returncode != 0:
        raise RuntimeError(f"yt-dlp failed for {url}:\n{result.stderr[-1500:]}")

    hits = sorted(CLIPS_DIR.glob(f"{stem}.*"))
    hits = [h for h in hits if h.suffix.lower() != ".wav"]
    if not hits:
        raise RuntimeError(f"download produced no file for {stem}")
    return hits[0]


def main():
    rows = list(csv.DictReader(MANIFEST_CSV.open(encoding="utf-8")))
    fieldnames = rows[0].keys() if rows else []
    done, skipped = 0, 0

    for row in rows:
        wav_rel = row["file"]                 # e.g. audio/yo_news_01.wav
        stem = Path(wav_rel).stem
        url = row["source_url"].strip()

        if "REPLACE_ME" in url or not url:
            print(f"[skip] {stem}: no source_url yet")
            skipped += 1
            continue

        out_wav = (MANIFEST_CSV.parent.parent / wav_rel)
        try:
            video = _download_section(url, row["section"], stem)
            wav = extract_audio(video, out_wav)
            dur = _wav_duration_s(wav)
            if dur and not row.get("duration_s"):
                row["duration_s"] = dur
            print(f"[ok]   {stem}: {wav}  ({dur}s)")
            done += 1
        except Exception as exc:              # noqa: BLE001 - keep going on failures
            print(f"[FAIL] {stem}: {exc}")

    # Write back any filled-in durations.
    if rows:
        with MANIFEST_CSV.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    print(f"\ndone: {done} converted, {skipped} skipped (fill in their URLs).")


if __name__ == "__main__":
    main()
