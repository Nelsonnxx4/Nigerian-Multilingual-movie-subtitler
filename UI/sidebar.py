import gradio as gr

from .shared import CSS, heading, sticker


BRAND = f"""<header class="ns-brand">{sticker("speech-bubble", 42)}
<strong>Traducteur</strong>
<button type="button" class="ns-settings-toggle" aria-expanded="false"
aria-controls="settings">Video settings</button></header>"""


def build_sidebar(languages):
    codes = dict(languages)
    with gr.Column(scale=1, min_width=240, elem_id="settings"):
        gr.HTML(BRAND, apply_default_css=False, head=f"<style>{CSS}</style>", elem_id="brand",
                js_on_load="""const toggle = element.querySelector('.ns-settings-toggle');
                toggle.addEventListener('click', () => {
                    const open = toggle.getAttribute('aria-expanded') !== 'true';
                    toggle.setAttribute('aria-expanded', String(open));
                });""")
        heading("Video settings", "Choose a video and its languages.")
        video = gr.Video(label="Source video", show_label=False, sources=["upload"], height=170, elem_id="source-video")
        source = gr.Dropdown(languages, value=codes["Yoruba"], label="Source language", elem_classes="ns-language")
        target = gr.Dropdown(languages, value=codes["Nigerian English"], label="Subtitle language", elem_classes="ns-language")
        generate = gr.Button("Generate subtitles", variant="primary", elem_id="generate")
    return video, source, target, generate
