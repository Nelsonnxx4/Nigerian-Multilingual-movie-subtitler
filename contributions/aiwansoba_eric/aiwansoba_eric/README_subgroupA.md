# Subgroup A — Speech to Text (Asher Gbolahan + Aiwansoba Eric) — FIXED 8 Dec

Turns a Nigerian video into timed text. Output goes to Subgroup B as JSON.

## What was fixed on 8 Dec (files ending in _FIXED)
| File | Fix |
|---|---|
| config_FIXED.py | Default folder is now the shared `subtitler` folder (was `movie-subtitler`, which only existed on Eric's Drive). |
| asr_FIXED.py | Adds the missing space when the model glues sentences ("later.it" -> "later. it"), so long chunks also split into separate subtitle lines; segments can no longer overlap in time (each starts no earlier than the previous one ends). |
| subgroupA_colab_FIXED.ipynb | Runs the code straight from the Drive folder (no GitHub repo needed), uses the real clip names, and uses any *_FIXED.py file automatically. |
| manifest_FIXED.csv | Lists only the four clips the project uses: english_skit1, igbo_clip1, hausa_clip1, yoruba_clip1. Asher: fill in the cells marked FILL IN. |
| transcripts/english_skit1_FIXED.json | The English transcript with the spacing and overlap fixes applied. |

To use the fixes permanently: delete the old file and rename the _FIXED one to the original name (e.g. asr_FIXED.py -> asr.py). The fixed notebook already works before renaming.

## Hand-off format
```json
[{"id": 1, "start": 12.48, "end": 15.92, "lang": "yo", "text": "..."}]
```
Times are seconds from the start of the clip. Languages: en, yo, ig, ha.

## Status
| Part | Status |
|---|---|
| Model ids (NCAIR1/NigerianAccentedEnglish, Yoruba-ASR, Igbo-ASR, Hausa-ASR) | verified, all load |
| vad.py | tested: all chunks <= 25 s |
| asr.py transcribe_all | tested on en, yo, ig, ha |
| asr.py transcribe_stream (head start) | tested: first segment after about 3 s |
| Speed | about 0.13-0.14 s of processing per second of audio on a Colab T4 |
| Clips used by the project | english_skit1, igbo_clip1, hausa_clip1, yoruba_clip1 (the old Hausa, Igbo and Yoruba skits are no longer used) |
| Accuracy | English WER 40% vs Abdullahi's reference; the new Igbo, Hausa and Yoruba clips are not transcribed yet |

## Setup (each person, once)
1. Free Hugging Face account. Accept the terms on all four model pages:
   NCAIR1/NigerianAccentedEnglish, NCAIR1/Yoruba-ASR, NCAIR1/Igbo-ASR, NCAIR1/Hausa-ASR
2. Make your own read token and log in. Never share or commit a token.
3. Open subgroupA_colab_FIXED.ipynb in Colab with a GPU (T4) runtime and run the cells in order.
