# Project files

Every script reads the files in the current folder. Check them with `RUN mv check`.

## clip.json

```json
{
  "song": "song.mp3",
  "language": "en",
  "fps": 24,
  "font": "/path/to/font.ttf",
  "look": "Photorealistic film still, stormy blue night, warm lamp light, fine film grain.",
  "budget": 200,
  "fade_in": 1.0,
  "fade_out": 2.0,
  "title": { "picture": "title.png", "start": 2, "seconds": 5, "credit": "Artist name" },
  "cast": {
    "A": {
      "name": "the lamp keeper",
      "sheet": "characters/A.png",
      "look": "woman of about 40, short dark curly hair, grey wool sweater",
      "voice": "sings softly",
      "color": "#F4F0E8"
    }
  },
  "clips": {
    "s09": { "from": "s01", "at": 7 },
    "s11": { "end_frame": "frames/s11-end.png" }
  }
}
```

| Key | Meaning |
|---|---|
| `language` | the language the song is sung in, as a two-letter code |
| `font` | a .ttf, .otf or .ttc file with all letters of the lyrics. Needed for subtitles and the credit line |
| `look` | added to every picture and video prompt |
| `instrumental` | `true` for a song without words |
| `vocals` | the separated voice, `audio/vocals.wav` unless you say otherwise |
| `align_model` | another speech model for `RUN align`, by its Hugging Face name |
| `title` | also takes `x`, `y`, `width`, `height` as parts of the picture, from 0 to 1 |
| `cast` | one letter or digit per character. `voice` says how they sing and starts with the verb, like "growls with a wide open mouth". Keep it short. `color` is their subtitle colour |
| `clips` | exceptions for single shots, see below |

`clips` has three keys. `from` uses the video of another shot. `at` starts that many seconds into the video. `end_frame` gives a silent shot a last picture.

## lyrics.txt

```
[Verse 1 | 0:22-0:51 | A]
First line of the verse
B> a line of the other singer
A+B> a line they sing together
@0:48.5 a line with its start fixed by hand
@0:52-0:54.5 a line with its start and end fixed by hand
```

- A section is `[name | time | singer]`. The time window may be a second or two wider than the singing. Each line of the song goes on its own row.
- If one line passes from one singer to the other, write it as two rows.
- `@time` comes before the singer: `@0:48.5 B> text`. The timing script never moves such a line.

## shots.txt

```
# id|start|end|who|sings|picture|motion
s01|0|7|-|-|Wide shot of a white lighthouse at night|the beam sweeps slowly from left to right
s02|7|12.5|A|A|Close-up of the lamp keeper beside the lens|she sings gently, slow push-in
```

- The shots cover the whole song without gaps. Each start is the end of the shot before it.
- `who` lists everyone in the picture. `sings` lists who sings. Use `-` for nobody.
- `picture` describes the first frame. `motion` describes what then happens.
- Do not use the `|` sign inside the text.

## Made by the scripts

| Path | What it is |
|---|---|
| `audio/vocals.wav`, `audio/music.wav` | voice and music, separated |
| `lyrics.json`, `lyrics.srt` | the time of every line, and the subtitle file |
| `characters/`, `frames/` | pictures. Older versions are in `old/` |
| `videos/`, `upscaled/` | one video per shot, and the 4K copies |
| `jobs/` | a record of every paid job, and `spent.jsonl`. Do not delete it: it stops double payment |
| `check/` | pictures for checking the shots |
| `build/` | cut pieces. Safe to delete |
