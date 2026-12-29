import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np

import mv

RATE = 16000
DEMUCS = ["uvx", "--python", "3.11", "--from", "demucs", "--with", "torch<2.7", "--with", "torchaudio<2.7",
          "--with", "soundfile", "--with", "numpy<2", "demucs", "--two-stems", "vocals"]


def split(c, stem):
    target = Path(c["vocals"])
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        if stem:
            made = Path(stem)
        else:
            wav = Path(tmp, "song.wav")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", c["song"], "-vn", "-ac", "2", "-ar", "44100", wav], check=True)
            if subprocess.run([*DEMUCS, "-o", tmp, wav], stdout=subprocess.DEVNULL).returncode:
                mv.die("demucs failed, see the message above")
            made = Path(tmp, "htdemucs", "song", "vocals.wav")
            shutil.copy(made.with_name("no_vocals.wav"), target.parent / "music.wav")
        gap = abs(mv.duration(made) - mv.duration(c["song"]))
        if gap > 0.1:
            mv.die(f"the voice file and the song differ by {gap:.2f} s, so they are not the same version")
        if made.resolve() != target.resolve():
            shutil.copy(made, target)
    mv.write_json("audio/vocals.json", {"song": mv.fingerprint(Path(c["song"])), "made_by": stem or "demucs"})
    print(f"{target} is ready")


def vocals(c):
    record = mv.read_json("audio/vocals.json")
    if not record or not Path(c["vocals"]).exists():
        mv.die("no separated voice. Run: voice split")
    if record["song"] != mv.fingerprint(Path(c["song"])):
        mv.die("the separated voice is from another version of the song. Run: voice split")
    return mv.sound(c["vocals"], rate=RATE)


def stretches(x, quiet=-32, gap=0.5):
    h = RATE // 10
    n = len(x) // h
    level = 20 * np.log10(np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)) + 1e-6)
    out = []
    for i in np.flatnonzero(level > quiet):
        t = i / 10
        if out and t - out[-1][1] <= gap:
            out[-1][1] = t + 0.1
        else:
            out.append([t, t + 0.1])
    return [(a, b) for a, b in out if b - a > 0.2]


def tone(x):
    w = int(0.06 * RATE)
    window = np.hanning(w)
    shape = np.fft.irfft(abs(np.fft.rfft(window, 2 * w)) ** 2)
    low, high = RATE // 1100, RATE // 70
    rows = []
    for i in range(0, len(x) - w, RATE // 20):
        f = x[i:i + w] * window
        a = np.fft.irfft(abs(np.fft.rfft(f, 2 * w)) ** 2)
        if a[0] < 1e-9:
            continue
        r = a[low:high] / a[0] / (shape[low:high] / shape[0])
        best = next((k for k in range(1, len(r) - 1) if r[k] > 0.9 * r.max() and r[k - 1] <= r[k] >= r[k + 1]), r.argmax())
        rows.append((a[0], min(1, r.max()), RATE / (low + best)))
    if not rows:
        return None
    rows = np.array(rows)
    loud = rows[rows[:, 0] >= np.percentile(rows[:, 0], 35)]
    return *np.percentile(loud[:, 2], (25, 75)), np.median(loud[:, 1]), (loud[:, 1] < 0.75).mean()


def who(c):
    x = vocals(c)
    print(" #  start  singer  pitch, Hz  clean  rough  text")
    for i, l in enumerate(mv.timed_lyrics(c)):
        t = tone(x[int(l["start"] * RATE):int(l["end"] * RATE)])
        numbers = f"{t[0]:4.0f}-{t[1]:<4.0f}  {t[2]:.2f}   {t[3]:.2f}" if t else "   no voice found      "
        print(f"{i:2} {mv.stamp(l['start']):>7}  {l['singers'] or '?':5} {numbers}  {l['text']}")


def best_match(piece, song):
    n = 1 << (len(song) + len(piece) - 1).bit_length()
    c = np.fft.irfft(np.fft.rfft(song, n) * np.conj(np.fft.rfft(piece, n)), n)[:max(1, len(song) - len(piece) + 1)]
    total = np.concatenate([[0], np.cumsum(song.astype(float) ** 2)])
    power = total[len(piece):len(piece) + len(c)] - total[:len(c)]
    score = c[:len(power)] / np.sqrt(power * (piece.astype(float) ** 2).sum() + 1e-9)
    return int(score.argmax()), float(score.max())


def changed(c):
    x = vocals(c)
    song = mv.fingerprint(Path(c["song"]))
    for s in mv.shots(c):
        record, piece = mv.read_json(f"jobs/video/{s.id}.json"), Path(f"audio/pieces/{s.id}.mp3")
        if not s.sings or not s.own or not record or record["state"] != "done" or not piece.exists():
            continue
        p = mv.sound(piece, rate=RATE)
        first = int(s.start * RATE)
        near = max(0, first - RATE // 20)
        k, score = best_match(p, x[near:first + len(p) + RATE // 20])
        if score > 0.9:
            record.update(song=song, start=s.start)
            mv.write_json(f"jobs/video/{s.id}.json", record)
            print(f"{s.id}: same, the video still fits")
            continue
        k, score = best_match(p, x)
        if score > 0.9:
            print(f"{s.id}: moved to {mv.stamp(k / RATE)}. Change its times in shots.txt, then run this again")
        else:
            print(f"{s.id}: changed (match {score:.2f}). Make this shot again")


if __name__ == "__main__":
    p = argparse.ArgumentParser(prog="run voice")
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("split", help="separate the voice from the music")
    s.add_argument("--stem", help="use this ready voice file, for example a Suno stem")
    sub.add_parser("activity", help="list when somebody sings")
    sub.add_parser("who", help="pitch and roughness of every line")
    sub.add_parser("changed", help="after a new song version: which singing shots still fit")
    a = p.parse_args()
    c = mv.config()
    if c["instrumental"]:
        mv.die("this song is instrumental, there is no voice to work on")
    if a.command == "split":
        split(c, a.stem)
    elif a.command == "activity":
        for start, end in stretches(vocals(c)):
            print(f"{mv.stamp(start)}-{mv.stamp(end)}")
    elif a.command == "who":
        who(c)
    else:
        changed(c)
