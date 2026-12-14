import gradio as gr

from .shared import heading, progress_html, sticker


HEADER = """<header class="ns-topbar"><span>Subtitle workspace</span></header>"""


EMPTY = f"""<div class="ns-frame">{sticker("headphones", 86)}
<strong>Your video preview</strong><span>Generate subtitles to preview them here.</span></div>"""


def build_editor():
    with gr.Column(scale=4, min_width=320, elem_id="studio"):
        gr.HTML(HEADER, apply_default_css=False, elem_id="studio-header")
        with gr.Column(elem_id="canvas"):
            gr.HTML('<h1 class="ns-title">Video preview</h1>', apply_default_css=False)
            empty = gr.HTML(EMPTY, apply_default_css=False)
            player = gr.Video(label="Subtitled video", visible=False, interactive=False, elem_id="preview")
            status = gr.HTML(progress_html("Waiting for a video", 0), apply_default_css=False)
            with gr.Column(elem_id="transcript"):
                heading("Subtitle track", "Review the timing and text of each subtitle.",
                        artwork=sticker("speech-bubble", 36))
                summary = gr.Textbox(value="Nigerian English · 0 segments", label="Track summary", interactive=False)
                table = gr.Dataframe(
                    headers=["Segment", "Start timestamp", "End timestamp", "Subtitle text"],
                    datatype=["number", "str", "str", "str"], value=[], row_count=0,
                    wrap=True, interactive=False, show_label=False, buttons=[],
                )
                with gr.Row(elem_id="exports"):
                    srt = gr.DownloadButton("Download SRT", interactive=False)
                    vtt = gr.DownloadButton("Download VTT", interactive=False)
            gr.HTML('<footer class="ns-footer">Group 3 — Data Science Advanced Project — NCAIR</footer>')

    return empty, player, srt, vtt, summary, table, status
