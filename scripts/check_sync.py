import argparse
import subprocess
from pathlib import Path

import numpy as np

import mv
import voice

RATE = 8000
STEP = RATE // 100


def loudness(x):
    n = len(x) // STEP
    return np.log1p(200 * np.sqrt((x[:n * STEP].reshape(n, STEP) ** 2).mean(1)))


def offset(song, made, most=2.5):
    a, b = loudness(song), loudness(made)
    if len(a) < 50 or len(b) < 50 or a.max() < 0.7 or b.max() < 0.7:
        return None
    best = (-1.0, 0, 0)
    for lag in range(-int(most * 100), int(most * 100) + 1):
        p, q = (a[:len(b) - lag], b[lag:]) if lag >= 0 else (a[-lag:], b)
        n = min(len(p), len(q))
        if n < max(50, 0.5 * len(a)):
            continue
        p, q = p[:n] - p[:n].mean(), q[:n] - q[:n].mean()
        score = float((p * q).sum() / (np.sqrt((p ** 2).sum() * (q ** 2).sum()) + 1e-9))
        # A short overlap often matches by luck.
        best = max(best, (score * n / len(a), lag, score))
    return best[1] / 100, best[2]


def spectrum(x):
    w, h = 512, RATE // 20
    if len(x) < w + h:
        return np.zeros((0, 105))
    f = np.array([abs(np.fft.rfft(x[i:i + w] * np.hanning(w)))[4:109] for i in range(0, len(x) - w, h)])
    f = np.log1p(200 * f / (f.max() + 1e-9))
    return np.array([np.convolve(row, np.ones(5) / 5, "same") for row in f])


def syllables(song, made):
    a, b = spectrum(song), spectrum(made)
    n, out = min(len(a), len(b)), []
    for i in range(0, n - 4, 10):
        part, scores = a[i:min(i + 10, n)], []
        for j in range(i - 3, i + 4):
            if 0 <= j and j + len(part) <= n:
                scores.append(np.corrcoef(part.ravel(), b[j:j + len(part)].ravel())[0, 1])
        out.append(float(np.nanmax(scores)) if scores and np.isfinite(scores).any() else 0.0)
    return out


def sheet(paths, out):
    inputs, graph = [], []
    for n, (path, at, length) in enumerate(paths):
        inputs += ["-ss", f"{at:.3f}", "-t", f"{length:.3f}", "-i", str(path)]
        graph.append(f"[{n}:v]fps={5 / length:.5f}:round=up,scale=480:270,tpad=stop_mode=clone:stop=5,trim=end_frame=5,tile=5x1:padding=4[r{n}]")
    rows = "".join(f"[r{n}]" for n in range(len(paths)))
    graph.append(f"{rows}vstack={len(paths)}[v]" if len(paths) > 1 else "[r0]null[v]")
    out.parent.mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(graph), "-map", "[v]", "-frames:v", "1", str(out)], check=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(prog="run check_sync", description="Compare the voice track of each video with the song. It cannot see lips.")
    p.add_argument("shots", nargs="+", help="shot IDs, or all")
    a = p.parse_args()
    c = mv.config()
    chosen = [s for s in mv.pick(mv.shots(c), a.shots) if Path("videos", f"{s.source}.mp4").exists()]
    if not chosen:
        mv.die("none of these shots has a video yet")
    singing = [s for s in chosen if s.sings]
    if singing:
        voice.vocals(c)
    for s in singing:
        path, length = Path("videos", f"{s.source}.mp4"), s.frames / c["fps"]
        song = mv.sound(c["vocals"], s.start, length, RATE)
        found = offset(song, mv.sound(path, s.at, length + 2.5, RATE))
        if not found:
            print(f"{s.id}: no result, the song or the video is silent here. Look and listen")
            continue
        late, match = found
        half = syllables(song, mv.sound(path, max(0, s.at + late), length, RATE))
        advice = "looks right"
        if match < 0.6:
            advice = "weak match, the words may be wrong, listen to it"
        elif late > 0.08:
            advice = f"the video is late: set \"at\": {s.at + late:.2f} for {s.id} in clip.json"
        elif late < -0.08 and s.at + late >= 0:
            advice = f"cut too far in: set \"at\": {s.at + late:.2f} for {s.id} in clip.json"
        elif late < -0.08:
            advice = "the video sings too early, make it again"
        print(f"{s.id}: late by {late:+.2f} s, match {match:.2f}, {advice}. Each half second: {' '.join(f'{v:.1f}' for v in half)}")
    for i in range(0, len(chosen), 8):
        part = chosen[i:i + 8]
        out = Path("check", f"{part[0].id}-{part[-1].id}.jpg")
        sheet([(Path("videos", f"{s.source}.mp4"), s.at, s.frames / c["fps"]) for s in part], out)
        print(f"look at {out}, rows: {' '.join(s.id for s in part)}")
