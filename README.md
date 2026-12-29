# tgc-music-video

<p align="center">
  <img src="docs/hero.png" alt="The Gray Cat, a chunky British Shorthair in headphones, editing a music video at a tidy desk" width="100%">
</p>

Make a full AI music video by talking to Claude Code or Codex. You bring an idea or a song. The agent writes the song, times the lyrics, designs the characters, draws, animates and assembles. It stops for your approval before each paid step.

![Two characters and four frames, drawn for the example song](docs/example.jpg)

## What you get

| Skill | Say something like |
|---|---|
| `make-music-video` | "Make a music video for song.mp3" |
| `write-song` | "Write a sea ballad and generate it" |
| `separate-vocals` | "Remove the voice from this song" |
| `sync-lyrics` | "Make subtitles for this song" |
| `design-characters` | "Create two characters and keep them the same in every shot" |
| `draw-frames` | "Draw the frames" |
| `animate-shots` | "Animate the first shot" |
| `assemble-clip` | "Make a draft with subtitles" |
| `prepare-youtube` | "Make a cover and a description" |

The first one runs the whole path. The others also work alone.

## Install

**Claude Code**

```
claude plugin marketplace add EternallLight/tgc-music-video
claude plugin install tgc-music-video@tgc-music-video
```

**Codex**

```
codex plugin marketplace add EternallLight/tgc-music-video
codex plugin add tgc-music-video@tgc-music-video
```

You also need macOS or Linux, [uv](https://docs.astral.sh/uv/) and [ffmpeg](https://ffmpeg.org/). Python and its packages come through `uv` on first use. Together with the models they take several GB in `~/.cache`.

## What costs money

| Step | Tool | Cost |
|---|---|---|
| Split the voice, time the lyrics, assemble, subtitles, cover | your computer | free |
| Song | Suno, or any song file you have | Suno credits |
| Pictures | Codex | part of your Codex plan |
| Video and 4K | MiniMax H3 through Higgsfield | Higgsfield credits |

Video is the expensive part. Our own clip of 5:55 had 59 shots. The first price was 796 Higgsfield credits. With remakes and 4K it came to about 1500.

The scripts protect you here. They show the live price first. They start only with a limit that you agreed to. They stop at your budget. They write down each job before it starts, so a crash does not make you pay twice.

## What leaves your computer

- Lyrics and style go to the song service, if you use one.
- Descriptions and character sheets go to the image service.
- Frames, character sheets and pieces of the voice go to the video service.

Splitting the voice, timing, assembling and subtitles stay on your computer.

## What we tested

| | Claude Code | Codex |
|---|---|---|
| Install, split the voice, time the lyrics, make a draft | yes | yes |
| Songs through Suno MCP | yes | no |
| Pictures | yes, through Codex | no, only the printed prompts |
| Video and 4K | partly, see below | no |

We made a full clip of 59 shots and its 4K copy with an earlier version of the video script. With this version we paid for two takes of one singing shot. In the first take the character sang the wrong words, so we changed the request. The second take matched the song. 4K was not tested again. Start with one test shot of your own.

Other services can work too. The skills say what a service must be able to do.

## Limits

- 16:9 only. No vertical video, no karaoke words, no right-to-left subtitles.
- Line times are good but not perfect. The tool marks lines it is not sure about. Growling and choirs are hard.
- The lip check only listens. You and the agent must look at the mouths.

## Your duties

Use only songs that you have the rights to. Many song services allow only personal use on a free plan. Do not use the face or voice of a real person without permission. Do not copy characters from films or games. Check YouTube's current rule on labelling AI videos.

## Try the example

`examples/lamp-keeper` is a 50-second song with lyrics and a shot list. Copy the folder, open it in Claude Code or Codex, and say "continue this music video". Everything before the pictures is free. The first run takes a few minutes, mostly for downloads.

## Work on the plugin

`tests/run` runs all tests in about 15 seconds. They need no network after the first run and cost nothing. See [AGENTS.md](AGENTS.md).

## Licence

MIT, except the example song. See [its note](examples/lamp-keeper/LICENSE-song.md).

The scripts download tools and models with their own licences: [demucs](https://github.com/facebookresearch/demucs) (MIT), [stable-ts](https://github.com/jianfch/stable-ts) (MIT), [Whisper](https://github.com/openai/whisper) (MIT) and the [wav2vec2 XLSR models](https://huggingface.co/jonatasgrosman) by Jonatas Grosman (Apache-2.0).
