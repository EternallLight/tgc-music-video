---
name: draw-frames
description: Draw character sheets, the first frame of every shot, end frames, title lettering and cover art for a video, with the same faces everywhere. Use for "draw the characters", "make the frames", "draw the title", "this frame is wrong, fix it".
---

# Draw the pictures

`RUN` means the full path of `scripts/run`, two folders above this file. Stay in the user's project folder. The formats are in [project-files.md](../make-music-video/references/project-files.md). Ready prompts are in [prompts.md](references/prompts.md).

## Which tool draws

- **You are Codex:** use your own image tool. `RUN frames shots all --print` gives the prompt, the pictures to attach and the file name for every shot. Never start a second Codex.
- **You are Claude Code and `codex` is installed:** the commands below start Codex workers that draw. They use the user's Codex plan, so say this before a large batch.
- **Another image tool:** use the printed prompts. The tool must accept reference pictures, or the faces will change from shot to shot. If it costs money, say the price and wait for a yes.

## 1. Characters

One sheet per character, with the face large and the whole body from the front and the back.

```
RUN frames picture characters/A.png "PROMPT"
```

**The user approves every sheet before the next step.** All later pictures copy the sheet. Describe invented people. Do not use a photo of a real person without their permission, and do not copy film or game characters.

## 2. Frames

```
RUN frames shots s01 s05 s08
RUN frames shots all
```

Draw three very different shots first and check the look with the user. Then draw the rest. Ready frames are skipped, so the same command also continues after a stop. If a worker fails, read the log it names.

## 3. Look at every picture

Open each one. A finished command does not mean a good picture. Check:

- the face, hair and outfit against the sheet
- hands, and things held in them
- the logic of the place: doors, stairs, reflections, light, what is behind the person
- no text, no split picture, no extra people
- neighbouring shots of one place look like the same place

Fix the words in `shots.txt`, then run `RUN frames shots s05 --force`. The old picture is kept in `frames/old`. To change one detail and keep the rest, draw from the old picture:

```
RUN frames picture frames/s05.png "PROMPT" --like frames/s05.png characters/A.png
```

Show the user all frames on one sheet, or as a draft film with `RUN assemble out/draft.mp4 --stills`.

## 4. End frames, title and cover

- An end frame must match its first frame, so pass that frame with `--like`.
- Draw the title lettering on flat green. The scripts remove the green. A title typed in a normal font often looks cheap.
- For the cover, draw the art without text and leave room for the title. See `prepare-youtube`.
