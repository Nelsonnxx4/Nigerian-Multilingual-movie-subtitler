# Known ASR errors — FIXED 10 Dec

Filled in by comparing the raw NCAIR ASR output (`transcripts/english_skit1.json`, `transcripts/hausa_skit1.json`)
with Abdullahi Labaran's corrected transcripts (`subtitler/data/english_skit1.json`, `subtitler/data/hausa_skit1.json`),
which he checked against the videos. Segment ids are Abdullahi's.

## Summary

| Language | Clip | Word error rate (raw ASR vs Abdullahi) | Segments with errors | Main problems |
|---|---|---|---|---|
| Nigerian English | english_skit1 | about 40% | 8 of 9 | names, Pidgin, invented phrases, missed speech |
| Hausa | hausa_skit1 | about 65% | 17 of 17 | names, English/Pidgin mixed into Hausa, misheard words, missed speech |
| Yoruba | yoruba_clip1 | not measured | — | no corrected reference yet (no fluent checker); see the notes at the end |

Patterns worth fixing in Subgroup B's cleanup step (N-ATLaS prompt + glossary):
1. **Names and brands** are almost always wrong: Landmark, Osanobua, Ivie, Fatima, iPhone, Jos, malt.
2. **Code-switching** (English or Pidgin inside Hausa, Pidgin inside English) comes out as invented words.
3. **Speech is sometimes dropped**: English 15.6–22.7 s lost its second half; Hausa 68–80 s was mostly missed.
4. **Invented phrases** when the audio is unclear ("homeless fortifier", "please don't make yoruba", "manjaro na shi ne").
5. **Glued sentences** with no space after the full stop ("later.it", "bye!i"). Fixed in `asr_FIXED.py`.

## English — english_skit1

| Segment id | Time (s) | What the model wrote | What was said | Error type |
|---|---|---|---|---|
| 1 | 0.0–6.9 | stop buying alarma can help me | stop by at Landmark and help me | name |
| 2 | 8.2–15.1 | if a zfedida goes by | osanobua, ivie is it everyday that goes by | name / Pidgin word |
| 2 | 8.2–15.1 | buy it sometime later | buy you something | misheard words |
| 2 | 8.2–15.1 | going to hands come back … because its not that ideal | going to come back … because i am tired | misheard words |
| 3 | 15.7–22.7 | but i really promised to name the child after you now. | Aww, but i already promised i will name the child after you now. what will i do with the naming, oya what are you craving for?, speak up before i change my mind | missed speech (second half dropped) / Pidgin word ("oya") |
| 4 | 24.7–32.7 | tastes like a homeless fortifier | tastes like it almost caught fire | invented phrase |
| 5 | 33.6–39.5 | the time … like the port | the type … like the pot | misheard words |
| 6 | 41.1–50.1 | less.80's well no problem i agree | less. it is well no problem i have heard you | misheard words / glued sentences |
| 7 | 50.8–57.1 | please don't make yoruba | it is not me you love ooh | invented phrase / Pidgin word ("ooh") |
| 9 | 72.7–84.5 | take a call, i am not the type of woman i am still silent | take your call, i am not the type of client that want total silence throughout a trip | misheard words |

Segment 8 ("all right bye! i should probably get that.") was correct.

## Hausa — hausa_skit1

| Segment id | Time (s) | What the model wrote | What was said | Error type |
|---|---|---|---|---|
| 1 | 0.9–9.8 | mallam na gaji da gaya, na kulu … ba daga mutum yau | wallahi na gaji da gayan nan, kulu … wani irin mutum neh wannan | misheard words |
| 2 | 10.4–13.1 | zan zai iya zan fita nauyi. yauwa! | gawnda yayi ya zo don Allah! | wrong words throughout |
| 3 | 13.1–24.0 | fatima na war, hawa, kiyakwe, kirane | fatima na wa, haba, kiyi hakuri, kin gane | name / misheard words |
| 4 | 24.5–37.2 | sallallata ke da kurifa … ƴanipun, tsohaina … cidin yin | zan lalata ki da kudi fa … iphone, kawaye nah … sai dai ni | name (iPhone) / misheard words |
| 5 | 37.2–42.0 | ina lalatafe zan sayar miki ƴanipun 15 | ina dawo daga tafiya zan sayar miki iphone 15 | name (iPhone) / misheard words |
| 6 | 41.9–54.2 | ƙuri … madam ki kawun watan gudan ya? | kudi … madam ki kawo mun malt, kawo malt guda daya? | English word (malt) / misheard words |
| 7 | 54.7–65.8 | bati manawa … sirrija | fatima nawa … sai rijia | name / misheard words |
| 8 | 66.2–68.2 | zafiya, lawu, amarya, wanda na mawai farar … | lafiya lau, amariya, wanan nawa i no dey use am play, very very fine, ba damuwa | Pidgin and English words |
| 9 | 68.2–80.0 | (nothing — the model's segment 8 ran over this part) | kullun kana ce min baby, bring my malt here | missed speech / English words |
| 10 | 80.9–88.8 | fati makarki da mu, na hausa salimeta … miya ne ko wurin zama shan mutum | fatima karki damu, ni na sallameta … bari na gama shan malt din nan | name / English word (malt) |
| 11 | 90.1–92.6 | matan jazza su kwace mun ƙirga | matan jos za su kwace mun kai ba | name (Jos) |
| 12 | 92.6–100.2 | yana zuwa da nejoji, zazzun zai dawo … tijji ko? | yana zuwa dani jos, sai munje in dawo … kinji ko? | name (Jos) / misheard words |
| 13–14 | 100.2–101.5 | ƴa gaske. ƴa gaske. | da gaske. da gaske. | misheard word (spoken twice, so the repeat is correct) |
| 15 | 103.3–111.2 | kaddamar tangiyar … ba da ma'aikin kire ne | kadda matan jis dai … ba damuwa ke kadai neh | misheard words |
| 16 | 112.6–122.0 | manjaro na shi ne. | Bari in je in dawo, in je can koh. | invented phrase |
| 17 | 122.7–127.9 | lallana wani hauɗi kafin su gari | Allah nawa na gode ka ban saurayi | misheard words |

## Yoruba — yoruba_clip1 (not checked by a fluent speaker)

There is no corrected Yoruba transcript yet, so nothing here is confirmed. Things that look wrong without one:

| Segment id | Time (s) | What the model wrote | Likely problem | Error type |
|---|---|---|---|---|
| 1 | 0.0–6.3 | ola fẹ́ ni àìlà mákidé | The speaker is Chief Olafemi Ayinla Makinde (from the video title), so the name is probably split wrongly | name (probable) |
| 3 | 13.8–14.7 | tí ní tukọ. | Very short (1 s) fragment, probably a cut-off word | cut-off word |
| 8 | 41.8–50.5 | igbey ayé | "igbey" is not Yoruba spelling | misheard word |
| 9 | 50.9–57.3 | ìs̩e … ìs̩ès̩e gé̩gé̩ … àwo̩n orís̩à | Uses a different character for ṣ, ẹ and ọ (a separate dot under the letter) than every other segment; it looks the same but will not match in scoring or search | wrong character encoding |
| 10 | 57.7–63.3 | ọrùnmí là | Probably the name Ọ̀rúnmìlà (the Ifá deity) split in two | name (probable) |

A fluent Yoruba speaker should correct this transcript before Yoruba accuracy can be scored.
