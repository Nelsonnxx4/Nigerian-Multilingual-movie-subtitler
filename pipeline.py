"""Run the team's speech, translation and subtitle modules independently of Gradio.

FIXED version: translation (Subgroup B, Ire's N-ATLaS module) is now connected.
When the subtitle language differs from the spoken language, the ASR segments
are translated before the subtitle files are made. Same-language runs are
unchanged.
"""

from dataclasses import dataclass
from pathlib import Path
from shutil import which

from .subgroup_d.subtitles import build_cues, format_timestamp, make_subtitles, save_files
from .subgroup_a.asr import transcribe_all
from .subgroup_a.audio import extract_audio


@dataclass
class PipelineProgress:
    message: str
    percent: int


@dataclass
class SubtitleResult:
    srt: Path
    vtt: Path
    rows: list[list]


LANGUAGE_NAMES = {"en": "Nigerian English", "yo": "Yoruba", "ha": "Hausa"}


def export_subtitles(segments, output_dir, language, video_path=None):
    if video_path is None:
        cues = build_cues(segments)
        if cues:
            srt, vtt = save_files(cues, f"subtitles.{language}", output_dir)
    else:
        cues, srt, vtt = make_subtitles(segments, video_path, lang=language, out_dir=output_dir)
    if not cues:
        raise ValueError("No speech segments were available to subtitle.")
    rows = [
        [index, format_timestamp(cue["start"], "."), format_timestamp(cue["end"], "."), cue["text"]]
        for index, cue in enumerate(cues, 1)
    ]
    return SubtitleResult(srt, vtt, rows)


def _translator():
    try:
        from .subgroup_b import translate
    except ModuleNotFoundError as error:
        raise ValueError(
            "Translation needs processing/subgroup_b/translate.py and llama-cpp-python "
            "(see Ire's notebook, Part 1.5)."
        ) from error
    return translate


def process_video(video, source, target, output_dir):
    for code in (source, target):
        if code not in LANGUAGE_NAMES:
            raise ValueError(f"Unsupported language {code!r}. Use English, Yoruba or Hausa.")
    if which("ffmpeg") is None:
        raise ValueError("Audio extraction requires FFmpeg on the server PATH.")

    translate = None
    if source != target:
        translate = _translator()
        if translate._llm is None:
            yield PipelineProgress("Loading the N-ATLaS translation model (first run takes about a minute)", 5)
            try:
                translate.load_model()
            except (FileNotFoundError, ModuleNotFoundError) as error:
                raise ValueError(str(error)) from error

    yield PipelineProgress("Extracting audio", 10)
    audio = extract_audio(video, output_dir / "audio.wav")

    yield PipelineProgress("Detecting speech and transcribing", 30)
    try:
        segments = transcribe_all(audio, source)
    except ModuleNotFoundError as error:
        raise ValueError(
            f"Speech recognition requires {error.name}. Install the processing dependencies "
            "from processing/subgroup_a/requirements.txt."
        ) from error

    if translate is not None:
        yield PipelineProgress(f"Translating to {LANGUAGE_NAMES[target]} (N-ATLaS)", 60)
        translate.reset_stats()
        segments = translate.translate_all(segments, source, target)
        flagged = sum(1 for s in segments if s.get("flag"))
        if flagged:
            yield PipelineProgress(
                f"Translated; {flagged} of {len(segments)} lines flagged for review", 85)

    yield PipelineProgress("Generating subtitle files", 90)
    yield export_subtitles(segments, output_dir, target, video_path=video)
