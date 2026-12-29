---
name: prepare-youtube
description: Prepare everything for a YouTube upload of a music video - cover image, title, description, tags and subtitle file. Never uploads anything itself. Use for "make a cover", "write the YouTube description", "prepare the upload", "check my srt".
---

# Prepare the YouTube upload

`RUN` means the full path of `scripts/run`, two folders above this file. Stay in the user's project folder.

This skill makes files. It does not upload or publish. The user does that.

## Cover

1. Draw the art without text, and the title lettering on flat green. See `draw-frames`.
2. Join them:

```
RUN titles cover --art cover-art.png --title title.png --out out/cover.jpg
```

`--x`, `--y` and `--width` move and size the title. `--credit` adds a small line and needs a font.

3. Open `out/cover-small.png`. It shows the cover at 320 and 168 pixels, the way people see it in lists. The face and the title must be clear at 168 pixels. If not, use fewer words, a bigger face, or a simpler background.

The script keeps the file under 2 MB. **The user chooses the cover.**

## Text

Write `out/youtube.txt`, in the language of the audience:

- **Title**, at most 100 characters. The song name and the artist come first, because lists cut the end.
- **Description.** The first two rows are shown before "more", so put the story or the hook there. Then the lyrics, the credits, and the tools you used.
- **Chapters**, only if they help. The first one starts at 0:00, there are at least three, and each lasts 10 seconds or more.
- **Tags**, at most 500 characters together. The song name, the artist, the genre, and common misspellings.
- **Hashtags**, two or three at the end of the description.

Do not promise things that are not in the video. Do not use the names of other artists to attract searches.

## Subtitles

`lyrics.srt` is ready to upload. Check that its last time is before the end of the film, and that it was made after the last change of the lyrics. `RUN assemble` stops if it is old.

## Tell the user before they publish

- YouTube asks if a video has realistic altered or AI-made content. Read the current rule with the user, and let them answer it.
- They need the rights to the song. Check the plan and the terms of the song service.
- A private or scheduled upload first gives time to check the picture, the sound and the subtitles.
