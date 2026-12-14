# Group 3: Multi-Lingual Movie Subtitler

## Project walkthrough, 10 December 2026

The work is listed in the order the system runs: video, audio, speech recognition, translation, subtitles, interface. Each link opens the file or folder in the shared Drive.

## 1\. Video and audio sourcing (Asher Gbolahan)

Three clips were downloaded from YouTube, cut to under 2 minutes, converted to a format that plays on any device, and converted to 16 kHz mono audio for speech recognition.

- Sourcing notebook: [data\_sourcing.ipynb](https://colab.research.google.com/drive/1OvuMEHGiaWQYgvCSYIzXgGG5ZVBxPjAK)  
- Clips: [english\_skit1\_final.mp4](https://drive.google.com/file/d/1KXTJqOoHTV4bwd5icC9o6LDN3P4afRkX/view), [hausa\_skit1\_final.mp4](https://drive.google.com/file/d/19g_Gs-IATXgWk8pH7v_fPg_0hr4Hywr7/view), [yoruba\_clip1\_final.mp4](https://drive.google.com/file/d/1z8umJaus8sMS7AwuylGOPazyHqKyI6k5/view)  
- Audio folder: [audio](https://drive.google.com/drive/folders/1zVeKA8KsbH9srcokRBVE-YvCPCLO-Bcd)  
- Clip sources: [manifest\_FIXED.csv](https://drive.google.com/file/d/1HMaGq2WRaV6A4XJmaqNJRMlcBzaWLcSP/view)

## 2\. Speech recognition (Aiwansoba Eric)

The NCAIR speech models for Nigerian English, Hausa and Yoruba, with Silero VAD to cut the audio at pauses. Both a whole-clip version and a streaming version are implemented.

- Code: [asr.py](https://drive.google.com/file/d/1aa3OlFWMyFkxhdwuviyDuXnRkMYAiJky/view), [vad.py](https://drive.google.com/file/d/1M_y99cuHkBFuU9iSb7T6OS03OR1Xboip/view), [code folder](https://drive.google.com/drive/folders/1XIihXQLn86iv4SW67KtyquPWMrHJJaGY)  
- Output: [transcripts folder](https://drive.google.com/drive/folders/1EW2ulSfQJKOR4yuHVa6OcUOtJyVSn4Ko)  
- Testing: [STREAM\_TEST\_REPORT\_v2.md](https://drive.google.com/file/d/1GcBszNQajqdNttt7PiYvMom9Dbg0QUXL/view), [timing\_for\_surrayyah.md](https://drive.google.com/file/d/1ujy3xgtNWqLF2UFVklJZA8Sv_kSHvIw7/view)  
- Error analysis: [KNOWN\_ERRORS\_FIXED.md](https://drive.google.com/file/d/1iWrzRHo8g8TVD-6Fv7d5I6-KYMBS71xc/view)

Result: 0.14 s of processing per second of audio on a Colab T4. Word error rate about 40% (English) and 65% (Hausa).

## 3\. Reference transcripts and language checking (Abdullahi Labaran)

Corrected transcripts and approved translations used to measure accuracy, plus the spelling rules and the list of names the system must keep unchanged.

- [Abdullahi\_SubgroupB folder](https://drive.google.com/drive/folders/18oAnBGfRAK5tE8G9m6xF6RT16NKbCdYT)  
- [references](https://drive.google.com/drive/folders/1Dps5275nzFmYiCwLzsbGVcnGg1HDDoHn) (English and Hausa)  
- [style\_guide.md](https://drive.google.com/file/d/1KGUtMUWKTpkB31jZwtlRNbQfvPxbsWfr/view), [glossary.csv](https://drive.google.com/file/d/1wLu_UD3q701-5jJiXZWjga-8q6xxvh7q/view), [test\_lines.csv](https://drive.google.com/file/d/1ChEgDcDBJEsGuABTKOcp17orBal9pzrk/view)

## 4\. Translation with N-ATLaS (Ire David)

N-ATLaS (4-bit GGUF) running on a free Colab T4 GPU, translating between English, Hausa and Yoruba in batches, with batch sizes 5, 10 and 15 compared.

- Notebook: [llm\_notebook\_step8\_en\_yo\_ha.ipynb](https://colab.research.google.com/drive/1Gcq5ckiAMlze_oYPDrVizyfq-0fo4JGU)  
- Output: [logs folder](https://drive.google.com/drive/folders/1_yaBv46mjci7KwU4dTaJeCSzIP0H6N3L), for example [english\_skit1\_en\_to\_yo.json](https://drive.google.com/file/d/1QOu3m6FI9ywkNODUQUvBUyiGjwYE6cFy/view)  
- Timing: [step8\_summary.csv](https://drive.google.com/file/d/1nUJzLXZvNmQlnfxwX8xqTCDukA-olOeA/view), [step8\_timing\_chart.png](https://drive.google.com/file/d/1cuSoAwbAqLo6jp6Ic2IHfPS3QJAbkai7/view), [step8\_message.txt](https://drive.google.com/file/d/14PMTuS4jvDbPqYd871DrV7x41O3nHCJI/view)

Result: 0.49 s of processing per second of audio. English to Yoruba reads well; Hausa to English scored 27 chrF overall.

## 5\. Subtitle files (Aroniyo Favour)

Turns timed text into readable subtitles (2 lines of up to 42 characters, 1 to 7 seconds on screen, no overlaps) and writes .srt and .vtt files.

- Code: [subtitles.py](https://drive.google.com/file/d/1h5QTUFINr8bzdtCzpU7NEQzC4ymanpxN/view)  
- Tests: [test\_log.txt](https://drive.google.com/file/d/1ab5Q3gQjk-RUsuMaIcc81CF7Wxizm2-t/view) (5 of 5 pass)  
- Visual checks: [checks folder](https://drive.google.com/drive/folders/18TgzKuE1As5_kzSSPjH_8FwHiWkCEiQ0)  
- Documentation: [README\_SUBTITLES.md](https://drive.google.com/file/d/1zMgMWRsrcLI-mJxD6Mnyix6ALVXqAShf/view), [REPORT\_SECTION\_Aroniyo.md](https://drive.google.com/file/d/1cYOal9LVIKrPIoecyuYUEQHJs63b0dgk/view)  
- Yoruba clip with subtitle track: [demo folder](https://drive.google.com/drive/folders/1WlF1BCWVEBFPIjNZLaftoLOLUCzmK8XK)

## 6\. Interface and pipeline (Oryiman Orhem, Okewu Jeremiah)

A Gradio app where a user uploads a video, chooses the languages, and gets a player with subtitles and download buttons. The pipeline links audio extraction, speech recognition and subtitle generation. Translation is not yet connected.

- Interface: [app.py](https://drive.google.com/file/d/1AvX9xwC_yRavs6gLivdatQ9R0ZlLqDev/view), [UI Interface folder](https://drive.google.com/drive/folders/1AeG4g7PAT7JEEVnsJICIxmk7_zjjPEqE)  
- Pipeline: [pipeline.py](https://drive.google.com/file/d/1zr0rmV3V8THrIBnxPzgn1SRHelrO6OKJ/view)

## 7\. Evaluation and documentation (Surrayyah Abubakar)

Not yet started. The results gathered so far are in the progress report.

## Progress report

[PROGRESS\_REPORT\_10Dec.md](https://drive.google.com/file/d/1ObgEh9Q4ui4T3Y1vsVbLWP1ZKoIOw0aM/view): work completed, results, limitations and remaining work.