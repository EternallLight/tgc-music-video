---
name: separate-vocals
description: Split a song into a clean voice file and a music file, on this computer and for free. Use for "remove the voice", "make a karaoke version", "get the vocals", "separate the stems", and before timing lyrics or animating singing shots.
---

# Separate the voice

`RUN` means the full path of `scripts/run`, two folders above this file. Stay in the user's project folder.

## With a video project

The folder has a `clip.json` that names the song.

```
RUN voice split
RUN voice activity
```

- The first command writes `audio/vocals.wav` and `audio/music.wav`. It uses demucs, which runs on this computer. The first run downloads the tool and its model, which can take several minutes. After that, a song of 50 seconds took about 10 seconds on an Apple laptop. Without a graphics chip it can take minutes.
- The second command lists when somebody sings. Lines with less than half a second between them come out as one block.

If the song service gives a voice file of the same version, use it: `RUN voice split --stem FILE`. The script refuses a file of another length. If the service charges for it, say the price and ask first.

## Without a project

Make a folder with a small `clip.json` such as `{"song": "song.mp3"}`, then run the first command there. The music file is the karaoke version.

## Check

- Listen to a loud part and a quiet part. A faint echo of the music in the voice file is normal and does not hurt the timing.
- If a choir or a second voice is missing, look for it in `audio/music.wav`.
- When the song changes, split again. The other scripts refuse an old voice file.
