# Subgroup B handoff for Ire David

This folder contains Abdullahi Labaran's current language-reference and testing materials for the supplied `skit1` transcripts.

## Files to use

- `style_guide.md` — spelling, writing, and subtitle conventions for the four languages.
- `test_lines.csv` — supplied test lines, source text, cleaned text where available, and approved reference translations.
- `glossary.csv` — names, places, and terms to preserve consistently.
- `transcripts/` — the four supplied language transcript JSON files.
- `references/` — English and Hausa reference subtitles, plus the two approved cross-language translations.

## Approved translations

1. `references/hausa_skit1.en.translation.srt` — Hausa → English, reviewed and approved by Abdullahi.
2. `references/english_skit1.ha.translation.srt` — English → Hausa, reviewed and approved by Abdullahi.

## Suggested testing workflow

Use `test_lines.csv`, `style_guide.md`, and `glossary.csv` as the language-quality inputs when testing prompt changes. Preserve the source line IDs and compare model output against the available cleaned text and approved translations. Keep names unchanged and follow the style guide.

The English and Hausa wording and translations in this handoff have been checked by Abdullahi. The other supplied transcript files are included as received for the team's workflow.

