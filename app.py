"""Traducteur's Gradio workspace. Import demo in a notebook, or run app.py."""

import logging
from pathlib import Path
from tempfile import TemporaryDirectory

import gradio as gr

from UI.editor import build_editor
from UI.shared import progress_html
from UI.sidebar import build_sidebar
from processing.pipeline import PipelineProgress, SubtitleResult, process_video


LANGUAGES = [
    ("Nigerian English", "en"),
    ("Yoruba", "yo"),
    ("Hausa", "ha"),
]


def build_demo(pipeline=process_video, languages=LANGUAGES):
    """pipeline(video, source, target, output_dir) yields PipelineProgress then SubtitleResult."""
    names = {code: name for name, code in languages}
    with gr.Blocks(title="Traducteur", delete_cache=(3600, 86400)) as app:
        with gr.Row(elem_id="workspace"):
            video, source, target, generate = build_sidebar(languages)
            empty, player, srt, vtt, summary, table, status = build_editor()
        # keep the video player from being squeezed to zero height when the table fills up
        gr.HTML("<style>#canvas > * { flex-shrink: 0 !important; }</style>", apply_default_css=False)

        def clear_track(target_code):
            label = names.get(target_code, "Unknown language")
            return {
                empty: gr.HTML(visible=True), player: gr.Video(value=None, subtitles=None, visible=False),
                srt: gr.DownloadButton(value=None, interactive=False),
                vtt: gr.DownloadButton(value=None, interactive=False),
                summary: f"{label} · 0 segments", table: [],
                status: progress_html("Ready for a new subtitle track", 0),
                generate: gr.Button(interactive=True),
            }

        def process(path, source_code, target_code):
            label = names.get(target_code, "Unknown language")
            outputs = clear_track(target_code)
            yield {**outputs, status: progress_html("Checking settings", 0),
                   generate: gr.Button(interactive=False)}
            try:
                if not path or not Path(path).is_file() or not Path(path).stat().st_size:
                    raise ValueError("Upload a video file before generating subtitles.")
                if source_code not in names or target_code not in names:
                    raise ValueError("Select a supported source and target language.")
                if pipeline is None:
                    raise ValueError("The processing pipeline is unavailable.")
                with TemporaryDirectory(prefix="traducteur-") as directory:
                    result = None
                    for event in pipeline(path, source_code, target_code, Path(directory)):
                        if isinstance(event, SubtitleResult):
                            result = event
                        elif isinstance(event, PipelineProgress):
                            yield {status: progress_html(event.message, event.percent)}
                    if result is None or not all(Path(p).is_file() for p in (result.srt, result.vtt)):
                        raise ValueError("Processing finished without both subtitle files. Please try again.")
                    count = len(result.rows)
                    yield {
                        empty: gr.HTML(visible=False),
                        player: gr.Video(value=path, subtitles=result.vtt, visible=True),
                        srt: gr.DownloadButton(value=result.srt, interactive=True),
                        vtt: gr.DownloadButton(value=result.vtt, interactive=True),
                        summary: f"{label} · {count} {'segment' if count == 1 else 'segments'}",
                        table: result.rows, status: progress_html("Subtitles ready", 100),
                        generate: gr.Button(interactive=True),
                    }
            except Exception as error:
                logging.getLogger(__name__).exception("Subtitle processing failed")
                message = str(error) if isinstance(error, ValueError) else "Processing failed. Please retry with a valid video."
                yield {**outputs, status: progress_html(message, 0), generate: gr.Button(interactive=True)}

        track_outputs = [empty, player, srt, vtt, summary, table, status, generate]
        generation = generate.click(
            process, inputs=[video, source, target],
            outputs=track_outputs,
            trigger_mode="once", show_progress="hidden",
        )
        gr.on(
            triggers=[video.change, source.change, target.change],
            fn=clear_track, inputs=target, outputs=track_outputs,
            cancels=[generation], queue=False, show_progress="hidden",
        )
    return app.queue()


demo = build_demo()

if __name__ == "__main__":
    demo.launch(footer_links=[], favicon_path=Path(__file__).parent / "assets/trazo/speech-bubble.svg")
