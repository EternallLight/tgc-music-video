# Higgsfield and MiniMax H3

Tested in December 2026. Prices and limits can change. `RUN paid quote` always asks for the live price.

## Set up

The user installs the Higgsfield command line and signs in with `higgsfield auth login`. Check it with `higgsfield account status`. In Codex, the sandbox needs network access.

## What the scripts use

| | Video | 4K |
|---|---|---|
| Model | `minimax_h3` | `bytedance_video_upscale`, standard, preset `aigc` |
| Size | 2560x1440, 24 frames per second | 3840x2160 |
| Length | 4 to 15 seconds | the same as the video |
| Price when tested | 2 credits per second | about 4 credits for 5 seconds |

The pro version of the upscaler cost about nine times more, and we did not need it.

## How a shot is asked for

- **A silent shot** starts from the frame. It can also have an end frame.
- **A singing shot** gets the frame, the character sheets and a piece of the separated voice as references. The service does not allow a start frame or an end frame together with references. So the prompt says that image 1 is the opening frame.
- The prompt says who sings and that the others keep their lips closed the whole time.
- The sound of the made video is only for checking. The film uses the real song.

## If you use another service

We tested only this one. Another service must be able to:

1. start from a picture
2. follow a voice file for singing shots, and give back a video with that voice in it, so that the timing can be checked
3. keep a face from a second picture
4. make 24 frames per second in 16:9, at least as long as the shot plus 0.2 seconds

Save each video as `videos/ID.mp4`. All other steps work the same. Ask for the price and a yes before each batch, because `RUN paid` does not protect the user there.
