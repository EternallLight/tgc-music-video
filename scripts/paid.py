import argparse
import json
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import mv

VIDEO, UPSCALE = "minimax_h3", "bytedance_video_upscale"
FOLDER = {"video": "videos", "4k": "upscaled"}
LEDGER = Path("jobs/spent.jsonl")
LOCK = threading.Lock()


def higgsfield(*args, timeout=300):
    if not shutil.which("higgsfield"):
        mv.die("the higgsfield command is not installed. See skills/animate-shots/references/higgsfield.md")
    try:
        r = subprocess.run(["higgsfield", *map(str, args), "--json"], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, "no answer in time"
    try:
        return json.loads(r.stdout), r.stderr.strip() if r.returncode else ""
    except json.JSONDecodeError:
        return None, (r.stderr or r.stdout).strip()[-400:] or "empty answer"


def record_path(kind, shot):
    return Path("jobs", kind, f"{shot}.json")


def prompt(c, s):
    look = f"{c['look']} Natural physics, stable faces and hands. One continuous shot, no cuts. No text, subtitles, logos or split screens."
    if not s.sings:
        return f"{s.motion}. {look}"
    cast = c["cast"]
    sheets = "".join(f" Image {n} is an identity sheet of {cast[k]['name']}: use it only for the face and outfit, never show the sheet."
                     for n, k in enumerate(s.who, 2))
    singers = " and ".join(cast[k]["name"] for k in s.sings)
    verb, _, manner = (cast[s.sings].get("voice", "sings") if len(s.sings) == 1 else "sing together").partition(" ")
    quiet = "".join(f" {cast[k]['name']} never sings or speaks, the lips stay closed the whole time." for k in s.who if k not in s.sings)
    only = "Only " if quiet else ""
    return (f"Image 1 is the opening frame: keep its exact composition, set, light and people.{sheets} "
            f"{only}{singers} {f'{verb} the vocal of the audio reference {manner}'.strip()}, lips precisely synchronised to its words "
            f"(language code: {c['language']}).{quiet} Action: {s.motion}. {look}")


def pictures(c, s):
    frame = Path("frames", f"{s.id}.png")
    extra = [Path(c["cast"][k]["sheet"]) for k in s.who] if s.sings else [Path(s.end_frame)] if s.end_frame else []
    return [frame, *extra]


def inputs(kind, c, s):
    if kind == "4k":
        return mv.fingerprint(Path("videos", f"{s.id}.mp4"))
    return mv.fingerprint(prompt(c, s), s.generate, *pictures(c, s))


def state(kind, c, s):
    r = mv.read_json(record_path(kind, s.id))
    out = Path(FOLDER[kind], f"{s.id}.mp4")
    if r and r["state"] in ("submitting", "submitted"):
        return "unknown" if r["state"] == "submitting" else "running"
    if r and r["state"] == "done" and not out.exists():
        return "file gone"
    if not out.exists() or (r and r["state"] != "done"):
        return "missing"
    if not r:
        return "own file"
    try:
        same = r["inputs"] == inputs(kind, c, s)
    except FileNotFoundError:
        same = False
    if kind == "video" and s.sings:
        same = same and r["song"] == mv.fingerprint(Path(c["song"])) and r["start"] == s.start
    return "ready" if same else "stale"


def check_inputs(kind, c, chosen):
    problems = []
    for s in chosen:
        needed = [Path("videos", f"{s.id}.mp4")] if kind == "4k" else pictures(c, s)
        problems += [f"{s.id}: no {p}" for p in needed if not p.exists()]
    if kind == "4k":
        problems += [f"{s.id}: its video is {state('video', c, s)}. Finish that first" for s in chosen
                     if not problems and state("video", c, s) not in ("ready", "own file")]
    if problems:
        mv.die("not ready:\n  " + "\n  ".join(problems))
    if kind == "video" and any(s.sings for s in chosen):
        v = mv.read_json("audio/vocals.json")
        if not v or v["song"] != mv.fingerprint(Path(c["song"])):
            mv.die("the separated voice is missing or old. Run: voice split")


def upscale_args(s):
    made = mv.read_json(record_path("video", s.id)) or {}
    source = Path("videos", f"{s.id}.mp4")
    same = made.get("job") and made.get("file") == mv.fingerprint(source)
    return ["--resolution", "4k", "--preset", "aigc", "--model_version", "standard", "--video-references", made["job"] if same else source]


def prices(kind, chosen):
    def ask(args):
        data, problem = higgsfield("generate", "cost", *args)
        if not isinstance(data, dict) or not isinstance(data.get("credits"), (int, float)):
            mv.die(f"cannot get the price: {problem or data}")
        return data["credits"]

    if kind == "4k":
        with ThreadPoolExecutor(6) as pool:
            return dict(zip([s.id for s in chosen], pool.map(lambda s: ask([UPSCALE, *upscale_args(s)]), chosen)))
    lengths = sorted({s.generate for s in chosen})
    cost = {n: ask([VIDEO, "--prompt", "x", "--duration", n, "--resolution", "2K", "--aspect_ratio", "16:9"]) for n in lengths}
    return {s.id: cost[s.generate] for s in chosen}


def spent():
    if not LEDGER.exists():
        return 0
    return sum(json.loads(row)["credits"] for row in LEDGER.read_text().splitlines() if row)


def video_args(c, s):
    args = [VIDEO, "--duration", s.generate, "--resolution", "2K", "--aspect_ratio", "16:9", "--prompt", prompt(c, s)]
    frame, *extra = pictures(c, s)
    if not s.sings:
        return [*args, "--start-image", frame, *(["--end-image", extra[0]] if extra else [])]
    piece = Path("audio/pieces", f"{s.id}.mp3")
    piece.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s.start), "-t", str(s.generate), "-i", c["vocals"], "-ac", "1",
                    "-b:a", "192k", piece], check=True)
    for p in (frame, *extra):
        args += ["--image-references", p]
    return [*args, "--audio-references", piece]


def job_id(data):
    while isinstance(data, list) and data:
        data = data[0]
    if isinstance(data, dict):
        if isinstance(data.get("jobs"), list):
            return job_id(data["jobs"])
        data = data.get("id") or data.get("job_id")
    return data if isinstance(data, str) and re.fullmatch(r"[0-9a-fA-F-]{36}", data) else None


def find(data, name):
    if isinstance(data, dict):
        if data.get(name):
            return data[name]
        data = list(data.values())
    if isinstance(data, list):
        return next((x for x in (find(d, name) for d in data) if x), None)
    return None


def claim(kind, shot, force):
    path = record_path(kind, shot)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        old = mv.read_json(path)
        if old["state"] in ("submitting", "submitted"):
            return None
        if old["state"] == "done" and not force:
            return None
        path.rename(path.parent / f"{shot}-{time.time_ns()}.old")
    try:
        with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY), "w") as f:
            json.dump({"state": "submitting"}, f)
    except FileExistsError:
        return None
    return path


def submit(kind, c, s, credits, force):
    args = upscale_args(s) if kind == "4k" else video_args(c, s)
    made_from = inputs(kind, c, s)
    path = claim(kind, s.id, force)
    if not path:
        return f"{s.id}: skipped, a job for it already exists"
    record = {"state": "submitting", "inputs": made_from, "song": mv.fingerprint(Path(c["song"])), "credits": credits, "start": s.start,
              "started": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    mv.write_json(path, record)
    if kind == "4k":
        args = [UPSCALE, *args]
    data, problem = higgsfield("generate", "create", *args)
    job = job_id(data)
    if not job:
        return f"{s.id}: UNKNOWN, no job ID came back ({problem or data}). It may still be running and paid for. See: paid resolve --help"
    with LOCK:
        mv.write_json(path, {**record, "state": "submitted", "job": job})
        with LEDGER.open("a") as f:
            f.write(json.dumps({"kind": kind, "shot": s.id, "job": job, "credits": credits, "at": record["started"]}) + "\n")
    return collect(kind, s.id)


def collect(kind, shot, minutes=25):
    path = record_path(kind, shot)
    record = mv.read_json(path)
    data, problem = higgsfield("generate", "wait", record["job"], "--timeout", f"{minutes}m", "--quiet", timeout=minutes * 60 + 60)
    link = find(data, "result_url")
    if not link:
        now, _ = higgsfield("generate", "get", record["job"])
        word = str(find(now, "status") or "").lower()
        if word in ("failed", "error", "canceled", "cancelled", "nsfw", "rejected"):
            mv.write_json(path, {**record, "state": "failed", "why": word})
            return f"{shot}: the service says {word}. Check on their site whether the credits came back"
        return f"{shot}: still running, or no answer ({problem or word}). Run: paid collect"
    out = Path(FOLDER[kind], f"{shot}.mp4")
    out.parent.mkdir(exist_ok=True)
    tmp = out.with_suffix(".part.mp4")
    try:
        request = urllib.request.Request(link, headers={"User-Agent": "curl/8"})
        with urllib.request.urlopen(request, timeout=120) as r, tmp.open("wb") as f:
            shutil.copyfileobj(r, f)
        good = mv.frame_count(tmp) > 0
    except (OSError, SystemExit) as e:
        return f"{shot}: made, but the download failed ({e}). Run: paid collect. It costs nothing"
    if not good:
        return f"{shot}: the downloaded file is broken. Run: paid collect. It costs nothing"
    if out.exists():
        old = out.parent / "old"
        old.mkdir(exist_ok=True)
        out.rename(old / f"{shot}-{time.time_ns()}.mp4")
    tmp.replace(out)
    mv.write_json(path, {**record, "state": "done", "file": mv.fingerprint(out)})
    return f"{shot}: ready, {out}"


def quote(kind, c, chosen):
    states = {s.id: state(kind, c, s) for s in chosen}
    for s in chosen:
        print(f"{s.id:6} {states[s.id]}")
    print(f"spent so far: {spent():g} credits" + (f" of {c['budget']} in clip.json" if c.get("budget") else ""))
    todo = [s for s in chosen if states[s.id] in ("missing", "stale")]
    if not todo:
        print("nothing to make")
        return
    check_ready = [s for s in todo if kind == "video" or Path("videos", f"{s.id}.mp4").exists()]
    if len(check_ready) < len(todo):
        print(f"{len(todo) - len(check_ready)} shots have no video yet, so their 4K price is not known")
    if check_ready:
        cost = prices(kind, check_ready)
        total = sum(cost.values())
        print(f"{len(check_ready)} to make: {total:g} credits")
        if kind == "video":
            print(f"plan for remakes too: about {total * 1.5:g} credits in all. 4K is extra, its price shows after the first videos")


def make(kind, c, chosen, limit, force):
    states = {s.id: state(kind, c, s) for s in chosen}
    unknown = [i for i, v in states.items() if v == "unknown"]
    if unknown:
        mv.die(f"a job may already be paid for: {', '.join(unknown)}. Look at `higgsfield generate list`, then run: paid resolve")
    todo = [s for s in chosen if states[s.id] == "missing" or (force and states[s.id] != "running")]
    left = {i: v for i, v in states.items() if i not in {s.id for s in todo}}
    if left:
        print("not touched:", ", ".join(f"{i} ({v})" for i, v in left.items()))
    if any(v in ("running", "file gone") for v in left.values()):
        print("to fetch the running ones and the ones whose file is gone, run: paid collect. It is free")
    if any(v == "stale" for v in left.values()):
        print("to make the stale ones again, name them and add --force")
    if not todo:
        return
    check_inputs(kind, c, todo)
    cost = prices(kind, todo)
    total = sum(cost.values())
    print(f"{len(todo)} jobs, {total:g} credits")
    if limit is None:
        print("nothing started. Tell the user this price. After they agree, add --max-credits with their number")
        return
    if total > limit:
        mv.die(f"this costs {total:g} credits, over the limit of {limit:g}. Nothing started")
    if c.get("budget") and spent() + total > c["budget"]:
        mv.die(f"{spent():g} spent + {total:g} is over the budget of {c['budget']} in clip.json. Nothing started")
    LEDGER.parent.mkdir(exist_ok=True)
    with ThreadPoolExecutor(8) as pool:
        for line in pool.map(lambda s: submit(kind, c, s, cost[s.id], force or states[s.id] == "missing"), todo):
            print(line, flush=True)


def collect_all():
    waiting = []
    for kind, folder in FOLDER.items():
        for p in Path("jobs", kind).glob("*.json"):
            now = mv.read_json(p)["state"]
            if now == "submitted" or (now == "done" and not Path(folder, f"{p.stem}.mp4").exists()):
                waiting.append((kind, p.stem))
    if not waiting:
        print("no jobs are running")
        return
    with ThreadPoolExecutor(8) as pool:
        for line in pool.map(lambda w: collect(*w), waiting):
            print(line, flush=True)


def resolve(kind, shot, job, never_started):
    path = record_path(kind, shot)
    record = mv.read_json(path)
    if not record or record["state"] != "submitting":
        mv.die(f"{shot} has no unknown {kind} job")
    if never_started:
        path.rename(path.parent / f"{shot}-{time.time_ns()}.old")
        print(f"{shot}: cleared, it can be made again")
        return
    if not job_id({"id": job}) or "inputs" not in record:
        mv.die("give the full job ID" if "inputs" in record else "the record is incomplete, use --never-started or fetch the file by hand")
    mv.write_json(path, {**record, "state": "submitted", "job": job})
    with LEDGER.open("a") as f:
        f.write(json.dumps({"kind": kind, "shot": shot, "job": job, "credits": record["credits"], "at": record["started"]}) + "\n")
    print(collect(kind, shot))


if __name__ == "__main__":
    p = argparse.ArgumentParser(prog="run paid", description="Everything that spends Higgsfield credits.")
    sub = p.add_subparsers(dest="command", required=True)
    for name, text in (("quote", "show what is ready and what the rest costs"), ("make", "start jobs, only with --max-credits")):
        s = sub.add_parser(name, help=text)
        s.add_argument("kind", choices=list(FOLDER))
        s.add_argument("shots", nargs="+", help="shot IDs, or all")
        if name == "make":
            s.add_argument("--max-credits", type=float, help="the number the user agreed to")
            s.add_argument("--force", action="store_true", help="make these named shots again")
    sub.add_parser("collect", help="fetch finished videos, free")
    s = sub.add_parser("resolve", help="after a crash: say what happened to an unknown job",
                       description="Find the job with `higgsfield generate list`. If it is there, pass its ID. If the user is sure it is not, use --never-started.")
    s.add_argument("kind", choices=list(FOLDER))
    s.add_argument("shot")
    which = s.add_mutually_exclusive_group(required=True)
    which.add_argument("--job")
    which.add_argument("--never-started", action="store_true")
    a = p.parse_args()
    if a.command == "collect":
        collect_all()
    elif a.command == "resolve":
        resolve(a.kind, a.shot, a.job, a.never_started)
    else:
        c = mv.config()
        chosen = [s for s in mv.pick(mv.shots(c), a.shots) if s.own]
        if not chosen:
            mv.die("these shots reuse another shot's video, there is nothing to make")
        if a.command == "quote":
            quote(a.kind, c, chosen)
        else:
            if a.force and a.shots == ["all"]:
                mv.die("--force needs shot IDs, not all")
            make(a.kind, c, chosen, a.max_credits, a.force)
