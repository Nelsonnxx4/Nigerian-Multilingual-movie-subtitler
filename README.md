# Traducteur-TTS

**Multilingual Nigerian Movie Subtitler with Text-to-Speech**

Group 3 | Data Science Advanced Project | NITDA / NCAIR

## Overview

Traducteur-TTS is an AI-powered web application that automatically transcribes spoken dialogue in Nigerian movies, translates it into a selected language, generates synchronized subtitles, and converts the translated transcript into downloadable speech.

The project addresses language barriers in Nigerian audiovisual content and reduces the manual effort required to produce multilingual subtitles. It extends the original Traducteur application with a Text-to-Speech (TTS) feature while retaining the existing speech recognition, translation, subtitle formatting, and Gradio interface.

For example, a user can upload an English-speaking video, choose Hausa as the target language, select an available voice, and generate Hausa subtitles and spoken Hausa audio in one request.

All AI inference takes place on Google Colab. The user's computer only needs a browser to upload videos, preview results, and download generated files.

## Features

- Video upload and source/target language selection.
- Automatic speech detection and transcription.
- Translation between Nigerian English, Hausa, and Yoruba.
- Synchronized subtitle preview with the original video.
- Read-only subtitle table containing text and timestamps.
- Automatic target-language speech synthesis using the translated transcript.
- Language-dependent voice selection, including experimental alternative voices.
- Audio playback and four downloadable output formats: SRT, VTT, WAV, and MP3.
- Processing status updates, input validation, and error handling.
- Separate output directory for each generation request.
- Colab-based execution with optional persistent model caching.

## Supported Languages

| Language | Application code | ASR model | Default TTS model |
| --- | --- | --- | --- |
| Nigerian English | `en` | `NCAIR1/NigerianAccentedEnglish` | `facebook/mms-tts-eng` |
| Hausa | `ha` | `NCAIR1/Hausa-ASR` | `facebook/mms-tts-hau` |
| Yoruba | `yo` | `NCAIR1/Yoruba-ASR` | `facebook/mms-tts-yor` |

All three languages are selectable as source and target languages. When source and target are identical, the pipeline skips translation and uses the transcribed text for subtitles and speech synthesis.

The default English TTS voice is not specifically verified as Nigerian-accented. Igbo and Tiv are outside the scope of this version.

## System Architecture

```mermaid
flowchart TD
    A[User uploads video and selects languages and voice] --> B[Gradio application]
    B --> C[FFmpeg: extract mono 16 kHz audio]
    C --> D[Silero VAD: detect speech regions]
    D --> E[NCAIR ASR: transcribe speech]
    E --> F{Source equals target?}
    F -- No --> G[N-ATLaS: translate text]
    F -- Yes --> H[Target-language transcript]
    G --> H
    H --> I[Subtitle formatting]
    H --> J[Target-language TTS]
    I --> K[SRT and VTT]
    J --> L[PCM WAV]
    L --> M[FFmpeg: MP3 encoding]
    K --> N[Gradio preview and downloads]
    L --> N
    M --> N
```

The pipeline executes in batch mode. Subtitle generation and TTS share the same transcript, avoiding duplicate transcription or translation. The application does not need a separately deployed REST API: Gradio connects the interface to the Python processing functions.

## How the Project Works

### 1. Video upload and input validation

The user uploads a video, selects its spoken language, chooses the desired output language, and selects an available audio voice. Gradio passes these values to `process_video()` through a button-click event. The application validates the file and language selections, disables repeated submissions, and creates an isolated output directory.

### 2. Audio extraction (FFmpeg)

FFmpeg removes the video stream and converts the source audio into a mono, 16 kHz, 16-bit PCM WAV file. This standardized input matches the requirements of the speech-processing modules.

Equivalent command:

```bash
ffmpeg -i input.mp4 -vn -ac 1 -ar 16000 -c:a pcm_s16le audio.wav
```

### 3. Voice Activity Detection (Silero VAD)

Silero VAD identifies speech regions and their start/end timestamps. The pipeline merges nearby regions and splits long sections into chunks no longer than 25 seconds, keeping them within the speech model's input window. This avoids unnecessary ASR processing of silent sections.

### 4. Automatic Speech Recognition (NCAIR ASR)

The ASR model is selected according to the source language. It converts each speech chunk into text and returns timestamped segments. A repetition guard retries suspicious repeated text and reduces persistent loops.

Illustrative segment:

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

Illustrative output:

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

The subtitle module converts the timestamped segments into readable cues and exports SRT and WebVTT files. It applies the team's formatting and timing rules:

- Up to two lines per subtitle, targeting 42 characters per line.
- Target on-screen duration of 1–7 seconds.
- Target reading speed of at most 17 characters per second.
- Timing adjustments to reduce overlaps and preserve readability.
- UTF-8 encoding and Unicode normalization for language-specific characters.

Dense dialogue can still exceed the reading-speed or timing targets. The generated VTT track is attached to the original video for browser playback; subtitles are not permanently burned into the video.

### 7. Text-to-Speech generation (new feature)

After subtitle export, `processing/tts.py` converts the translated text into speech using the selected target-language voice.

1. Sort segments chronologically.
2. Exclude empty, flagged, or explicitly wrong-language segments.
3. Normalize Unicode and split long text into manageable chunks without silently truncating words.
4. Load the selected pretrained model on the Colab runtime.
5. Synthesize a waveform for each chunk.
6. Write PCM audio incrementally with short pauses between chunks.
7. Export WAV and encode MP3 at 128 kbps using FFmpeg.
8. Return both file paths and the number of omitted segments.

MMS-TTS uses Hugging Face Transformers and the VITS architecture. Alternate voices may use Kokoro, Soro-TTS, or the optional TWB Hausa backend. Models are loaded on demand and cached to reduce repeated initialization.

**The generated audio is a continuous spoken transcript, not synchronized movie dubbing.** It can have a different duration from the original video and does not clone actors' voices or reproduce background music.

### 8. Results and application feedback

The pipeline yields `PipelineProgress` events for the interface and returns a `SubtitleResult` containing subtitle paths, table rows, optional audio paths, and an audio notice. Gradio updates the preview and download controls accordingly.

If TTS fails after subtitle generation, the application retains the subtitle results and displays an audio-specific error. If unreliable segments were excluded, the audio can be partial and the interface displays a warning. Changing input settings clears the previous results.

## Technology Stack

| Technology | Role | Reason for use |
| --- | --- | --- |
| Python | Application and AI integration | Common language across the team's processing modules |
| Gradio Blocks | Browser interface and event handling | Direct integration with Python functions and multimedia controls |
| FFmpeg / FFprobe | Audio extraction, media inspection, MP3 encoding | Reliable multimedia processing |
| Silero VAD | Speech detection | Separates speech from non-speech audio |
| NCAIR ASR | Speech-to-text | Focus on Nigerian languages and accents |
| N-ATLaS | Text translation | Nigerian-language translation with contextual prompts |
| llama-cpp-python | GGUF model inference | Supports quantized model execution and GPU offload |
| MMS-TTS / VITS | Text-to-speech | Pretrained checkpoints for the three target languages |
| Kokoro / Soro-TTS / TWB | Additional voice options | Alternative speech synthesis, subject to compatibility tests |
| PyTorch / Transformers | Neural model inference | Model loading and execution |
| NumPy / wave | Audio processing | Waveform handling and incremental PCM writing |
| Google Colab | Remote execution | Access to cloud CPU and GPU resources |
| Google Drive | Original project assets and GGUF checkpoint | Reuses existing team resources without modifying them |

## Project Structure

```text
Traducteur-TTS/
├── app.ipynb                    # Standalone Colab setup and launch notebook
├── app.py                       # Gradio controller and event handlers
├── README.md
├── UI/
│   ├── __init__.py
│   ├── editor.py                # Preview, subtitle table, audio player, downloads
│   ├── sidebar.py               # Video, languages, voice and Generate button
│   ├── shared.py                # Shared UI and progress helpers
│   └── workspace.css            # Existing visual design and audio styling
├── processing/
│   ├── pipeline.py              # Coordinates all processing stages
│   ├── tts.py                   # Speech synthesis and audio exports
│   ├── twb_worker.py            # Optional isolated Hausa multi-speaker backend
│   ├── make_subtitles.py        # Legacy subtitle utility
│   ├── subgroup_a/
│   │   ├── asr.py               # Speech recognition
│   │   ├── audio.py             # FFmpeg audio extraction
│   │   ├── vad.py               # Speech detection and chunking
│   │   ├── config.py            # ASR and audio settings
│   │   └── requirements.txt
│   ├── subgroup_b/
│   │   ├── translate.py         # N-ATLaS translation
│   │   └── glossary.csv         # Approved names and terminology
│   └── subgroup_d/
│       ├── subtitles.py         # Cue formatting and SRT/VTT export
│       └── config.py            # Subtitle timing settings
└── tests/
    ├── test_tts.py              # Unit and integration tests
    └── ui_smoke.py              # Gradio mock integration test
```

The original design assets and N-ATLaS weights are not bundled. The notebook copies them from the original shared Drive into the isolated Colab runtime. The notebook embeds the Python, CSS, CSV and dependency files; uploading the entire ZIP to Colab is unnecessary.

## Installation and Setup (Google Colab)

### Prerequisites

- Google account with access to the team's [original Drive folder](https://drive.google.com/drive/folders/1FRZY1biByxa6SKwtj6yNVX_FnDbrXtJT).
- Google Colab with a GPU runtime (T4 recommended when available).
- Hugging Face account with access to the gated NCAIR ASR models.
- Hugging Face read token authorized for those models.
- Existing N-ATLaS GGUF checkpoint and UI assets in Drive.

No AI model installation is required on the local computer.

### Step 1: Open the notebook

1. Extract the project ZIP into a folder named `Traducteur-TTS` on your Desktop if you want to edit the source locally.
2. Open [Google Colab](https://colab.research.google.com/).
3. Select **File > Upload notebook** and upload `app.ipynb`.
4. Select **Runtime > Change runtime type > T4 GPU**, if available.

### Step 2: Configure access and paths

Request access on the following model pages and accept any required terms:

- [Nigerian English ASR](https://huggingface.co/NCAIR1/NigerianAccentedEnglish)
- [Hausa ASR](https://huggingface.co/NCAIR1/Hausa-ASR)
- [Yoruba ASR](https://huggingface.co/NCAIR1/Yoruba-ASR)

Create a read token and add it to Colab Secrets as `HF_TOKEN`, enabling notebook access. Alternatively, use the notebook's interactive Hugging Face login. Never hardcode or commit the token.

The notebook expects the original project at:

```text
/content/drive/MyDrive/subtitler/
├── SubgroupB/models/N-ATLaS.Q4_K_M.gguf
└── SubgroupC/UI Interface/assets/
```

If the folder is shared with you, add a shortcut in My Drive or update `SOURCE_ROOT` in the setup cell to the correct mounted location.

### Step 3: Run the notebook

Execute the cells in order (or select **Runtime > Run all**). The notebook:

1. Mounts Drive and copies the original assets and GGUF file into the Colab runtime.
2. Writes the embedded application source to an isolated directory.
3. Installs the project dependencies, including FFmpeg, Gradio, Transformers and llama-cpp-python.
4. Checks GPU availability and Hugging Face model access.
5. Optionally tests additional Hausa speakers.
6. Runs automated logic tests, the mock UI test and real TTS smoke tests.
7. Launches Traducteur and prints a temporary Gradio URL and demo credentials.

Open the URL in your browser and sign in using the session credentials shown in Colab. Keep the runtime connected. If a dependency installation requires a runtime restart, follow the notebook instructions and rerun the setup cells.

### Runtime configuration

| Setting | Default | Purpose |
| --- | --- | --- |
| `SOURCE_ROOT` | `/content/drive/MyDrive/subtitler` | Read-only source project |
| `APP` | `/content/Traducteur-TTS` | Isolated runtime source |
| `MODEL_ROOT` | `/content/Traducteur-TTS-models` | Local Colab model files |
| `OUTPUT` | `/content/Traducteur-TTS-outputs` | Generated files and cache |
| `PERSIST_HF_CACHE` | `False` | Optionally cache Hugging Face files in a separate new Drive folder |
| `PREFETCH_ASR` | `False` | Optionally download accessible ASR checkpoints before launch |
| `RUN_TTS_SMOKE_TESTS` | `True` | Generate real sample speech before launch |
| `TEST_ENGLISH_KOKORO` | `True` | Test optional English voices |
| `TEST_SORO_ALTERNATIVES` | `True` | Test experimental Hausa and Yoruba alternatives |
| `ENABLE_HAUSA_MULTI_SPEAKER` | `False` | Opt in to the isolated TWB Hausa speaker backend |
| `TTS_DEVICE` | `cpu` | Run speech synthesis on the Colab CPU |
| `REQUIRE_DEMO_LOGIN` | `True` | Protect the temporary demo with session credentials |

The ASR model uses the GPU where available. N-ATLaS attempts GPU offload, while TTS defaults to the **Colab CPU**, not the user's local CPU, to conserve GPU memory. By default, only one ASR language model is kept resident between requests, and Gradio queues generation requests with a concurrency limit of one.

## Using the Application

1. Upload a video (the notebook configures a 200 MB upload limit).
2. Select its spoken language under **Source language**.
3. Select the desired **Target language**.
4. Choose one of the available audio voices; use Default (MMS) for the initial test.
5. Click **Generate subtitles & audio**.
6. Review the progress indicator, subtitle table and video preview.
7. Listen to the spoken transcript and download the required files.

### Example: English to Hausa

| Input / output | Example |
| --- | --- |
| Source video | `english_skit1.mp4` |
| Source language | Nigerian English |
| Target language | Hausa |
| Voice | Default (MMS) |
| Subtitle exports | `<video-stem>.ha.srt`, `<video-stem>.ha.vtt` |
| Audio exports | `translated.ha.wav`, `translated.ha.mp3` |

The file stem depends on the uploaded video's name. The intermediate extracted `audio.wav` is not the translated audio output.

## Voice Options

| Target language | Voices configured in the application |
| --- | --- |
| English | MMS default; Kokoro Heart (female), Michael (male), both US English |
| Hausa | MMS default; experimental Soro-TTS; optional TWB female and two male speakers |
| Yoruba | MMS default; experimental Soro-TTS |

Optional voices can be disabled when their smoke tests fail. No verified male/female labels are assigned to the single-voice Yoruba checkpoints. The TWB backend is disabled by default and requires its isolated environment and all three speaker tests to succeed before exposing those options.

## Testing and Evaluation

### Automated checks

In a configured runtime, from the project root:

```bash
python -m unittest discover -s tests -v
python tests/ui_smoke.py
```

The packaged implementation was previously reported to pass 11 automated tests and a Gradio mock integration test. These checks use simulated model inference and actual WAV/MP3 encoding; they are not evidence of real speech quality or translation accuracy. The README update does not rerun those tests.

### Live acceptance testing

- Run the notebook's MMS-TTS sample tests for English, Hausa and Yoruba.
- Upload a short English clip and generate Hausa, then Yoruba subtitles and speech.
- Verify the subtitle preview and that all four files download and play correctly.
- Test Hausa and Yoruba source videos after gated model access is confirmed.
- Test a same-language request and verify translation is skipped.
- Verify that changing the target language or video resets previous results.
- Confirm subtitle outputs remain available when audio generation fails.
- Ask fluent native speakers to assess pronunciation, intelligibility and naturalness.

Suggested evaluation metrics include Word Error Rate (WER) for ASR, chrF or BLEU for translation, subtitle cue validation, Mean Opinion Score (MOS) for synthesized speech, processing latency and real-time factor (processing time divided by media duration). These are evaluation methods, not measured results for this TTS extension.

## Troubleshooting

| Problem | Suggested solution |
| --- | --- |
| N-ATLaS model or UI assets not found | Check `SOURCE_ROOT`, Drive shortcut, folder structure and file permissions. |
| HTTP 401/403 from Hugging Face | Accept model terms, verify account access and authorize the `HF_TOKEN` secret. |
| NCAIR model unavailable | English may fall back to Whisper-small. Hausa and Yoruba report an error instead of silently using an unverified fallback. |
| CUDA out of memory | Use a shorter clip, restart the runtime if needed and keep TTS on the Colab CPU. |
| llama-cpp installation or GPU offload fails | Review the notebook's CUDA wheel selection and compatible runtime versions. |
| Optional voice fails | Use Default (MMS) and inspect the optional backend's smoke-test output. |
| No generated audio | Review Colab logs and translation flags. If all usable target-language text is excluded, audio cannot be generated. |
| Gradio link stops working | Reconnect to Colab and relaunch the app; links are temporary. |
| Downloads no longer available | Regenerate files if the runtime or temporary cache has expired. |

## Limitations and Future Work

The application is a research prototype. The packaged TTS extension still requires live Colab end-to-end verification. Output quality depends on ASR accuracy, translation quality and the selected speech model. The translation flags are heuristic and do not guarantee correct language or meaning. Free Colab resources and runtime duration vary, and long movies have not been validated by the packaged tests.

Possible extensions include synchronized multilingual dubbing, subtitle editing, automatic language identification, speaker diarization, improved Nigerian-accented voice options, expanded language support, head-start playback, and a permanent deployment with stronger access controls and file-retention policies.

## Project Contributions

| Subgroup | Responsibility |
| --- | --- |
| A | Video/audio sourcing, FFmpeg audio preparation, Silero VAD and NCAIR ASR |
| B | Transcript review, glossary, N-ATLaS translation and translation quality checks |
| C | Pipeline integration (Okewu Jeremiah), application interface and demonstration (Oryiman Orhem) |
| D | Subtitle formatting, timing validation and file export |

The TTS extension builds on the integrated Subgroup C application and the existing outputs of Subgroups A, B and D. It uses pretrained models rather than training a new model from scratch.

## Model Sources and Responsible Use

- [MMS English](https://huggingface.co/facebook/mms-tts-eng), [MMS Hausa](https://huggingface.co/facebook/mms-tts-hau), [MMS Yoruba](https://huggingface.co/facebook/mms-tts-yor)
- [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M)
- [Soro Hausa](https://huggingface.co/Shinzmann/soro-tts-hau), [Soro Yoruba](https://huggingface.co/Shinzmann/soro-tts-yor)
- [TWB Hausa TTS](https://huggingface.co/CLEAR-Global/TWB-Voice-Hausa-TTS-1.0)

The package documents noncommercial restrictions for MMS, Soro and TWB and Apache 2.0 for Kokoro. Verify each current model license and the original ASR/translation terms before redistribution or commercial use. Use videos for which you have permission, avoid confidential uploads through public share links, and clearly identify the audio as AI-generated. Do not distribute access tokens or session passwords.

## Original Project References

- [Shared team project](https://drive.google.com/drive/folders/1FRZY1biByxa6SKwtj6yNVX_FnDbrXtJT)
- [Subgroup C UI and integration source](https://drive.google.com/drive/folders/1AeG4g7PAT7JEEVnsJICIxmk7_zjjPEqE)
- [Original Colab notebook](https://drive.google.com/file/d/1Lf5mKwKLtZedT3djEBbKoe-UWAz6MMch/view)

This independent extension reads the original files without modifying them. Generated files and models remain in the transient Colab runtime by default; optional persistent caching uses a separate folder.
