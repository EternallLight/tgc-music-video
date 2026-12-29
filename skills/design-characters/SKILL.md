---
name: design-characters
description: Define the characters of a music video and draw one reference sheet for each, so that the same face, hair and clothes appear in every shot. Use for "create the characters", "draw a character sheet", "keep the character consistent", "she looks different in every shot", or before the first frame is drawn.
---

# Design the characters

Every later picture copies the character sheet. A weak sheet gives a different face in every shot, so finish this step before the shot list.

`RUN` means the full path of `scripts/run`, two folders above this file. Stay in the user's project folder. The formats are in [project-files.md](../make-music-video/references/project-files.md).

## 1. Decide who is in the film

Read the lyrics and look at who sings which line. Propose the characters to the user. Few characters are easier to keep the same. For each one, agree on:

| | Example |
|---|---|
| a short name for the prompts | the lamp keeper |
| age, body and face | woman of about 40, narrow face, tired eyes |
| hair | short dark curly hair |
| clothes, one outfit | thick grey wool sweater, dark trousers |
| one special thing, easy to see from far away | brass key on a cord |
| how they sing | sings softly |

Two characters must differ at first sight, also from behind and in the dark: another outline, another main colour.

Describe invented people. Do not use a real person's face without their permission, and do not copy characters from films or games.

## 2. Write it down once

Put each character into `cast` in `clip.json`. `look` holds the words for face, hair, clothes and the special thing. The scripts add these same words to every frame, so do not describe the character again in `shots.txt`. Different words there give a different person.

## 3. Draw the sheets

One sheet per character: a large face, the whole body from the front, the whole body from the back.

```
RUN frames picture characters/A.png "PROMPT"
```

The prompt is in [prompts.md](../draw-frames/references/prompts.md). Which tool draws is explained in `draw-frames`.

Open each sheet and check:

- The three views show one person, with the same hair and clothes.
- The sheet and the words in `look` agree. If the picture is better than the words, change the words.
- The hands and the special thing are right.
- There is no text.

To change one detail and keep the face, draw from the old sheet:

```
RUN frames picture characters/A.png "PROMPT" --like characters/A.png
```

**The user approves every sheet before the next step.**

## 4. Test the characters

After the shot list is ready, draw three very different shots first: a close face, a wide shot and one from behind or in the dark. Compare each with the sheet. If the face changes, fix the sheet or `look` now. It costs little here and much more after the video is made.

## A second outfit or age

Give it its own letter in `cast`, with its own `look` and sheet. Draw that sheet with `--like` and the first sheet, so the face stays.

## Changes later

A new sheet means new frames for every shot with that character, and a paid remake of each of those shots that is already animated. Tell the user before you change an approved sheet.
