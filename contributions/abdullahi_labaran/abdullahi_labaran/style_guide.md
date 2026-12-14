# Subgroup B — Subtitle Style Guide

## Purpose
Use this guide when cleaning transcripts and preparing reference subtitles. Preserve the speaker's intended meaning and natural Nigerian speech; do not rewrite dialogue into unnecessarily formal language.

## Yoruba
- Preserve tone marks where they are present and known.
- Retain the correct dotted letters: **ẹ, ọ, ṣ**.
- Do not guess missing tone marks or silently rewrite unverified Yoruba ASR. Mark uncertain wording for a fluent Yoruba reviewer.

## Igbo
- Retain the correct dotted letters: **ị, ọ, ụ, ṅ**.
- Preserve the speaker's intended wording and natural expression.
- Do not silently rewrite unverified Igbo ASR. Mark uncertain wording for a fluent Igbo reviewer.

## Hausa
- Preserve Hausa-specific hooked letters where required: **ɓ, ɗ, ƙ, ƴ**.
- Keep Hausa wording natural and consistent; do not replace Hausa expressions with English unless the speaker actually code-switches.
- Preserve meaningful code-switching and names.

## Numbers, names, and borrowed words
- Keep personal names, place names, brand names, and other proper nouns in their spoken/original form.
- Do not translate proper names.
- Use a consistent spelling for recurring names and terms; record confirmed forms in `glossary.csv`.
- Write numbers consistently within a clip. Prefer the form that best supports readability and matches the team's subtitle convention.

## Nigerian English and Pidgin
- Preserve natural Nigerian English and Pidgin expressions.
- Do not convert Pidgin into formal Standard English if doing so changes the speaker's voice or meaning.
- Keep code-switched words when they are part of the spoken dialogue.

## Fillers and discourse markers
- Retain meaningful fillers and conversational markers such as **“ehn”** and **“abi”** when they contribute to tone, emphasis, turn-taking, or meaning.
- Remove only accidental noise or repeated sounds that do not contribute to the dialogue, and apply that consistently.

## Sound and uncertainty tags
- Use square-bracket tags consistently:
  - `[music]` for audible music relevant to the subtitle.
  - `[inaudible]` when speech is present but cannot be understood.
- Do not invent dialogue to fill inaudible sections.
- Use other non-speech labels only when they help the viewer understand the audio.

## Subtitle text and timing
- Keep each subtitle concise and readable without changing the meaning.
- Preserve the supplied segment order and timestamps unless the timing lead approves a correction.
- Do not silently remove overlaps or alter timing. Flag suspected timing issues for review.
- Use UTF-8 encoding so Nigerian-language characters and diacritics are preserved.

## Review and reference status
- Mark text as verified only after checking it against the audio/video or receiving confirmation from a fluent reviewer.
- Keep original ASR drafts separate from corrected reference transcripts.
- Label assistant-generated translations as drafts until designated fluent reviewer approves them.
