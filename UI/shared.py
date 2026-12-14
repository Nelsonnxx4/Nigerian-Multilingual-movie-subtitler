from base64 import b64encode
from html import escape
from pathlib import Path

import gradio as gr


def asset_uri(relative_path, mime_type):
    data = (Path(__file__).resolve().parent.parent / "assets" / relative_path).read_bytes()
    return f"data:{mime_type};base64,{b64encode(data).decode('ascii')}"


CSS = Path(__file__).with_name("workspace.css").read_text(encoding="utf-8")

CSS = CSS.replace("INTER_FONT_URL", asset_uri("inter/inter.woff2", "font/woff2"))
CSS = CSS.replace("MONITOR_STICKER_URL", asset_uri("trazo/crt-monitor.svg", "image/svg+xml"))

def sticker(name, size):
    uri = asset_uri(f"trazo/{name}.svg", "image/svg+xml")
    return (f'<img src="{uri}" alt="" draggable="false" '
            f'width="{size}" height="{size}" class="ns-sticker">')


def heading(title, description, artwork=""):
    return gr.HTML(f'<div class="ns-heading"><h2>{artwork}{title}</h2><p>{description}</p></div>', apply_default_css=False)


def progress_html(message, percent):
    percent = max(0, min(100, int(percent)))
    return (
        f'<div class="ns-progress" role="status"><span>{escape(message)}</span><span>{percent}%</span></div>'
        f'<progress class="ns-meter" aria-label="Subtitle processing" max="100" value="{percent}"></progress>'
    )
