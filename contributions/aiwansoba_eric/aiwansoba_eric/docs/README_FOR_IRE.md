# For Ire David (Subgroup B): ASR output from Subgroup A

## What is in this folder

`transcripts/` (next to this file) has one JSON file per clip, in the shared hand-off format:

| File | Language | Clip length |
| :---- | :---- | :---- |
| english\_skit1.json | en | 88 s |
| yoruba\_skit1.json | yo | 128 s |
| igbo\_skit1.json | ig | 116 s |
| hausa\_skit1.json | ha | 128 s |

## IMPORTANT: this is raw model output

The text is exactly what the speech model produced. It contains errors (for example the English clip starts "bro, please can you stop buying alarma can help me buy food?"). Your cleanup step is expected to fix spelling, names, tone marks and Pidgin words. Do not treat the text as final.

## Format

```json
[{"id": 1, "start": 12.48, "end": 15.92, "lang": "yo", "text": "..."}]
```

- `id` starts at 1 and counts up. `start` and `end` are seconds from the start of the clip, and start \< end.  
- Segments are in time order. `lang` is one of en, yo, ig, ha. Files are UTF-8, so keep `ensure_ascii=False` / UTF-8 when reading and writing (tone marks and Hausa letters ƙ ɗ ɓ must survive).

## Things your cleanup should expect (from reading the code, listening check still in progress)

- Text comes straight from the model. Punctuation and capitalisation are not guaranteed.  
- A segment is one audio chunk of about 3 to 25 s unless the text had sentence punctuation, in which case it is split on `. ! ?` and the times inside the chunk are estimated from text length (not exact).  
- Neighbouring chunks overlap by up to 0.3 s (padding), so a word at a boundary can appear twice.  
- Likely error types to fix: missing tone marks (Yoruba), names, Pidgin and code-switched words, Igbo and Hausa special letters. Eric will add the confirmed list to `KNOWN_ERRORS.md` after comparing with Abdullahi's references.  
- Speech models can repeat a phrase or invent text on music or silence. Treat very repetitive segments with suspicion.

## Who to ask

Aiwansoba Eric (speech recognition) for anything about these files.