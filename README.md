# Traducteur

**Multilingual Nigerian Movie Subtitler**

Group 3 | Data Science Advanced Project | NITDA / NCAIR

## Overview

Traducteur helps viewers follow dialogue in Nigerian movies by turning speech into timed subtitles in Nigerian English, Hausa and Yoruba. For example, a Hausa clip can have an English subtitle track while keeping its original audio. The project brings together the team's sample clips, reviewed transcripts, speech recognition models, translation code and subtitle formatter.

## Features

- Video upload with separate source and subtitle language selectors.
- Speech detection and transcription with segment timestamps.
- Translation when the source and subtitle languages differ.
- Video preview with a WebVTT track, a read-only cue table and SRT and VTT downloads.
- Progress updates during audio extraction, transcription, translation and subtitle export.

## Supported Languages

| Language | Application code | Configured ASR model |
| --- | --- | --- |
| Nigerian English | `en` | `NCAIR1/NigerianAccentedEnglish` |
| Hausa | `ha` | `NCAIR1/Hausa-ASR` |
| Yoruba | `yo` | `NCAIR1/Yoruba-ASR` |

## Project Structure

```text
app.py                          Gradio entry point
UI/                             Sidebar, editor, shared components and CSS
assets/                         Interface font and icons
pipeline.py                     Coordinates the processing stages
asher_gbolahan/                 Clips, audio, manifest and sourcing scripts
contributions/
  aiwansoba_eric/aiwansoba_eric/       Speech recognition and evaluation
  abdullahi_labaran/abdullahi_labaran/ Transcripts, references and glossary
ire_david/                      Translation module, notebooks and logs
subtitles.py                    Subtitle formatter and command-line exporter
config.py                       Configuration, including cue timing and line limits
test_subtitles.py               Subtitle formatter tests
README_SUBTITLES.md             Subgroup D's subtitle notes
run_app.ipynb                   Colab launcher for the assembled app
```

## Try it with a sample clip

From the repository root, run this command with Python 3.10 or newer. It pairs the English skit with its checked-in English transcript, so you can try the exporter without downloading a model. Install FFmpeg with `ffprobe` on your PATH if you want the exporter to check cue timing against the video duration.

```sh
python subtitles.py ire_david/logs/step8/english_skit1_en_to_en.json --video asher_gbolahan/clips/english_skit1_final.mp4 --lang en --out subtitles
```

The command writes `english_skit1_final.en.srt` and `english_skit1_final.en.vtt` into `subtitles/`. Open the MP4 in VLC and load the SRT as a subtitle track to review the timing. To run the formatter’s tests, use `python test_subtitles.py`.

## System Architecture

```mermaid
flowchart TD
    A[Video and language selections] --> B[FFmpeg audio extraction]
    B --> C[Silero speech detection]
    C --> D[NCAIR speech recognition]
    D --> E{Translate?}
    E -->|Different languages| F[N-ATLaS translation]
    E -->|Same language| G[Subtitle formatter]
    F --> G
    G --> H[SRT and WebVTT]
    H --> I[Gradio preview and downloads]
```

## How the Project Works

### 1. Video upload and input validation

The Gradio sidebar collects the video, spoken language and subtitle language. The Generate action checks the file and language selections and creates a temporary output directory for that request.

### 2. Audio extraction (FFmpeg)

FFmpeg removes the video stream and converts the source audio into a mono, 16 kHz, 16-bit PCM WAV file. This standardized input matches the requirements of the speech-processing modules.

The equivalent FFmpeg command is shown below.

```bash
ffmpeg -i input.mp4 -vn -ac 1 -ar 16000 -c:a pcm_s16le audio.wav
```

### 3. Voice Activity Detection (Silero VAD)

Silero VAD identifies speech regions and their start/end timestamps. The pipeline merges nearby regions and splits long sections into chunks no longer than 25 seconds, keeping them within the speech model's input window. This avoids unnecessary ASR processing of silent sections.

### 4. Automatic Speech Recognition (NCAIR ASR)

The ASR model is selected according to the source language. It converts each speech chunk into text and returns timestamped segments. A repetition guard retries suspicious repeated text and reduces persistent loops.

A transcribed segment carries its language and timing in seconds.

```json
{
  "id": 1,
  "start": 2.0,
  "end": 5.0,
  "lang": "en",
  "text": "Welcome to Nigeria."
}
```

When exact word timestamps are unavailable, the module estimates internal segment boundaries using text length. These timestamps are therefore not guaranteed to be word-perfect.

### 5. Translation (N-ATLaS)

When the source and target languages differ, the N-ATLaS language model translates the transcript in batches of five segments with neighboring context. The project uses the team's quantized `N-ATLaS.Q4_K_M.gguf` checkpoint through `llama-cpp-python` to reduce memory requirements.

The translation module preserves identifiers and timestamps, uses a glossary to protect approved names, and retries certain untranslated or repetitive outputs. It marks suspicious lines for review with a `flag` field.

For example, the translated segment retains its original timing.

```json
{
  "id": 1,
  "start": 2.0,
  "end": 5.0,
  "lang": "ha",
  "text": "Barka da zuwa Najeriya.",
  "orig_text": "Welcome to Nigeria.",
  "flag": ""
}
```

### 6. Subtitle generation

The subtitle module converts the timestamped segments into readable cues and exports SRT and WebVTT files. It applies the team's formatting and timing rules.

- Up to two lines per subtitle, targeting 42 characters per line.
- Target on-screen duration of 1–7 seconds.
- Target reading speed of at most 17 characters per second.
- Timing adjustments to reduce overlaps and preserve readability.
- UTF-8 encoding and Unicode normalization for language-specific characters.

Dense dialogue can still exceed the reading-speed or timing targets. The generated VTT track is attached to the original video for browser playback.

## Running the Full Application

The [Colab launcher](run_app.ipynb) expects an assembled project in Google Drive. The Gradio entry point imports `processing.pipeline`, and that module imports its speech, translation and subtitle dependencies from `subgroup_a`, `subgroup_b` and `subgroup_d` inside the same package. GitHub's tree stores those sources in the locations listed above. Launching the full UI from a fresh clone therefore requires assembling that package or adapting the imports.

The full pipeline needs FFmpeg on the runtime PATH and access to the speech models. Cross-language runs also require the translation checkpoint and `llama-cpp-python`. Once assembled, the app can be launched with `python app.py`.

## Testing and Evaluation

Run `python test_subtitles.py` from the repository root. The five tests cover long lines, timing overlaps, repeated text, consecutive live cues and UTF-8 output. The sample command above exercises export on a real clip. The speech recognition contribution also contains comparison results, and the translation logs include batch timing measurements.

## Project Contributions

| Stage | Location | What you’ll find |
| --- | --- | --- |
| Sample media | [asher_gbolahan/](asher_gbolahan/) | Three video clips, matching audio, a clip manifest and scripts for sourcing and quality checks. |
| Speech recognition | [Aiwansoba Eric’s contribution](contributions/aiwansoba_eric/aiwansoba_eric/) | Audio extraction, voice activity detection, ASR, dependency list and timestamped JSON outputs. |
| Language review | [Abdullahi Labaran’s contribution](contributions/abdullahi_labaran/abdullahi_labaran/) | Reviewed transcripts, reference subtitles, a glossary and a style guide. |
| Translation | [ire_david/](ire_david/) | The N-ATLaS translator, notebooks and saved segment and timing logs. |
| Subtitle export | [subtitles.py](subtitles.py), [config.py](config.py), [test_subtitles.py](test_subtitles.py) | Aroniyo Favour’s cue formatting, timing rules, SRT and WebVTT writers, and tests. |
| Integration | [pipeline.py](pipeline.py) | Okewu Jeremiah’s pipeline connects audio extraction, transcription, optional translation and subtitle export. |
| Gradio interface | [app.py](app.py), [UI/](UI/), [assets/](assets/) | Oryiman Orhem’s video upload, language selectors, subtitle preview, segment table and download controls. |

For the cue timing rules and formatter API, see [Aroniyo Favour's subtitle notes](README_SUBTITLES.md).
