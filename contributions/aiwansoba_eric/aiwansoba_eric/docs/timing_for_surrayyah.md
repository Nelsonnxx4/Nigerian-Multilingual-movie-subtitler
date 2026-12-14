# ASR timing (Colab T4), updated 5 Dec 2026

Measured with the updated asr.py, model already loaded (loading time not included):

| Clip | Audio | Processing | Real-time factor |
|---|---|---|---|
| Hausa | 119.0 s | 17.2 s | 0.14 (includes one re-decoded chunk that took 8.2 s) |
| Yoruba | 126.0 s | 16.6 s and 16.7 s (two runs) | 0.13 |

Estimate for one 5-minute (300 s) clip: about 40 s of processing (0.13 to 0.14 x 300). This is an extrapolation from the two clips above, NOT measured on a real 5-minute clip. Add model loading on a fresh session (the model download took about a minute on first load).

Head start (transcribe_stream, Yoruba): first segment after 3.0 s. About 2.6 s of that is reading the audio and running VAD over the whole clip; the first chunk itself took 0.35 s.

Processing is well under real time (0.13 to 0.14 s per second of audio), so a head start of about a minute is more than enough on these numbers.
