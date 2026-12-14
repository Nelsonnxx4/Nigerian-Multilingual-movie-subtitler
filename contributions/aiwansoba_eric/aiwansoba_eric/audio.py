"""
audio.py — Asher Gbolahan (data sourcing).

One job: turn any video into the 16 kHz mono WAV that the speech models expect.
Both Aiwansoba's ASR and the app call extract_audio().

Requires FFmpeg on the system PATH (the same tool yt-dlp uses to download clips).
"""

import subprocess
from pathlib import Path

from .config import AUDIO_DIR, CHANNELS, SAMPLE_RATE


def extract_audio(video_path, out_wav=None):
    """Extract mono 16 kHz PCM audio from `video_path` into a .wav file.

    Runs the FFmpeg command from the brief:
        ffmpeg -i <video> -ac 1 -ar 16000 <out>.wav

    Args:
        video_path: path to the source video (e.g. clips/<id>.mp4).
        out_wav:    destination .wav path. Defaults to AUDIO_DIR/<stem>.wav.

    Returns:
        Path to the written .wav file.

    Raises:
        FileNotFoundError: the source video does not exist.
        RuntimeError:      FFmpeg is missing or fails to convert.
    """
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"video not found: {video_path}")

    if out_wav is None:
        out_wav = AUDIO_DIR / f"{video_path.stem}.wav"
    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "ffmpeg",
        "-y",                       # overwrite without prompting
        "-i", str(video_path),
        "-vn",                      # drop the video stream
        "-ac", str(CHANNELS),       # 1 channel (mono)
        "-ar", str(SAMPLE_RATE),    # 16 kHz
        "-c:a", "pcm_s16le",        # 16-bit PCM WAV
        str(out_wav),
    ]

    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(
            "FFmpeg not found. Install it (apt-get install ffmpeg) and retry."
        ) from exc

    if result.returncode != 0 or not out_wav.exists():
        raise RuntimeError(
            f"FFmpeg failed for {video_path}:\n{result.stderr[-2000:]}"
        )

    return out_wav


if __name__ == "__main__":
    # Quick manual check:  python audio.py clips/<id>.mp4
    import sys

    if len(sys.argv) < 2:
        print("usage: python audio.py <video_path> [out_wav]")
        raise SystemExit(1)

    dest = extract_audio(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print(f"wrote {dest}")
