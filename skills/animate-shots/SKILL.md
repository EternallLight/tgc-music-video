---
name: animate-shots
description: Turn drawn frames into video shots, make characters sing along with the song, check the voice timing, and upscale finished shots to 4K. Spends credits, so it asks first. Use for "animate the frames", "make them sing", "the lips are out of sync", "make this shot again", "upscale to 4K".
---

# Animate the shots

`RUN` means the full path of `scripts/run`, two folders above this file. Stay in the user's project folder. The formats are in [project-files.md](../make-music-video/references/project-files.md).

The paid commands use MiniMax H3 through the Higgsfield command line. Read [higgsfield.md](references/higgsfield.md) before the first job. It also says what another service must be able to do.

## The money rule

1. Run `RUN paid quote video all`. It is free. It shows what is ready and what the rest costs.
2. Tell the user the number of shots, the price in credits, and that remakes usually add about half.
3. Wait for a clear yes to that number.
4. Pass that number, and never a larger one: `RUN paid make video all --max-credits NUMBER`.

A new batch, a remake and 4K each need a new yes, unless the user gave you one total for all of it. Then put that total into `clip.json` as `budget`. Never raise `budget` yourself.

Tell the user before the first job that frames, character sheets and pieces of the voice are uploaded to the video service.

## 1. One test shot

Choose a shot where the face is visible and somebody sings. Make only that shot, check it, and show it to the user. **Go on after the user approves it.**

## 2. The rest

Make the other shots inside the agreed limit. The jobs run at the same time and take minutes. Run the command in the background if your tool has a time limit.

If something stops:

| You see | Do this |
|---|---|
| `running` | `RUN paid collect`. It fetches finished videos and costs nothing |
| `file gone` | `RUN paid collect`. The video is already paid for |
| `unknown` | The job may be running and paid for. Look at `higgsfield generate list --video`, show it to the user, then use `RUN paid resolve` |
| `stale` | Its prompt, picture or piece of the song changed. Ask the user if it needs a remake |

Never delete the `jobs` folder. Never call `higgsfield generate create` yourself for a shot, because then nothing stops a second payment.

## 3. Check every shot

```
RUN check_sync all
```

This compares the voice in the video with the song. It listens only. It **cannot see lips**. It also writes pictures to `check/`, with five moments of each shot.

1. Look at the pictures. Is the right person singing? Do silent people keep their mouths closed? Are the faces, hands and objects right? Does the movement go the right way?
2. Read the numbers. `late by +0.40` means the video is late. The script tells you which `at` value to put into `clip.json`. This is free.
3. A video that sings too early, or adds syllables of its own, needs a remake. A half second with a low number inside a good shot is a hint. A low number alone is not proof: growls and quiet parts score low even when they are right.
4. Let the user watch the singing shots with the sound on.

To make a shot again, change its text in `shots.txt` or its frame first. The same request gives the same mistake. Then: `RUN paid make video s05 --force --max-credits NUMBER`.

## 4. If the song changed

Split the voice and time the lyrics again, then run `RUN voice changed`. It compares each paid singing shot with the new song and says same, moved or changed. Only changed shots need money.

## 5. 4K, optional

Do this last, after the user approves the whole draft. Quote it with `RUN paid quote 4k all`, ask, then `RUN paid make 4k all --max-credits NUMBER`. Test one shot first and compare the face with the original.
