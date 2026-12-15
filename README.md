# Traducteur · Nigerian Multilingual Movie Subtitler

Traducteur creates timed subtitles for Nigerian English, Hausa and Yoruba video clips. The project brings together speech recognition, translation and subtitle formatting. If you already have a transcript with timestamps, you can generate SRT and WebVTT files directly from it.

## Try it with a sample clip

From the repository root, run this command with Python 3.10 or newer. It pairs the English skit with its checked-in English transcript, so you can try the exporter without downloading a model. Install FFmpeg with `ffprobe` on your PATH if you want the exporter to check cue timing against the video duration.

```sh
python subtitles.py ire_david/logs/step8/english_skit1_en_to_en.json --video asher_gbolahan/clips/english_skit1_final.mp4 --lang en --out subtitles
```

The command writes `english_skit1_final.en.srt` and `english_skit1_final.en.vtt` into `subtitles/`. Open the MP4 in VLC and load the SRT as a subtitle track to review the timing. To run the formatter’s tests, use `python test_subtitles.py`.

## Where the code lives

| Stage | Location | What you’ll find |
| --- | --- | --- |
| Sample media | [asher_gbolahan/](asher_gbolahan/) | Three video clips, matching audio, a clip manifest and scripts for sourcing and quality checks. |
| Speech recognition | [Aiwansoba Eric’s contribution](contributions/aiwansoba_eric/aiwansoba_eric/) | Audio extraction, voice activity detection, ASR, dependency list and timestamped JSON outputs. |
| Language review | [Abdullahi Labaran’s contribution](contributions/abdullahi_labaran/abdullahi_labaran/) | Reviewed transcripts, reference subtitles, a glossary and a style guide. |
| Translation | [ire_david/](ire_david/) | The N-ATLaS translator, notebooks and saved segment and timing logs. |
| Subtitle export | [subtitles.py](subtitles.py), [config.py](config.py), [test_subtitles.py](test_subtitles.py) | Aroniyo Favour’s cue formatting, timing rules, SRT and WebVTT writers, and tests. |
| Integration | [pipeline.py](pipeline.py) | Okewu Jeremiah’s pipeline connects audio extraction, transcription, optional translation and subtitle export. |
| Gradio interface | [app.py](app.py), [UI/](UI/), [assets/](assets/) | Oryiman Orhem’s video upload, language selectors, subtitle preview, segment table and download controls. |

## How the app fits together

The user chooses a source language and a subtitle language. The pipeline extracts audio with FFmpeg and transcribes speech into segments with start and end times. When the languages differ, it passes those segments to the translator. The formatter splits the text into readable cues and writes both subtitle formats. The interface uses the WebVTT track for playback.

**Running the full app requires the assembled project layout.** `app.py` imports `processing.pipeline`, and the pipeline expects `subgroup_a`, `subgroup_b` and `subgroup_d` inside that package. GitHub’s `main` currently stores those sources in the locations above. A fresh clone supports the subtitle example directly. Launching the Gradio app requires assembling the package or updating its imports. The [Colab notebook](run_app.ipynb) also expects an assembled project in Google Drive.

For cue timing, line length and subtitle placement, see [Aroniyo Favour’s subtitle notes](README_SUBTITLES.md).
