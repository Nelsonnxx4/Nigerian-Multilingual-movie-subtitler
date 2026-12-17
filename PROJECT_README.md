# Multi-Lingual Movie Subtitler (Group 3)

Takes a Nigerian video in English, Hausa or Yoruba and makes timed subtitles in the same language or translated into another one. Data Science Advanced, Group 3.

## How it works

1. Extract the audio from the video (16 kHz mono WAV, ffmpeg).
2. Cut the audio at pauses with Silero VAD (chunks under 25 s).
3. Turn speech into timed text with the NCAIR Whisper models.
4. Translate with N-ATLaS (4-bit GGUF) if the subtitle language is different.
5. Write SRT and VTT subtitle files.
6. Show the video with subtitles in a Gradio app (Traducteur).

## Models

| Step | Model |
| --- | --- |
| Voice activity detection | Silero VAD |
| Nigerian English speech | NCAIR1/NigerianAccentedEnglish |
| Hausa speech | NCAIR1/Hausa-ASR |
| Yoruba speech | NCAIR1/Yoruba-ASR |
| Translation | N-ATLaS, 4-bit GGUF (Q4\_K\_M) |

The NCAIR models are gated on Hugging Face: sign in, open each model page and accept the terms before running.

## Model file (not in this repo)

The translation model file `N-ATLaS.Q4_K_M.gguf` is about 5 GB, which is over GitHub's file size limit, so it is not in this repo. The original model is at https://huggingface.co/NCAIR1/N-ATLaS. Put the GGUF file in `SubgroupB/models/` inside the project folder on Google Drive.

## How to run (Google Colab)

1. Put the project folder in Google Drive as `MyDrive/subtitler` (if it is shared with you, add a shortcut to My Drive with the same name).
2. Open `run_app.ipynb` in Colab.
3. Runtime → Change runtime type → T4 GPU.
4. Run the cells from the top. Allow Drive access and log in to Hugging Face when asked.
5. Open the `gradio.live` link printed by the last cell.
6. Upload a video, pick the spoken and subtitle language, and click Generate.

The first run takes about two minutes, mostly loading the models.

## Folders

Each member's work is in their own folder, with its own README.

| Folder | Member | Part |
| --- | --- | --- |
| asher\_gbolahan | Asher Gbolahan | Data sourcing, clips, group lead |
| aiwansoba\_eric | Aiwansoba Eric | Speech recognition |
| abdullahi\_labaran | Abdullahi Labaran | Reference transcripts, translations, glossary |
| ire\_david | Ire David | Translation with N-ATLaS |
| aroniyo\_favour | Aroniyo Favour | Subtitle files |
| okewu\_jeremiah | Okewu Jeremiah | Pipeline |
| oryiman\_orhem | Oryiman Orhem | Gradio app |
| surrayyah\_abubakar | Surrayyah Abubakar | Evaluation |

## Results

| Measure | Result |
| --- | --- |
| WER, English skit | 40.6% |
| WER, Hausa skit | 64.6% (94.0% with one looped line) |
| WER, Yoruba clip | Not measured, no checked transcript |
| chrF, Hausa → English | 19.6 → 36.2 after the fix |
| chrF, English → Hausa | 40.0 |
| Speed (s per s of audio) | 0.11–0.28 ASR, 0.13–0.28 translation |
| Subtitle unit tests | 5 of 5 pass |

## Limits

- One short clip per language, so scores are rough.
- Each video is treated as one language (no code-switching).
- Needs a GPU; the app shows the video after all subtitles are ready.
