"""
config.py — central configuration for the Multilingual Nigerian Movie Subtitler.

Model names and file paths live HERE and nowhere else. Every module imports
what it needs from this file (never hard-code a path or a Hugging Face repo id
inside audio.py / vad.py / asr.py / ...).

Repo owner: Okewu Jeremiah.
Sections owned by Subgroup A are marked below:
  * PATHS + AUDIO FORMAT ....... Asher Gbolahan (data) + shared
  * VAD_* ...................... Aiwansoba Eric  (vad.py)
  * ASR_MODELS / ASR_* ........ Aiwansoba Eric  (asr.py)
Section owned by Subgroup D:
  * SUB_* / SUBTITLE_DIR ...... Aroniyo Favour  (subtitles.py)
"""

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths — shared Google Drive layout (sessions time out, so persist to Drive).
# Override the root with the SUBTITLER_BASE env var when running locally.
# ---------------------------------------------------------------------------
BASE_DIR = Path(os.environ.get(
    "SUBTITLER_BASE",
    "/content/drive/MyDrive/movie-subtitler",
))

CLIPS_DIR = BASE_DIR / "clips"      # source video excerpts  (Asher)
AUDIO_DIR = BASE_DIR / "audio"      # 16 kHz mono .wav files (Asher -> Eric)
DATA_DIR = BASE_DIR / "data"
MANIFEST_CSV = DATA_DIR / "manifest.csv"

# ---------------------------------------------------------------------------
# Audio format every speech model expects (Asher's audio.py produces this).
# ---------------------------------------------------------------------------
SAMPLE_RATE = 16000                 # 16 kHz
CHANNELS = 1                        # mono

# ---------------------------------------------------------------------------
# Supported languages. Codes are the ones used in the shared hand-off JSON.
#   en = Nigerian English, yo = Yoruba, ig = Igbo, ha = Hausa
# ---------------------------------------------------------------------------
LANGUAGES = ["en", "yo", "ig", "ha"]
LANGUAGE_NAMES = {
    "en": "Nigerian English",
    "yo": "Yoruba",
    "ig": "Igbo",
    "ha": "Hausa",
}

# ---------------------------------------------------------------------------
# NCAIR ASR models (Aiwansoba Eric).
#
# Fill `repo` with the exact model id from the NCAIR1 organisation page on
# Hugging Face: https://huggingface.co/NCAIR1  (see also https://asr.naijallm.com).
# Confirm each id in the Colab notebook before committing — they are the only
# values that must be edited when a model changes.
#
# Per-language entry:
#   repo      : Hugging Face model id to load.
#   kind      : "whisper" (seq2seq, handles <=30 s) or "ctc" (wav2vec2-style).
#   asr_lang  : language token passed to Whisper models (ignored for ctc).
#   fallback  : backup repo to use if the NCAIR model is missing/broken.
#               If a language has no working NCAIR model, tell Okewu Jeremiah,
#               agree this backup, and mention it in the report.
#
# VERIFIED (Colab, Dec 2026): all four ids exist on Hugging Face and load.
# They are gated=auto, so every team member must (1) accept the terms on each
# model page with their own HF account and (2) log in with their own token.
# ---------------------------------------------------------------------------
ASR_MODELS = {
    "en": {
        "repo": "NCAIR1/NigerianAccentedEnglish",      # verified (gated=auto: accept terms + login)
        "kind": "whisper",
        "asr_lang": "english",
        "fallback": "openai/whisper-small",
    },
    "yo": {
        "repo": "NCAIR1/Yoruba-ASR",                     # verified (gated=auto: accept terms + login)
        "kind": "whisper",
        "asr_lang": "yoruba",
        "fallback": "openai/whisper-small",
    },
    "ig": {
        "repo": "NCAIR1/Igbo-ASR",                       # verified (gated=auto: accept terms + login)
        "kind": "whisper",
        "asr_lang": "igbo",
        "fallback": "openai/whisper-small",
    },
    "ha": {
        "repo": "NCAIR1/Hausa-ASR",                      # verified (gated=auto: accept terms + login)
        "kind": "whisper",
        "asr_lang": "hausa",
        "fallback": "openai/whisper-small",
    },
}

# Generation / decoding knobs shared by every ASR model.
ASR_USE_GPU = True                  # load on GPU when available
ASR_FP16 = True                     # half precision on GPU (fast, low memory)
ASR_BEAM_SIZE = 1                   # greedy by default; raise for quality runs
ASR_MAX_NEW_TOKENS = 440            # cap per 30 s window (Whisper limit is 448)

# Repetition guard. A model sometimes loops on one word (seen on the Hausa clip:
# one word repeated about 90 times). When a chunk's text looks like a loop, that
# chunk alone is decoded again with beam search and a ban on repeated n-grams.
ASR_RETRY_ON_LOOP = True            # re-decode a chunk that looks like a loop
ASR_RETRY_BEAMS = 4                 # beams used for the retry only
ASR_NO_REPEAT_NGRAM = 3             # forbid repeating any 3-word run (retry only)
ASR_LOOP_MIN_REPEATS = 5            # same word/phrase this many times in a row = loop

# ---------------------------------------------------------------------------
# VAD + chunking (Aiwansoba Eric, vad.py).
#
# Silero finds speech regions; we merge neighbours into chunks and split long
# ones. Whisper-style models only see 30 s at a time, so keep a hard ceiling
# safely under that.
# ---------------------------------------------------------------------------
VAD_MIN_CHUNK_S = 5.0               # grow chunks up to at least this length
VAD_TARGET_CHUNK_S = 20.0           # preferred upper size for a merged chunk
VAD_HARD_MAX_S = 25.0               # never emit a chunk longer than this
VAD_MODEL_MAX_S = 30.0              # absolute model limit (Whisper window)
VAD_MERGE_GAP_S = 0.6              # merge two speech pieces if the gap <= this
VAD_PAD_S = 0.15                    # padding kept around each speech region


# ---------------------------------------------------------------------------
# Subtitles (Aroniyo Favour, subtitles.py)
#
# Reading rules (to be confirmed with Asher Gbolahan). They follow common broadcast
# practice (BBC / Netflix style guides): 2 lines, ~42 characters per line,
# 1-7 s on screen, at most ~17 characters per second of reading.
# ---------------------------------------------------------------------------
SUB_MAX_LINES = 2            # lines per subtitle
SUB_MAX_LINE_CHARS = 42      # characters per line
SUB_MIN_DURATION_S = 1.0     # shortest time a subtitle stays on screen
SUB_MAX_DURATION_S = 7.0     # longest time a subtitle stays on screen
SUB_MAX_CPS = 17.0           # reading speed limit, characters per second
SUB_GAP_S = 0.1              # gap kept between two subtitles (no overlap)
SUB_MAX_EARLY_S = 0.5        # a subtitle may appear at most this early to give
                             # enough reading time (only when there is a free gap)
SUB_MAX_DELAY_S = 4.0        # ...or at most this late, when dense speech needs
                             # more reading time (times inside an ASR chunk are estimates)
SUB_LOOP_MAX_REPEATS = 3     # "word word word word ..." loops are cut to 3 + "…"

# Videos that already have captions burned into the picture: our subtitles
# are placed at the TOP so they do not cover them. (english_skit1 has the
# original English captions burned in at the bottom.)
SUB_TOP_POSITION_VIDEOS = ["english_skit1"]

# Where subtitle files are written: <video>.<lang>.srt and <video>.<lang>.vtt
SUBTITLE_DIR = BASE_DIR / "subtitles"

# Language codes for subtitle tracks inside a video file (ISO 639-2),
# used by the FFmpeg command that puts all tracks into one .mkv.
SUB_TRACK_LANG = {"en": "eng", "yo": "yor", "ig": "ibo", "ha": "hau"}
