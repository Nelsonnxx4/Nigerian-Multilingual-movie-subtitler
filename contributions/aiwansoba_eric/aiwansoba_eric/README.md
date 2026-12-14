# Aiwansoba Eric

**Role:** Subgroup A (speech recognition)

Speech to timed text: Silero VAD splits the audio at pauses, then the NCAIR Whisper models transcribe each chunk. Also tested NaijaVox-V1 against NCAIR and ran the streaming speed test.

## Files

- `asr.py, vad.py, audio.py, config.py` - speech recognition code used by the app
- `requirements.txt` - packages for this part
- `smoke_test.py` - quick check that the models load and run
- `make_subtitles.py` - first subtitle writer (later extended by Aroniyo)
- `notebooks/` - subgroupA_colab, Stream_Test_GPU, compare_asr
- `results/` - NCAIR vs NaijaVox comparison
- `outputs/` - ASR segments for the three clips
- `docs/` - stream test report and hand-off notes

## Place in the app

processing/subgroup_a/ (asr.py, vad.py, audio.py, config.py, requirements.txt)
