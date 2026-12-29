---
name: assemble-clip
description: Join video shots with a song, a title and subtitles into one film that stays exactly in time. Use for "assemble the clip", "make a draft", "add subtitles to the video", "render the final", "the cut is wrong here". Free, runs on this computer.
---

# Assemble the film

`RUN` means the full path of `scripts/run`, two folders above this file. Stay in the user's project folder. The formats are in [project-files.md](../make-music-video/references/project-files.md).

## Drafts

```
RUN assemble out/draft.mp4 --stills
RUN assemble out/draft.mp4
```

The first one uses drawn frames, or a plain colour, where a video is missing. It is good for checking the cuts before paying for video. The second one needs a video for every shot. Only changed shots are cut again, so a new draft is quick.

## Final films

```
RUN assemble "out/Title 4K subtitles.mp4" --upscaled --height 2160 --final
RUN assemble "out/Title 4K.mp4" --upscaled --height 2160 --final --no-subtitles
```

Without 4K copies, leave out `--upscaled` and use `--height 1440`. For YouTube, the film without drawn subtitles plus `lyrics.srt` lets viewers switch them on and off. Ask which one the user wants.

## Title and subtitles

- Set `font` in `clip.json` to a font file on this computer. The script stops if a letter of the lyrics is missing in the font. On macOS, `/System/Library/Fonts/Supplemental/Arial Unicode.ttf` has most scripts.
- Each character can have a subtitle colour. Two people who sing at once get two rows.
- The title is a picture on flat green, or a PNG with transparency. Its place and time are in `clip.json`.
- Right-to-left scripts are not supported yet.

## Check

The script checks every cut and the full length, and stops if a single frame is missing. It cannot judge the film, so:

1. Look at frames from the start, the title, a line of each singer, and the end. This saves the frame at 14 seconds: `ffmpeg -ss 14 -i out/draft.mp4 -frames:v 1 check/14.png`. Make the `check` folder first.
2. Give the user the draft and ask for remarks with times, such as "1:23, the hand is strange".
3. Collect all remarks, then fix them together. Free fixes first: another `at`, another cut, another subtitle time. Remakes cost credits, so quote them.
4. Watch the final file once from start to end, or ask the user to do it.
