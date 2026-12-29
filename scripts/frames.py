import argparse
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import mv

RULES = ("Use your built-in image generation tool, one separate call and one separate picture per item below. "
         "The attached pictures are references of fictional characters and places: look at them first and keep the same face, hair and outfit. "
         "Save each picture under the exact path given, in the current folder. Look at every result. If a character has the wrong face or "
         "outfit, or the text is wrong, or there is a split panel nobody asked for, make that item again, at most once. "
         "Do not write scripts that draw pictures. Finish all items.")
NEW, LOGS = Path("frames/new"), Path("frames/logs")


def prompt(c, s):
    cast = "".join(f' "{c["cast"][k]["name"]}" is exactly the person of {Path(c["cast"][k]["sheet"]).name}: {c["cast"][k]["look"]}.'
                   for k in s.who)
    return (f"{s.picture}.{cast} {c['look']} One single full-bleed 16:9 landscape frame. "
            "No text, letters, logos, watermark, borders or split panels.")


def is_picture(path):
    return path.exists() and subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "null", "-"], capture_output=True).returncode == 0


def draw(items, references, model):
    text = "\n\n".join(f"## ./{NEW}/{target.name}\n{words}" for target, words in items)
    cmd = ["codex", "exec", "--skip-git-repo-check", "-s", "workspace-write", "-c", "model_reasoning_effort=low"]
    if model:
        cmd += ["-m", model]
    for path in references:
        cmd += ["-i", str(Path(path).resolve())]
    log = LOGS / f"{items[0][0].stem}.log"
    with log.open("w") as f:
        code = subprocess.run([*cmd, "-"], input=f"{RULES}\n\n{text}\n", text=True, stdout=f, stderr=subprocess.STDOUT).returncode
    out = []
    for target, _ in items:
        made = NEW / target.name
        if not is_picture(made):
            out.append(f"{target}: NOT made, codex exit code {code}, see {log}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            old = target.parent / "old"
            old.mkdir(exist_ok=True)
            target.rename(old / f"{target.stem}-{time.time_ns()}{target.suffix}")
        made.replace(target)
        out.append(f"{target}: ready")
    return out


def run(batches, workers, model):
    if not shutil.which("codex"):
        mv.die("codex is not installed. Use another image tool")
    missing = sorted({str(p) for _, references in batches for p in references if not Path(p).exists()})
    if missing:
        mv.die(f"these pictures are needed first: {', '.join(missing)}")
    NEW.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(exist_ok=True)
    for items, _ in batches:
        for target, _ in items:
            (NEW / target.name).unlink(missing_ok=True)
    failed = 0
    with ThreadPoolExecutor(max(1, workers)) as pool:
        for lines in pool.map(lambda b: draw(*b, model), batches):
            print("\n".join(lines), flush=True)
            failed += sum("NOT made" in line for line in lines)
    if failed:
        mv.die(f"{failed} pictures were not made. Run the same command again")


def draw_shots(a):
    c = mv.config()
    chosen = [s for s in mv.pick(mv.shots(c), a.shots) if s.own]
    if a.show or mv.in_codex():
        if not a.show:
            print("This is Codex already. Draw these with your own image tool and attach the named sheets:\n")
        for s in chosen:
            sheets = ", ".join(c["cast"][k]["sheet"] for k in s.who) or "none"
            print(f"## frames/{s.id}.png\nsheets: {sheets}\n{prompt(c, s)}\n")
        return
    if a.force and a.shots == ["all"]:
        mv.die("--force needs shot IDs, not all")
    todo = [s for s in chosen if a.force or not Path("frames", f"{s.id}.png").exists()]
    size = max(1, min(4, -(-len(todo) // max(1, a.workers))))
    batches = []
    for i in range(0, len(todo), size):
        part = todo[i:i + size]
        batches.append(([(Path("frames", f"{s.id}.png"), prompt(c, s)) for s in part],
                        list(dict.fromkeys(c["cast"][k]["sheet"] for s in part for k in s.who))))
    run(batches, a.workers, a.model)


if __name__ == "__main__":
    p = argparse.ArgumentParser(prog="run frames", description="Draw pictures with Codex.")
    p.add_argument("--model", help="a Codex model, if not your default")
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("shots", help="the first frame of every shot, from shots.txt")
    s.add_argument("shots", nargs="+", help="shot IDs, or all")
    s.add_argument("--print", action="store_true", dest="show", help="only print the prompts, for another image tool")
    s.add_argument("--force", action="store_true", help="draw these again, the old ones are kept")
    s.add_argument("--workers", type=int, default=4)
    s = sub.add_parser("picture", help="one picture: a character sheet, an end frame, the title or the cover")
    s.add_argument("out", type=Path, help="for example characters/A.png")
    s.add_argument("prompt")
    s.add_argument("--like", nargs="+", default=[], metavar="PICTURE", help="pictures it must match")
    a = p.parse_args()
    if a.command == "shots":
        draw_shots(a)
    elif mv.in_codex():
        mv.die("this is Codex already. Draw it with your own image tool")
    else:
        run([([(a.out, a.prompt)], a.like)], 1, a.model)
