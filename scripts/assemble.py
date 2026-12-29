import argparse
import colorsys
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

import mv
import titles

FFMPEG = ["ffmpeg", "-v", "error", "-y"]


def ffmpeg(*args):
    r = subprocess.run([*FFMPEG, *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        mv.die(f"ffmpeg: {r.stderr.strip()[-600:]}")


def encode(height, final):
    return ["-c:v", "libx264", "-preset", "medium" if final else "veryfast", "-crf", "16" if final else "21", "-pix_fmt", "yuv420p"]


def sources(all_shots, folder, stills, fps):
    found, problems = {}, []
    for s in all_shots:
        video, frame = Path(folder, f"{s.source}.mp4"), Path("frames", f"{s.source}.png")
        if video.exists():
            have, need = mv.duration(video) * fps, s.at * fps + s.frames
            if have + 2 < need:
                problems.append(f"{s.id}: {video} is {have / fps:.2f} s, but the cut needs {need / fps:.2f} s")
            found[s.id] = video
        elif stills:
            found[s.id] = frame if frame.exists() else None
        else:
            problems.append(f"{s.id}: no {video}")
    if problems:
        mv.die("cannot assemble:\n  " + "\n  ".join(problems))
    return found


def segment(s, src, number, size, c, last, final):
    w, h = size
    fps = c["fps"]
    fades = ""
    if s.first == 0 and c["fade_in"]:
        fades += f",fade=in:st=0:d={c['fade_in']}"
    if s.last == last and c["fade_out"]:
        fades += f",fade=out:st={max(0, s.frames / fps - c['fade_out']):.3f}:d={c['fade_out']}"
    seen = (src, src.stat().st_mtime_ns, src.stat().st_size) if src else number
    out = Path("build", f"{s.id}-{mv.fingerprint(seen, s.at, s.frames, size, fps, fades, final)}.mp4")
    if out.exists():
        return out
    if src is None:
        color = "".join(f"{int(v * 255):02x}" for v in colorsys.hsv_to_rgb(number * 0.382 % 1, 0.6, 0.4))
        inputs = ["-f", "lavfi", "-i", f"color=0x{color}:s={w}x{h}:r={fps}"]
    elif src.suffix == ".png":
        inputs = ["-loop", "1", "-framerate", fps, "-i", src]
    else:
        inputs = ["-ss", f"{s.at:.3f}", "-i", src]
    look = (f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},setsar=1,"
            f"tpad=stop_mode=clone:stop=3{fades}")
    tmp = out.with_suffix(".tmp.mp4")
    ffmpeg(*inputs, "-an", "-vf", look, "-frames:v", s.frames, *encode(h, final), "-video_track_timescale", fps * 1000, tmp)
    if mv.frame_count(tmp) != s.frames:
        mv.die(f"{s.id}: made {mv.frame_count(tmp)} frames, needs {s.frames}")
    tmp.replace(out)
    return out


def subtitle_list(folder, c, size, total):
    lines = mv.timed_lyrics(c)
    font = titles.checked_font(c.get("font"), "".join(l["text"] for l in lines))
    fps = c["fps"]
    blank = Path(folder, "blank.png")
    Image.new("RGBA", size).save(blank)
    rows, at = ["ffconcat version 1.0"], 0

    def add(picture, frames):
        rows.extend([f"file '{picture.name}'", f"option framerate {fps}", f"duration {frames / fps:.6f}"])

    for n, (start, end, active) in enumerate(mv.screens(lines)):
        a, b = max(at, round(start * fps)), min(total, round(end * fps))
        if b <= a:
            continue
        if a > at:
            add(blank, a - at)
        colors = [c["cast"].get(l["singers"][:1], {}).get("color", "#F4F0E8") for l in active]
        picture = Path(folder, f"s{n}.png")
        titles.subtitle(size, active, font, int(size[1] * 0.044), colors).save(picture, compress_level=1)
        add(picture, b - a)
        at = b
    add(blank, total - at + fps)
    rows.append(f"file '{blank.name}'")
    path = Path(folder, "list.txt")
    path.write_text("\n".join(rows) + "\n")
    return path


def main(a):
    c = mv.config()
    found = mv.shots(c)
    fps, total = c["fps"], found[-1].last
    size = (a.height * 16 // 9 // 2 * 2, a.height)
    Path("build").mkdir(exist_ok=True)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    src = sources(found, "upscaled" if a.upscaled else "videos", a.stills, fps)
    with ThreadPoolExecutor(4) as pool:
        parts = list(pool.map(lambda n: segment(found[n], src[found[n].id], n, size, c, total, a.final), range(len(found))))
    joined = Path("build", "list.txt")
    joined.write_text("".join(f"file '{p.name}'\n" for p in parts))
    inputs = ["-f", "concat", "-safe", "0", "-i", joined, "-i", c["song"]]
    graph, last, count = [], "0:v", 2
    with tempfile.TemporaryDirectory(dir="build") as tmp:
        t = c.get("title")
        if t:
            start, length = float(t["start"]), float(t["seconds"])
            layer = Path(tmp, "title.png")
            place = {k: t[k] for k in ("x", "y", "width", "height") if k in t}
            titles.title_layer(size, t["picture"], credit=t.get("credit"), font=c.get("font"), **place).save(layer)
            soft = min(1.2, length / 3)
            inputs += ["-loop", "1", "-framerate", fps, "-t", length, "-i", layer]
            graph.append(f"[{count}:v]format=rgba,fade=in:st=0:d={soft}:alpha=1,fade=out:st={length - soft}:d={soft}:alpha=1,"
                         f"setpts=PTS+{start}/TB[t];[{last}][t]overlay=eof_action=pass[a]")
            last, count = "a", count + 1
        if not c["instrumental"] and not a.no_subtitles:
            inputs += ["-f", "concat", "-safe", "0", "-i", subtitle_list(tmp, c, size, total)]
            graph.append(f"[{count}:v]format=rgba[s];[{last}][s]overlay=eof_action=pass[b]")
            last = "b"
        picture = ["-filter_complex", ";".join(graph), "-map", f"[{last}]", *encode(a.height, a.final)] if graph else ["-map", "0:v", "-c:v", "copy"]
        partial = out.with_suffix(".tmp.mp4")
        ffmpeg(*inputs, *picture, "-map", "1:a", "-c:a", "aac", "-b:a", "320k", "-frames:v", total, "-t", f"{total / fps:.6f}",
               "-movflags", "+faststart", partial)
    made = mv.frame_count(partial)
    song = float(mv.probe(partial, "stream=duration", "a:0")["streams"][0]["duration"])
    if made != total or abs(song - total / fps) > 1.5 / fps:
        mv.die(f"{partial} is wrong: {made} frames of {total}, song {song:.3f} s, film {total / fps:.3f} s")
    partial.replace(out)
    print(f"{out}: {size[0]}x{size[1]}, {made} frames, {total / fps:.2f} s")


if __name__ == "__main__":
    p = argparse.ArgumentParser(prog="run assemble", description="Join the shots with the song, title and subtitles.")
    p.add_argument("out", help="for example out/draft.mp4")
    p.add_argument("--height", type=int, default=720)
    p.add_argument("--stills", action="store_true", help="use the drawn frames, or plain colour, where a video is missing")
    p.add_argument("--upscaled", action="store_true", help="take the 4K files")
    p.add_argument("--no-subtitles", action="store_true")
    p.add_argument("--final", action="store_true", help="best quality, slower")
    main(p.parse_args())
