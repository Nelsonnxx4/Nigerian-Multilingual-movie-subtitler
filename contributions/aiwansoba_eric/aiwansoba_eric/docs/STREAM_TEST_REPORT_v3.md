# transcribe_stream() test report

**Part:** Subgroup A, speech recognition (asr.py)
**Tested by:** Aiwansoba Eric, in Google Colab
**Date:** 12 Dec 2026
**Hardware:** Tesla T4 GPU (confirmed in the notebook before the test ran)
**Function:** `transcribe_stream(wav_path, lang)` in `SubgroupA/code/asr.py`
**Notebook:** `Stream_Test_GPU.ipynb` (steps 1 to 6; the step 1 cell stops the test if no GPU is present)

## 1. What it is

`transcribe_stream` is a generator. It cuts the audio at pauses with Silero VAD, transcribes one chunk at a time, and yields each segment (`id`, `start`, `end`, `lang`, `text`) in time order, so playback can start before the whole clip is processed. It shares one internal generator with `transcribe_all`, so both return the same segments.

## 2. Results

Each clip was run through `transcribe_stream` and then `transcribe_all`. The model was loaded before the timer started, so loading time is not counted.

| Clip | Audio | Segments | First segment | Total | Real-time factor | Same as transcribe_all | In time order | Arrived one by one | Max overlap | Loop guard caught |
|---|---|---|---|---|---|---|---|---|---|---|
| yoruba_clip1 | 90 s | 14 | 2.4 s | 11.2 s | 0.12 | True | True | True | 0.0 s | 0 |
| hausa_skit1 | 128 s | 16 | 2.7 s | 17.1 s | 0.13 | True | True | True | 0.1 s | 1 |
| english_skit1 | 88 s | 9 | 2.3 s | 5.4 s | 0.06 | True | True | True | 0 | 0 |

- A real-time factor below 1 means faster than playback.
- "Audio" is the full length of the audio file.
- The first segment arrives after about 2.3 to 2.7 s on every clip. Most of that time is reading the audio and running VAD before the first chunk is transcribed.
- `transcribe_stream` returned exactly the same segments (start, end and text) as `transcribe_all` on all three clips.
- On the Hausa clip the loop guard caught one repetition loop (the 66 to 80 s chunk); the chunk was decoded again with beam search.

## 3. Early-stop test

Taking only 2 segments from `transcribe_stream` on `yoruba_clip1` and then stopping returned after **2.3 s**, compared with 11.2 s for the whole clip. This shows the generator produces chunks on demand and stops when it is not asked for more.

## 4. Notes on the run

- The first time the notebook was run in a fresh session, the first clip (`yoruba_clip1`) showed a first segment at 29.6 s and a total of 38.1 s. A rerun in the same session gave the figures above (2.4 s and 11.2 s). The likely cause is one-off start-up cost on the first run (loading VAD and warming up the GPU), but this was not confirmed. The correctness results were identical in both runs.
- The figures above are from the rerun.

## 5. Known limits

- VAD runs over the whole clip first, so the first segment is not instant (about 2 to 3 s here).
- Neighbouring segments can overlap by about 0.1 s because of VAD padding.
- Times inside a long chunk that is split into several segments are estimated from text length.
- A 5-minute clip would take roughly 20 to 40 s at these real-time factors. This is an extrapolation, not a measured 5-minute run.
- Transcript accuracy (word error rate) has not been measured; it needs Abdullahi's reference transcripts.

## 6. How to rerun

Open `Stream_Test_GPU.ipynb` in Colab, choose a T4 GPU runtime, sign in with the Google account that owns the `movie-subtitler` folder, and run the cells from the top. Pass means: same as transcribe_all True, in time order True, arrived one by one True, and a first segment well before the total time.
