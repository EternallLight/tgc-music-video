---
name: sync-lyrics
description: Find the exact time of every sung line, find who sings it, and write subtitles (.srt). Use for "sync the lyrics", "time the words", "make subtitles for this song", "the subtitles are late", "who sings this line".
---

# Time the lyrics

`RUN` means the full path of `scripts/run`, two folders above this file. Stay in the user's project folder. The formats of `clip.json` and `lyrics.txt` are in [project-files.md](../make-music-video/references/project-files.md).

You need the song and the separated voice. Use `separate-vocals` first.

## 1. Write lyrics.txt

Write the words exactly as they are sung, one line per row, including repeated choruses and words added in the recording.

Give every section a time window. The window matters: timing a whole song at once fails on repeated choruses and long music breaks. Find the windows this way:

- `RUN voice activity` shows when somebody sings.
- `RUN align --hear` writes down what a speech model hears, with times.
- Match the two with the lyrics, then show the user the windows you chose.

## 2. Time the lines

| Song | Command |
|---|---|
| From Suno, with the saved reply of its lyrics alignment | `RUN align --suno FILE` |
| Any other song | `RUN align` |
| The language has no model in the script, or the result is bad | `RUN align --whisper` |

The scripts write `lyrics.json` and `lyrics.srt`. The first run downloads a speech model of 1 to 2 GB.

`RUN align` has its own models for en, fr, de, es, it, pt, nl, pl, ru, ja, zh, fi, hu and el. For another language it uses Whisper. You can also name a model in `clip.json` as `align_model`.

## 3. Check

1. Look at every line marked `?`. The mark means that the script is not sure.
2. Compare the starts with `RUN voice activity`. A line cannot start in silence.
3. Play the doubtful lines to the user, or make a draft with subtitles (`assemble-clip`) and ask which lines feel early or late.
4. Fix a line by hand with `@start` or `@start-end` before its text, for example `@0:48.5-0:51`. Then run the same command again. The script keeps your times.
5. Each run replaces `lyrics.json` and `lyrics.srt`. To compare two methods, copy these files first.

No method is perfect with growling, choirs or long held vowels, so do not promise exact times.

## 4. Find who sings

Singer tags in the lyrics are a wish, not a fact. Run `RUN voice who`. For every line it shows:

- **pitch**: a low range usually means a lower voice. The number can jump by an octave, so compare lines with each other. For a growl it means nothing.
- **clean** and **rough**: a growl has a low clean value and a high rough value. In our metal song growled lines had a clean value of 0.44 to 0.62, and sung lines 0.80 or more.

Make a table of lines and singers. **Ask the user to confirm it by ear** before any picture is drawn. Then put the letters into `lyrics.txt` and time the lines again.
