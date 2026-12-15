# Subgroup D: subtitles.py (Aroniyo Favour)

Turns translated segments from Subgroup B into readable, timed subtitles and saves them
as `.srt` and `.vtt` files (UTF-8) that VLC and web browsers can open.

## What is in this folder

| Folder / file | For | What it is |
|---|---|---|
| `code/subtitles.py` | Okewu Jeremiah (repo) | The module: `to_cues`, `build_cues`, `save_files`, `make_subtitles`, `check_cues`, `mux_command` |
| `code/config.py` | Okewu Jeremiah | Eric's `config.py` with a new **Subtitles** section at the end (the `SUB_*` values) |
| `code/test_subtitles.py` | everyone | 5 quick tests: `python test_subtitles.py` |
| `subtitles/` | Surrayyah Abubakar, Oryiman | Subtitle files for the real clips: `<video>.<lang>.srt` / `.vtt` |
| `demo/yoruba_clip1_final.subs.mkv` | demo | The Yoruba clip with the subtitle track inside (VLC: Subtitle > Sub Track) |
| `checks/` | report | Frames from the real videos with the subtitles drawn on, plus a browser screenshot |
| `REPORT_SECTION_Aroniyo.md` | Surrayyah Abubakar | My section for the final report |

## How to use it

**Whole-video version (pipeline.py):**
```python
import subtitles
cues, srt, vtt = subtitles.make_subtitles(segments, video_path, lang="ha")
# writes config.SUBTITLE_DIR/<video>.ha.srt and <video>.ha.vtt
```
`segments` can be the list from Subgroup B or the path to their JSON file. If `lang` is left out,
it is taken from the segments.

**Head-start version (live player, Okewu and Oryiman):**
```python
prev_end = None
for seg in translated_segments_as_they_arrive:
    for cue in subtitles.to_cues(seg, prev_end=prev_end, video_end=video_length):
        player.add(cue)            # {"start": s, "end": s, "text": "line 1\nline 2"}
        prev_end = cue["end"]
```
Passing `prev_end` makes sure a new subtitle never overlaps the one already on screen.

**Command line:** `python subtitles.py segments.json --video clips/hausa_skit1_final.mp4 --out subtitles/`

**All languages in one video (optional extra):** `subtitles.mux_command(video, [(srt, lang), ...], out.mkv)`
returns the FFmpeg command. For four tracks it looks like:
```
ffmpeg -y -i V.mp4 -sub_charenc UTF-8 -i V.en.srt -sub_charenc UTF-8 -i V.yo.srt \
  -sub_charenc UTF-8 -i V.ig.srt -sub_charenc UTF-8 -i V.ha.srt \
  -map 0:v -map 0:a? -map 1 -map 2 -map 3 -map 4 -c:v copy -c:a copy -c:s srt \
  -metadata:s:s:0 language=eng -metadata:s:s:0 "title=Nigerian English" \
  -metadata:s:s:1 language=yor -metadata:s:s:1 title=Yoruba \
  -metadata:s:s:2 language=ibo -metadata:s:s:2 title=Igbo \
  -metadata:s:s:3 language=hau -metadata:s:s:3 title=Hausa \
  -disposition:s:0 default V.subs.mkv
```
Nothing is re-encoded, so it takes a second or two.

## Reading rules (config.py)

| Setting | Value | Meaning |
|---|---|---|
| `SUB_MAX_LINES` | 2 | lines per subtitle |
| `SUB_MAX_LINE_CHARS` | 42 | characters per line |
| `SUB_MIN_DURATION_S` / `SUB_MAX_DURATION_S` | 1.0 / 7.0 | time on screen |
| `SUB_MAX_CPS` | 17 | reading speed, characters per second |
| `SUB_GAP_S` | 0.1 | gap between subtitles, so they never overlap |
| `SUB_MAX_EARLY_S` / `SUB_MAX_DELAY_S` | 0.5 / 4.0 | how far a subtitle may move to get enough reading time |
| `SUB_TOP_POSITION_VIDEOS` | `["english_skit1"]` | clips with captions already burned into the picture; ours go at the top |

**Asher Gbolahan: please confirm these values** (the plan asks for them to be agreed with you).

## How it works

1. **Clean the text** without changing words: Unicode NFC (tone marks show as one letter), extra
   spaces removed, a space added where the model glued two sentences, and a model loop
   ("kai kai kai kai …") cut to three words and "…".
2. **Split long segments** into the fewest pieces that fit in 2 × 42 characters and 7 seconds.
   Pieces end at `. ! ?` first, then `, ; :`, then between words, and have similar lengths.
   Each piece gets a share of the segment's time in proportion to its length.
3. **Fix the timing**: no overlaps (0.1 s gap), at least 1 s and at most 7 s on screen, at most
   17 characters per second, and everything inside the video. When speech is denser than
   17 characters per second, the subtitle ends later and the next one starts a little later
   (never more than 4 s). If the next subtitle has no time to spare, this one may start up to
   0.5 s early. Back-to-back repeats with the same words (Hausa "da gaske." twice) become one subtitle.
4. **Break each subtitle into two lines** near the middle, at a space, with both lines ≤ 42 characters.
5. **Write the files**: SRT uses `00:01:02,500` (comma), VTT starts with `WEBVTT` and uses
   `00:01:02.500` (dot). Both are UTF-8.

## Test results (9 Dec 2026, real clips from the shared Drive)

Input: Subgroup B's files in `SubgroupB/data` (English, Hausa, Yoruba). There is no Igbo file
from Subgroup B and no Igbo video yet, so Igbo was tested on the text from Eric's
`igbo_skit1_final.srt` (file and letter check only).

| Clip | Segments | Subtitles | Shortest / longest | Fastest reading | Largest shift | Rule problems |
|---|---|---|---|---|---|---|
| english_skit1 (88 s) | 9 | 16 | 1.8 / 7.0 s | 17.0 cps | 2.5 s later | 0 |
| hausa_skit1 (128 s) | 17 | 28 | 1.4 / 6.4 s | 17.0 cps | 1.5 s later | 0 |
| yoruba_clip1 (90 s) | 14 | 18 | 1.0 / 6.4 s | 14.3 cps | 0.1 s later | 0 |
| igbo_skit1 (text only) | 27 | 30 | 1.0 / 6.4 s | 16.4 cps | 0.4 s later | 0 |

* FFmpeg's SRT and WebVTT readers read all 8 files with the right number of subtitles.
* Chromium loaded every `.vtt` as a `<track>` next to its video. It read the right number of
  subtitles, showed the right text at the checked times, and drew Yoruba tone marks correctly.
* The subtitles were drawn onto real frames of each video with FFmpeg.
  Yoruba tone marks (ẹ̀, ọ̀, ṣ), Igbo letters (ị, ọ, ụ) and Hausa text all show correctly
  (`checks/`).
* The live version (`to_cues` called one segment at a time with `prev_end`) also passed every rule on all three clips.
* The combined `.mkv` was checked with ffprobe: the subtitle track is tagged `yor` / "Yoruba" and its text is intact.

**Still to do by hand (VLC is not available where these tests ran):** open the files in VLC on your own computer with each video and watch
one clip per language from start to finish (put `<video>.<lang>.srt` in the same folder as the
video; VLC loads it automatically).

## Known limitations

1. **The test text is not translated yet.** Subgroup B's files are cleaned text in the same language
   as the speech (no `source_text`). The code works the same way on translations; rerun it when
   B's translated files arrive.
2. **Timing inside a segment is estimated.** The speech model gives only segment start and end,
   so when a segment is split, its time is shared by text length. Dense speech can move a
   subtitle up to 4 s later (2.5 s at most in these clips).
3. **The English clip has captions burned into the picture.** Both `english_skit1.mp4` and
   `english_skit1_final.mp4` carry the original English captions at the bottom, so our English
   subtitles are placed at the top for that clip. A clip without burned-in captions would be
   better for the demo.
4. **Text errors come from earlier stages** (for example lower-case "i" and "ivie" in English).
   subtitles.py does not change words.
