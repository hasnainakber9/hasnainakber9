# Story recorder

A phone page for recording elders' stories and words in a small language. It is set up for Balti (`bft`), and the name of the language, the consent words and the extra letters can be changed in Settings. English and Urdu.

It was made for the plan in [`applications/fel-balti-2027`](../../applications/fel-balti-2027).

## What it does

1. **Asks first.** Nobody can be recorded before they have chosen who may hear them (everyone, the community, the family), whether their name may be used, and agreed, on tape or in person. For a child, a parent or guardian must agree.
2. **Records plain sound.** 16-bit WAV, one channel, with the phone's own noise filters switched off. A meter says if the voice is too quiet or too loud.
3. **Survives a dead battery.** Sound is written to the phone every 4 seconds. After a crash, the story is kept up to the last seconds.
4. **Collects 100 words.** Numbers, relatives, body, food, animals, farm, mountains, greetings. The word is shown in English and Urdu only, so the speaker is not led by a spelling.
5. **Helps to write.** A story is cut into lines at the pauses. Listen to a line, write what was said and what it means. A bar has the Balti letters that an Urdu keyboard does not have.
6. **Saves one zip file.** Stories for everyone, for the community and for the family are in separate folders. Names and consent are in a private folder. Text comes as ELAN (`.eaf`), subtitles (`.srt`), tables (`.csv`) and a booklet that can be printed.
7. **Forgets when asked.** One button deletes a person and all their recordings. The log keeps the date and a code, and no name.

Nothing is sent anywhere. There is no account and no server.

## Files

- `words.js`, `core.js`, `app.js`, `style.css`: the parts. `python3 build.py` joins them.
- `site/`: the page to put on any https address. After the first visit it opens without a signal and can be added to the home screen.
- `test/run.py`: opens the page in a real browser with a known sound as the microphone.

## Tested

`python3 test/run.py` (needs `playwright` and `xmlschema`), 35 checks, all pass. Among them:

- a 440 Hz tone goes in at 40% loudness and comes out of the zip at 441 Hz and 40%
- a story marked "community only" and a name that may not be used do not appear in the folder for everyone
- the ELAN file fits the official EAF 3.0 schema
- after the browser is killed at 9.5 seconds, 8 seconds are still there
- after a withdrawal, no sound of that person is left in the storage
- the page opens and records with the server switched off

Two hours of made-up sound (691 MB) were saved to one zip in 8 seconds on a computer.

## Not tested yet

- A real phone, and a real person. Try one story on each kind of phone before a field day, and listen to the file.
- The Urdu text was not read by an Urdu editor.
- Safari on iPhone. Apple may clear a page's storage after some weeks without use, so save to a file the same day.
- One zip can hold 4 GB, about 11 hours. Above that, save one storyteller at a time.

## Other tools

[Lig-Aikuma](https://www.isca-archive.org/interspeech_2016/gauthier16_interspeech.pdf) (Android) and [SayMore](https://software.sil.org/saymore/) (Windows) are made by linguists and do more. [Lingua Libre](https://lingualibre.org) is very fast for single words, needs a connection and makes everything public. This page is for volunteers who have only a phone, no signal, and people who may want their story to stay in the family.
