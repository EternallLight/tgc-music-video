import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

SHORTEST, LONGEST = 4, 15
SPARE = 0.2


def die(message):
    sys.exit(f"error: {message}")


def seconds(text):
    total = 0.0
    for part in str(text).split(":"):
        total = total * 60 + float(part)
    return total


def stamp(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


def config():
    path = Path("clip.json")
    if not path.exists():
        die(f"no clip.json in {Path.cwd()}. Run this from the project folder.")
    c = {"vocals": "audio/vocals.wav", "language": "en", "fps": 24, "look": "", "instrumental": False,
         "cast": {}, "clips": {}, "fade_in": 0, "fade_out": 0}
    try:
        c.update(json.loads(path.read_text("utf-8")))
    except json.JSONDecodeError as e:
        die(f"clip.json is not valid JSON: {e}")
    if not Path(c.get("song", "")).is_file():
        die(f"clip.json: song file not found: {c.get('song')!r}")
    for letter in c["cast"]:
        if not re.fullmatch(r"[A-Za-z0-9]", letter):
            die(f"clip.json: cast key {letter!r} must be one letter or digit")
    return c


def probe(path, entries, stream=None):
    cmd = ["ffprobe", "-v", "error"]
    if stream:
        cmd += ["-count_packets", "-select_streams", stream]
    out = subprocess.run([*cmd, "-show_entries", entries, "-of", "json", str(path)], capture_output=True, text=True)
    if out.returncode:
        die(f"cannot read {path}: {out.stderr.strip()[-200:]}")
    return json.loads(out.stdout)


def duration(path):
    return float(probe(path, "format=duration")["format"]["duration"])


def frame_count(path):
    streams = probe(path, "stream=nb_read_packets", "v:0")["streams"]
    return int(streams[0]["nb_read_packets"]) if streams else 0


def sound(path, start=0, length=None, rate=16000):
    import numpy as np
    cut = ["-t", str(length)] if length is not None else []
    out = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", *cut, "-i", str(path), "-vn", "-ac", "1",
                          "-ar", str(rate), "-f", "f32le", "-"], capture_output=True)
    return np.frombuffer(out.stdout, np.float32)


def fingerprint(*parts):
    h = hashlib.sha256()
    for p in parts:
        data = p.read_bytes() if isinstance(p, Path) else str(p).encode()
        h.update(hashlib.sha256(data).digest())
    return h.hexdigest()[:16]


def read_json(path, default=None):
    path = Path(path)
    return json.loads(path.read_text("utf-8")) if path.exists() else default


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    tmp.replace(path)


@dataclass
class Shot:
    id: str
    start: float
    end: float
    who: str
    sings: str
    picture: str
    motion: str
    source: str
    at: float
    end_frame: str | None
    first: int
    last: int
    generate: int = 0

    @property
    def frames(self):
        return self.last - self.first

    @property
    def own(self):
        return self.source == self.id


def shots(c):
    path = Path("shots.txt")
    if not path.exists():
        die("no shots.txt in this folder")
    out, problems = [], []
    for n, line in enumerate(path.read_text("utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        f = [x.strip() for x in line.split("|")]
        if len(f) != 7:
            problems.append(f"line {n}: needs 7 fields split by |, has {len(f)}")
            continue
        extra = c["clips"].get(f[0], {})
        who, sings = f[3].replace("-", ""), f[4].replace("-", "")
        try:
            start, end = seconds(f[1]), seconds(f[2])
        except ValueError:
            problems.append(f"line {n}: bad time")
            continue
        s = Shot(f[0], start, end, who, sings, f[5], f[6], extra.get("from", f[0]), float(extra.get("at", 0)),
                 extra.get("end_frame"), round(start * c["fps"]), round(end * c["fps"]))
        if not re.fullmatch(r"[A-Za-z0-9_]+", s.id):
            problems.append(f"line {n}: id {s.id!r} may hold only letters, digits and _")
        if s.frames < 1:
            problems.append(f"{s.id}: ends before it starts")
        for letter in dict.fromkeys(who + sings):
            if letter not in c["cast"]:
                problems.append(f"{s.id}: {letter!r} is not in the cast")
        if set(sings) - set(who):
            problems.append(f"{s.id}: someone sings who is not in the picture")
        if sings and c["instrumental"]:
            problems.append(f"{s.id}: sings, but clip.json says instrumental")
        if sings and s.end_frame:
            problems.append(f"{s.id}: a singing shot cannot have an end frame")
        if s.at < 0:
            problems.append(f"{s.id}: 'at' cannot be negative")
        out.append(s)
    if not out and not problems:
        problems.append("there are no shots")
    by_id = {s.id: s for s in out}
    if len(by_id) != len(out):
        problems.append("two shots have the same id")
    if out and out[0].first != 0:
        problems.append(f"the first shot starts at {out[0].start}, not 0")
    for a, b in zip(out, out[1:]):
        if a.last != b.first:
            problems.append(f"{a.id} ends at {a.end} but {b.id} starts at {b.start}")
    for name in c["clips"]:
        if name not in by_id:
            problems.append(f"clip.json: clips has {name!r}, which is not in shots.txt")
    for s in out:
        if s.source not in by_id or not by_id[s.source].own:
            problems.append(f"{s.id}: 'from' must name a shot with its own video")
    if out:
        length = duration(c["song"])
        if abs(out[-1].last - length * c["fps"]) > 1.5:
            problems.append(f"the last shot ends at {out[-1].end}, the song ends at {length:.2f}")
    for s in out if not problems else []:
        if s.own:
            need = max(u.at + u.frames / c["fps"] for u in out if u.source == s.id) + SPARE
            s.generate = max(SHORTEST, math.ceil(need - 1e-6))
            if s.generate > LONGEST:
                problems.append(f"{s.id}: needs {need:.1f} s of video, the most is {LONGEST}. Split it.")
    if problems:
        die("shots.txt:\n  " + "\n  ".join(problems))
    return out


def pick(all_shots, ids):
    if ids == ["all"]:
        return all_shots
    by_id = {s.id: s for s in all_shots}
    missing = [i for i in ids if i not in by_id]
    if missing or not ids:
        die(f"unknown shots: {missing}" if missing else "name the shots, or say all")
    return [by_id[i] for i in dict.fromkeys(ids)]


@dataclass
class Line:
    text: str
    singers: str
    section: int
    pin: float | None = None
    pin_end: float | None = None


def lyrics(c):
    if c["instrumental"]:
        return [], []
    path = Path("lyrics.txt")
    if not path.exists():
        die("no lyrics.txt. For a song without words set instrumental to true in clip.json")
    sections, out, singers = [], [], ""
    for n, raw in enumerate(path.read_text("utf-8").splitlines(), 1):
        text = raw.strip()
        if not text:
            continue
        if text.startswith("["):
            f = [x.strip() for x in text.strip("[]").split("|")]
            window = None
            if len(f) > 1 and f[1]:
                try:
                    a, b = f[1].split("-")
                    window = (seconds(a), seconds(b))
                except ValueError:
                    die(f"lyrics.txt line {n}: the time must look like 0:22-0:51")
                if window[0] >= window[1]:
                    die(f"lyrics.txt line {n}: the section ends before it starts")
            sections.append((f[0], window))
            singers = f[2].replace("+", "") if len(f) > 2 else ""
            continue
        if not sections:
            sections.append(("", None))
        pin, pin_end, who = None, None, singers
        if m := re.match(r"@([\d:.]+)(?:-([\d:.]+))?\s+(.*)", text):
            try:
                pin, pin_end, text = seconds(m[1]), seconds(m[2]) if m[2] else None, m[3]
            except ValueError:
                die(f"lyrics.txt line {n}: the time must look like @0:48.5 or @0:48.5-0:51")
            if pin_end is not None and pin_end <= pin:
                die(f"lyrics.txt line {n}: the line ends before it starts")
        if m := re.match(r"([A-Za-z0-9](?:\+[A-Za-z0-9])*)>\s*(.*)", text):
            who, text = m[1].replace("+", ""), m[2]
        for letter in who:
            if letter not in c["cast"]:
                die(f"lyrics.txt line {n}: {letter!r} is not in the cast")
        out.append(Line(text, who, len(sections) - 1, pin, pin_end))
    if not out:
        die("lyrics.txt has no lines. For a song without words set instrumental to true in clip.json")
    return sections, out


def timed_lyrics(c):
    if c["instrumental"]:
        return []
    data = read_json("lyrics.json")
    if not data:
        die("no lyrics.json. Run align first")
    if data["song"] != fingerprint(Path(c["song"])):
        die("lyrics.json was made from another version of the song. Run align again")
    if data["lyrics"] != fingerprint(Path("lyrics.txt")):
        die("lyrics.txt changed after lyrics.json was made. Run align again")
    return data["lines"]


def screens(lines):
    edges = sorted({t for l in lines for t in (l["start"], l["end"])})
    out = []
    for start, end in zip(edges, edges[1:]):
        active = [l for l in lines if l["start"] < end and l["end"] > start]
        if active and end - start > 0.02:
            out.append((start, end, active))
    return out


def still_needed(c, all_shots):
    out, song = [], fingerprint(Path(c["song"]))
    if not c["instrumental"]:
        voice, lines = read_json("audio/vocals.json"), read_json("lyrics.json")
        if not voice or voice["song"] != song:
            out.append("the separated voice" + (" again, the song changed" if voice else "") + ": run voice split")
        if not lines or lines["song"] != song or lines["lyrics"] != fingerprint(Path("lyrics.txt")):
            out.append("line times" + (" again, the song or the words changed" if lines else "") + ": run align")
        if not c.get("font") or not Path(c["font"]).expanduser().is_file():
            out.append("a font file in clip.json, for the subtitles")
    pictures = {"character sheet": [v.get("sheet", f"characters/{k}.png") for k, v in c["cast"].items()],
                "frame": [f"frames/{s.id}.png" for s in all_shots if s.own], "end frame": [s.end_frame for s in all_shots if s.own and s.end_frame],
                "video": [f"videos/{s.id}.mp4" for s in all_shots if s.own]}
    for name, paths in pictures.items():
        missing = [p for p in paths if not Path(p).exists()]
        if missing:
            out.append(f"{len(missing)} of {len(paths)} {name}s: {', '.join(missing[:3])}{' ...' if len(missing) > 3 else ''}")
    return out


def status(c, all_shots):
    for s in all_shots:
        row = [f"{s.id:6} {stamp(s.start)}-{stamp(s.end)} sings {s.sings or '-':3}"]
        if not s.own:
            row.append(f"uses {s.source} from {s.at} s")
        else:
            row.append(f"makes {s.generate:2} s")
            row.append("frame ok" if Path(f"frames/{s.id}.png").exists() else "no frame")
            for kind, folder in (("video", "videos"), ("4k", "upscaled")):
                r = read_json(f"jobs/{kind}/{s.id}.json")
                state = r["state"] if r else "own file" if Path(f"{folder}/{s.id}.mp4").exists() else "none"
                row.append(f"{kind}: {state}")
        print("  ".join(row))
    print("To see which videos are out of date: run paid quote video all")


def in_codex():
    return bool(os.environ.get("CODEX_THREAD_ID") or os.environ.get("CODEX_SANDBOX"))


def doctor():
    def run(*cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=30).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            return False

    def writable(path):
        path = Path(path)
        while not path.exists():
            path = path.parent
        return os.access(path, os.W_OK)

    def say(ok, name, need):
        print(f"{'ok     ' if ok else 'MISSING'} {name}{'' if ok else ': ' + need}")

    say(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg", "needed for everything")
    cache = os.environ.get("UV_CACHE_DIR") or "~/.cache/uv"
    say(writable(Path(cache).expanduser()), "uv cache is writable",
        "the sandbox blocks it. Allow writing there, or set UV_CACHE_DIR to a folder in the project")
    models = os.environ.get("HF_HOME") or "~/.cache/huggingface"
    say(writable(Path(models).expanduser()), "model cache is writable", "timing lyrics needs it. Allow it, or set HF_HOME")
    say(writable("."), "project folder is writable", "allow writing here")
    say(run("curl", "-sSfI", "-m", "10", "https://pypi.org"), "network",
        "needed for models, pictures and video. In Codex, allow network access")
    if in_codex():
        print("ok      pictures: use the built-in image tool of this session")
    else:
        say(run("codex", "login", "status"), "codex",
            "not found or not signed in. It draws the pictures. Or use another image tool with: run frames shots all --print")
    say(run("higgsfield", "account", "status"), "higgsfield",
        "not found or not signed in. It animates the shots and makes 4K. Every other step works without it")


if __name__ == "__main__":
    p = argparse.ArgumentParser(prog="run mv", description="Check the project in the current folder.")
    p.add_argument("command", choices=["doctor", "check", "status"])
    command = p.parse_args().command
    if command == "doctor":
        doctor()
    else:
        c = config()
        found = shots(c)
        _, words = lyrics(c)
        if command == "status":
            status(c, found)
        film, made = sum(s.frames for s in found) / c["fps"], sum(s.generate for s in found)
        print(f"{len(found)} shots, {film:.1f} s of film, {made} s of video to generate, {len(words)} lyric lines")
        for thing in still_needed(c, found):
            print("still needed:", thing)
