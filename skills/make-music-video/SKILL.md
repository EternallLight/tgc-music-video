---
name: make-music-video
description: Make a complete AI music video in chat, from a song idea or a finished song to a film with titles, subtitles and YouTube text. Use for "make a music video", "make a clip for this song", "turn my song into a video", or to continue such a project. For one step only, use the skill of that step.
---

# Make a music video

You run the whole path and stop where the user must decide. Each step has its own skill. Read that skill when you reach the step.

`RUN` means the full path of `scripts/run`, two folders above this file. Find it once. Stay in the user's project folder and call it by that path. It needs macOS or Linux, `uv` and `ffmpeg`.

## Start

1. Ask for the song (a file, or an idea for a new one), the story or mood, the look, and how much money or how many credits may be spent. Ask only for what is missing.
2. Make a project folder and `clip.json`. The formats are in [project-files.md](references/project-files.md). A small complete project is in `examples/lamp-keeper`, next to `scripts`.
3. Run `RUN mv doctor`. Tell the user what is missing before any work starts.
4. If the folder already has work in it, run `RUN mv status`. It lists what is still needed. Continue from there and never start again from zero.
5. On a new computer, say that tools and models take several GB in `~/.cache` and that the first run takes minutes. In Codex, ask for network access and for permission to write there.

## The path

| # | Step | Skill | The user approves |
|---|---|---|---|
| 1 | Lyrics and song | `write-song`, or skip it if the song exists | the lyrics, then the take |
| 2 | Voice and line times | `separate-vocals`, `sync-lyrics` | who sings which line |
| 3 | Characters | `design-characters` | every character sheet |
| 4 | Shot list | this skill, [shot-list.md](references/shot-list.md) | the list, the price and a credit limit |
| 5 | Frames | `draw-frames` | all frames, on one sheet |
| 6 | One test shot, a singing one | `animate-shots` | the shot, before the rest is paid for |
| 7 | All shots | `animate-shots` | nothing new, inside the limit |
| 8 | Full draft with subtitles | `assemble-clip` | the draft. Expect several rounds |
| 9 | 4K, optional | `animate-shots` | a separate price and limit |
| 10 | Final film, cover, text | `assemble-clip`, `prepare-youtube` | the cover and the text |

An instrumental has no step 2 and no lip checks. Set `"instrumental": true` in `clip.json`.

After step 4, and again after step 5, build a free draft: `RUN assemble out/draft.mp4 --stills`. It needs the line times from step 2 and a `font` in `clip.json`. Every shot without a drawn frame gets a plain colour, so the user first sees whether the cuts fit the music, and later sees the story before paying for video.

## Money

- Say the price before every paid step. Wait for a clear yes to a number. "Looks good" about a picture is not a yes to spending.
- Give an honest first estimate: the shots, half as much again for remakes, and 4K. One real clip of 5:55 with 59 shots was quoted at 796 credits and used about 1500 with remakes and 4K.
- Put the agreed total in `clip.json` as `budget`. The scripts stop there.

## Before the first upload

Tell the user what leaves the computer: pictures go to the image service, and pictures and pieces of the voice go to the video service. Check these with the user:

- They have the rights to the song. Free plans of song services often allow personal use only.
- No real person's face or voice without their permission.
- No characters copied from films or games.

## Working rules

- Fix the song first. Each later change of the song costs new timing and sometimes new shots.
- Long steps can be stopped and started again. Run them in the background if your tool has a time limit.
- When the user points at one second of the film, find the shot with `RUN mv status`, look at its frames, and change only that shot.
- Show results, do not describe them. Open the picture or the film for the user, or give its full path.
- Keep `jobs/`, `frames/logs/` and the song itself out of a public Git repo.
