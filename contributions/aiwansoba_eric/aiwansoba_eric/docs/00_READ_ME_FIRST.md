# Subgroup A (Speech to Text) submission: Aiwansoba Eric

| Folder / file | For | What it is |
|---|---|---|
| code/ | Okewu Jeremiah (repo) + whole group | config.py, vad.py, asr.py, audio.py, requirements, README, helper tools |
| transcripts/ | Ire David (Subgroup B) | ASR output for 4 clips (en, yo, ig, ha) in the shared JSON format |
| README_FOR_IRE.md | Ire David | Format and warnings about the text |
| KNOWN_ERRORS.md | Ire David | Error list, to be filled after comparing with Abdullahi's references |
| timing_for_surrayyah.md | Surrayyah Abubakar | First timings; the 5-minute number is pending |
| data/manifest.csv | everyone | Clip list (Asher's file) |

## Status
- DONE and tested: model ids (all four load), vad.py (chunks all <= 25 s), transcribe_all for en, yo, ig, ha.
- WRITTEN, NOT YET TESTED: transcribe_stream (head-start version).
- PENDING: 5-minute timing (needs a 5-minute clip from Asher); KNOWN_ERRORS.md (needs Abdullahi's references).
- The transcripts are raw model output and contain errors.
- Everyone needs their own Hugging Face account, accepted terms on the four NCAIR1 model pages, and their own token.
  Never share or commit a token.
