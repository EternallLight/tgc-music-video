import os
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from PIL import Image, ImageDraw

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
FAKE = Path(__file__).resolve().with_name("fake_higgsfield.py")
sys.path.insert(0, str(SCRIPTS))

import mv
import paid
import titles

RATE = 16000
LENGTH = 12


def wav(path, x):
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((np.clip(x, -1, 1) * 32000).astype("<i2").tobytes())


def singing(length, seed=1):
    rng, x, at = np.random.default_rng(seed), np.zeros(int(length * RATE)), 0
    while at < len(x):
        n = min(int(rng.uniform(0.1, 0.35) * RATE), len(x) - at)
        t, pitch = np.arange(n) / RATE, rng.uniform(150, 500)
        x[at:at + n] = sum(np.sin(2 * np.pi * pitch * k * t) / k for k in range(1, 6)) * np.hanning(n) * rng.uniform(0.1, 0.4)
        at += n + int(rng.uniform(0.02, 0.15) * RATE)
    return x


def font(path, text):
    names = [".notdef", *(f"g{ord(ch)}" for ch in sorted(set(text)))]
    pen = TTGlyphPen(None)
    pen.moveTo((50, 0))
    for point in ((50, 700), (450, 700), (450, 0)):
        pen.lineTo(point)
    pen.closePath()
    box = pen.glyph()
    f = FontBuilder(1000)
    f.setupGlyphOrder(names)
    f.setupCharacterMap({ord(ch): f"g{ord(ch)}" for ch in set(text)})
    f.setupGlyf({name: box for name in names})
    f.setupHorizontalMetrics({name: (500, 50) for name in names})
    f.setupHorizontalHeader(ascent=800, descent=-200)
    f.setupNameTable({"familyName": "Boxes", "styleName": "Regular"})
    f.setupOS2()
    f.setupPost()
    f.save(path)


def film(path, seconds, color="red", sound=None):
    extra = ["-i", str(sound), "-map", "0:v", "-map", "1:a"] if sound else []
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color={color}:s=320x180:r=24:d={seconds}", *extra,
                    "-pix_fmt", "yuv420p", str(path)], check=True)


class Project(unittest.TestCase):
    config = {"song": "song.wav", "font": "font.ttf", "look": "Film still.",
              "cast": {"A": {"name": "Ann", "sheet": "characters/A.png", "look": "red coat"},
                       "B": {"name": "Bo", "sheet": "characters/B.png", "look": "blue hat"}}}
    shots = "s1|0|3.21|A|A|a|b\ns2|3.21|5.55|AB|-|a|b\ns3|5.55|9|B|B|a|b\ns4|9|12|-|-|a|b\n"
    lyrics = "[Verse | 0:00-0:06 | A]\nhold on\nmy friend\n[Chorus | 0:06-0:12 | B]\nhold on\nto me\n"
    words = [("hold", 1, 1.4), ("on", 1.5, 2), ("my", 3, 3.2), ("friend", 3.3, 4),
             ("hold", 7, 7.4), ("on", 7.5, 8), ("to", 9, 9.2), ("me", 9.3, 10)]

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(folder.name)
        for name in ("characters", "frames", "videos", "bin"):
            Path(name).mkdir()
        self.voice = singing(LENGTH)
        wav("song.wav", self.voice)
        font("font.ttf", "abcdefghijklmnopqrstuvwxyz灯を守る人")
        for name in ("characters/A", "characters/B", "frames/s1", "frames/s2", "frames/s3", "frames/s4"):
            Image.new("RGB", (64, 36), "gray").save(name + ".png")
        fake = Path("bin/higgsfield")
        fake.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{FAKE}" "$@"\n')
        fake.chmod(0o755)
        self.write()

    def write(self, shots=None, lyrics=None, **config):
        mv.write_json("clip.json", {**self.config, **config})
        Path("shots.txt").write_text(shots or self.shots)
        Path("lyrics.txt").write_text(lyrics or self.lyrics, "utf-8")

    def run_script(self, name, *args, ok=True, mode=""):
        env = {**os.environ, "MODE": mode, "PATH": f"{Path('bin').resolve()}:{os.environ['PATH']}", "PYTHONDONTWRITEBYTECODE": "1"}
        r = subprocess.run([sys.executable, str(SCRIPTS / f"{name}.py"), *map(str, args)], capture_output=True, text=True, env=env)
        text = r.stdout + r.stderr
        self.assertNotIn("Traceback", text)
        self.assertEqual(r.returncode == 0, ok, text)
        return text

    def calls(self, word):
        return Path("fake/calls").read_text().split().count(word) if Path("fake/calls").exists() else 0

    def suno(self, words=None):
        rows = [{"word": w, "start_s": a, "end_s": b} for w, a, b in words or self.words]
        mv.write_json("suno.json", {"status": "complete", "words": rows})

    def lines(self):
        return mv.read_json("lyrics.json")["lines"]


class Loader(Project):
    def test_every_time_becomes_one_frame_number(self):
        found = mv.shots(mv.config())
        self.assertEqual([s.first for s in found], [0, 77, 133, 216])
        self.assertEqual(sum(s.frames for s in found), LENGTH * 24)

    def test_short_cut_makes_the_shortest_video(self):
        self.assertEqual([s.generate for s in mv.shots(mv.config())], [4, 4, 4, 4])

    def test_reused_video_is_long_enough(self):
        self.write(clips={"s4": {"from": "s2", "at": 4}})
        self.assertEqual({s.id: s.generate for s in mv.shots(mv.config())}, {"s1": 4, "s2": 8, "s3": 4, "s4": 0})

    def test_bad_shot_lists_are_explained(self):
        for old, new, word in (("s2|3.21", "s2|3.5", "s1 ends"), ("|12|", "|11|", "the song ends"), ("|AB|", "|AC|", "not in the cast"),
                               ("9|B|B", "9|A|B", "not in the picture")):
            self.write(shots=self.shots.replace(old, new))
            self.assertIn(word, self.run_script("mv", "check", ok=False))


    def test_check_says_what_is_missing(self):
        Path("characters/B.png").unlink()
        self.write(font="nothing.ttf")
        said = self.run_script("mv", "check")
        for word in ("voice split", "run align", "a font file", "1 of 2 character sheets: characters/B.png", "4 of 4 videos"):
            self.assertIn(word, said)
        self.assertNotIn("frames:", said)


class Assemble(Project):
    def setUp(self):
        super().setUp()
        self.suno()
        self.run_script("align", "--suno", "suno.json")

    def colors(self, path, frames):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "crop=iw:ih/4:0:0,scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True, check=True).stdout
        pixels = np.frombuffer(raw, np.uint8).reshape(-1, 3)
        return "".join("rgb"[int(pixels[n].argmax())] for n in frames)

    def bright(self, t, crop):
        return max(subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", "out/film.mp4", "-frames:v", "1", "-vf", crop, "-f", "rawvideo",
                                   "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout)

    def test_cuts_land_on_the_right_frame(self):
        for name, color in zip(("s1", "s2", "s3", "s4"), ("red", "lime", "blue", "red")):
            film(f"videos/{name}.mp4", 4, color)
        self.assertIn("288 frames", self.run_script("assemble", "out/film.mp4", "--height", 360))
        self.assertEqual(self.colors("out/film.mp4", (0, 76, 77, 132, 133, 215, 216, 287)), "rrggbbrr")

    def test_too_short_footage_is_refused(self):
        film("videos/s1.mp4", 2)
        self.assertIn("s1: videos/s1.mp4 is 2.00 s", self.run_script("assemble", "out/film.mp4", "--stills", ok=False))
        self.assertFalse(Path("out/film.mp4").exists())

    def test_reused_video_starts_at_its_point(self):
        film("a.mp4", 4, "red")
        film("b.mp4", 4, "blue")
        subprocess.run(["ffmpeg", "-v", "error", "-i", "a.mp4", "-i", "b.mp4", "-filter_complex", "concat=n=2", "videos/s2.mp4"], check=True)
        self.write(clips={"s4": {"from": "s2", "at": 4}})
        self.run_script("assemble", "out/film.mp4", "--stills", "--height", 360)
        self.assertEqual(self.colors("out/film.mp4", (80, 216, 287)), "rbb")

    def test_subtitles_and_title_are_drawn(self):
        art = Image.new("RGB", (400, 200), (0, 255, 0))
        ImageDraw.Draw(art).rectangle((50, 50, 350, 150), fill="white")
        art.save("title.png")
        self.write(title={"picture": "title.png", "start": 5, "seconds": 2, "credit": "by me"})
        self.run_script("assemble", "out/film.mp4", "--stills", "--height", 360)
        low, middle = "crop=iw:ih/6:0:ih*5/6", "crop=iw/4:ih/4"
        self.assertGreater(self.bright(1.7, low), 200)
        self.assertLess(self.bright(2.8, low), 150)
        self.assertGreater(self.bright(6, middle), 200)
        self.assertLess(self.bright(8.5, middle), 150)

    def test_letters_missing_from_the_font_stop_the_work(self):
        self.write(lyrics=self.lyrics.replace("to me", "to mé"))
        self.run_script("align", "--suno", "suno.json")
        self.assertIn("é", self.run_script("assemble", "out/film.mp4", "--stills", ok=False))

    def test_instrumental_needs_no_lyrics_or_voice(self):
        self.write(shots="s1|0|6|A|-|a|b\ns2|6|12|-|-|a|b\n", instrumental=True, font=None)
        for name in ("lyrics.txt", "lyrics.json", "lyrics.srt"):
            Path(name).unlink()
        self.run_script("mv", "status")
        self.assertIn("288 frames", self.run_script("assemble", "out/film.mp4", "--stills", "--height", 360))

    def test_long_line_stays_inside_the_picture(self):
        text = "a very long line that has to go to a second row because nobody can read such small letters on a phone at all"
        path = titles.checked_font("font.ttf", text)
        left, top, right, _ = titles.subtitle((1280, 720), [{"text": text}, {"text": text}], path, 32, ["#ffffff", "#ffcc00"]).getbbox()
        self.assertGreater(left, 20)
        self.assertLess(right, 1260)
        self.assertGreater(top, 720 * 0.5)

    def test_a_song_with_250_lines(self):
        self.write(lyrics="[All | 0:00-0:12 | A]\n" + "\n".join(f"@{i * 0.045:.3f} line" for i in range(250)))
        self.run_script("voice", "split", "--stem", "song.wav")
        self.run_script("align")
        self.assertEqual(len(self.lines()), 250)
        self.assertIn("288 frames", self.run_script("assemble", "out/film.mp4", "--stills", "--height", 180))


class Timing(Project):
    def test_word_pieces_and_repeated_lines(self):
        self.suno([("Ho", 1, 1.2), ("ld", 1.2, 1.4), ("on\n", 1.5, 2), *self.words[2:]])
        self.run_script("align", "--suno", "suno.json")
        self.assertEqual([round(l["start"]) for l in self.lines()], [1, 3, 7, 9])
        self.assertEqual([l["singers"] for l in self.lines()], ["A", "A", "B", "B"])

    def test_missing_line_is_never_silent(self):
        self.suno(self.words[:2])
        self.assertIn("friend", self.run_script("align", "--suno", "suno.json", ok=False))
        mv.write_json("suno.json", {"status": "processing", "words": []})
        self.assertIn("ask Suno again", self.run_script("align", "--suno", "suno.json", ok=False))
        self.assertFalse(Path("lyrics.json").exists())

    def test_hand_fixed_time_wins(self):
        self.write(lyrics=self.lyrics.replace("my friend", "@4.5 my friend"))
        self.suno()
        self.run_script("align", "--suno", "suno.json")
        self.assertEqual(self.lines()[1]["start"], 4.5)
        self.write(lyrics=self.lyrics.replace("my friend", "@4.5-5.25 A> my friend"))
        self.run_script("align", "--suno", "suno.json")
        self.assertEqual((self.lines()[1]["start"], self.lines()[1]["end"]), (4.5, 5.25))

    def test_two_singers_at_once(self):
        self.write(lyrics="[Both | | A]\nhold on\nB> my friend\n")
        self.suno([("hold", 1, 1.5), ("on", 1.5, 4), ("my", 2, 2.5), ("friend", 2.5, 5)])
        self.run_script("align", "--suno", "suno.json")
        texts = [[l["text"] for l in active] for _, _, active in mv.screens(self.lines())]
        self.assertEqual(texts, [["hold on"], ["hold on", "my friend"], ["my friend"]])
        self.assertIn("hold on\nmy friend\n", Path("lyrics.srt").read_text())

    def test_language_without_spaces(self):
        self.write(lyrics="[歌 | | A]\n灯を守る\n守る人\n", language="ja")
        self.suno([("灯", 1, 1.5), ("を守", 1.5, 2), ("る", 2, 3), ("守る", 5, 5.5), ("人", 5.5, 6)])
        self.run_script("align", "--suno", "suno.json")
        self.assertIn("288 frames", self.run_script("assemble", "out/film.mp4", "--stills", "--height", 180))

    def test_old_timing_is_refused(self):
        self.suno()
        self.run_script("align", "--suno", "suno.json")
        Path("lyrics.txt").write_text(self.lyrics + "\n")
        self.assertIn("Run align again", self.run_script("assemble", "out/film.mp4", "--stills", ok=False))
        self.write()
        wav("song.wav", singing(LENGTH, 2))
        self.assertIn("another version", self.run_script("assemble", "out/film.mp4", "--stills", ok=False))


class Paid(Project):
    def setUp(self):
        super().setUp()
        film("service.mp4", 4.2)
        self.run_script("voice", "split", "--stem", "song.wav")

    def make(self, *args, kind="video", **more):
        return self.run_script("paid", "make", kind, *args, **more)

    def test_the_singer_is_told_to_sing_the_audio(self):
        cast = {**self.config["cast"], "A": {**self.config["cast"]["A"], "voice": "growls with a wide open mouth"}}
        self.write(cast=cast)
        c = mv.config()
        asked = [paid.prompt(c, s) for s in mv.shots(c)]
        self.assertIn("Ann growls the vocal of the audio reference with a wide open mouth, lips", asked[0])
        self.assertIn("Bo sings the vocal of the audio reference, lips", asked[2])

    def test_nothing_starts_without_a_number_or_over_it(self):
        self.assertIn("32 credits", self.make("all"))
        self.assertIn("over the limit", self.make("all", "--max-credits", 31, ok=False))
        self.write(budget=20)
        self.assertIn("over the budget", self.make("all", "--max-credits", 100, ok=False))
        self.assertIn("not all", self.make("all", "--force", "--max-credits", 100, ok=False))
        self.assertEqual(self.calls("create"), 0)

    def test_a_ready_shot_is_not_bought_twice(self):
        self.make("all", "--max-credits", 32)
        self.make("all", "--max-credits", 32)
        self.assertEqual(self.calls("create"), 4)
        self.assertIn("spent so far: 32", self.run_script("paid", "quote", "video", "all"))

    def test_crash_before_the_job_id(self):
        self.assertIn("UNKNOWN", self.make("s4", "--max-credits", 8, mode="no id"))
        self.assertIn("may already be paid for", self.make("s4", "--max-credits", 8, ok=False))
        self.assertIn("may already be paid for", self.make("s4", "--force", "--max-credits", 8, ok=False))
        self.assertEqual(self.calls("create"), 1)
        self.run_script("paid", "resolve", "video", "s4", "--job", "01234567-89ab-cdef-0123-456789abcdef")
        self.assertTrue(Path("videos/s4.mp4").exists())
        self.assertIn("spent so far: 8", self.run_script("paid", "quote", "video", "s4"))

    def test_crash_while_waiting_or_downloading(self):
        for shot, mode in (("s2", "slow"), ("s4", "bad link")):
            self.make(shot, "--max-credits", 8, mode=mode)
            self.assertFalse(Path(f"videos/{shot}.mp4").exists())
            self.make(shot, "--max-credits", 8)
        self.run_script("paid", "collect")
        self.assertTrue(Path("videos/s2.mp4").exists() and Path("videos/s4.mp4").exists())
        self.assertEqual(self.calls("create"), 2)

    def test_lost_file_is_fetched_again_for_free(self):
        self.make("s4", "--max-credits", 8)
        Path("videos/s4.mp4").unlink()
        self.make("s4", "--max-credits", 8)
        self.run_script("paid", "collect")
        self.assertTrue(Path("videos/s4.mp4").exists())
        self.assertEqual(self.calls("create"), 1)

    def test_failed_job_can_be_made_again(self):
        self.assertIn("the service says failed", self.make("s4", "--max-credits", 8, mode="failed"))
        self.make("s4", "--max-credits", 8)
        self.assertTrue(Path("videos/s4.mp4").exists())

    def test_new_video_makes_the_4k_copy_old(self):
        self.make("s4", "--max-credits", 8)
        self.make("s4", "--max-credits", 7, kind="4k")
        self.assertIn("s4     ready", self.run_script("paid", "quote", "4k", "s4"))
        film("service.mp4", 4.2, "blue")
        self.make("s4", "--force", "--max-credits", 8)
        self.assertIn("s4     stale", self.run_script("paid", "quote", "4k", "s4"))
        self.assertEqual(len(list(Path("videos/old").iterdir())), 1)

    def test_changed_song_or_picture_makes_shots_old(self):
        self.make("all", "--max-credits", 32)
        wav("song.wav", np.concatenate([self.voice[:RATE * 5], singing(7, 3)]))
        said = self.run_script("paid", "quote", "video", "all")
        self.assertIn("s1     stale", said)
        self.assertIn("s2     ready", said)
        self.run_script("voice", "split", "--stem", "song.wav")
        said = self.run_script("voice", "changed")
        self.assertIn("s1: same", said)
        self.assertIn("s3: changed", said)
        Image.new("RGB", (64, 36), "navy").save("frames/s2.png")
        said = self.run_script("paid", "quote", "video", "all")
        self.assertIn("s1     ready", said)
        self.assertIn("s2     stale", said)
        self.assertIn("s3     stale", said)


class Sync(Project):
    def setUp(self):
        super().setUp()
        self.run_script("voice", "split", "--stem", "song.wav")

    def film(self, late):
        x = self.voice[:int(4.5 * RATE)]
        x = np.concatenate([np.zeros(int(late * RATE)), x]) if late >= 0 else x[int(-late * RATE):]
        wav("track.wav", x)
        film("videos/s1.mp4", 4.5, sound="track.wav")

    def test_late_voice_is_measured_and_fixed(self):
        self.film(0.5)
        self.assertRegex(self.run_script("check_sync", "s1"), r"late by \+0\.(49|50|51|52)")
        self.write(clips={"s1": {"at": 0.5}})
        self.assertIn("looks right", self.run_script("check_sync", "s1"))
        self.assertTrue(Path("check/s1-s1.jpg").exists())

    def test_early_voice_needs_a_new_video(self):
        self.film(-0.4)
        self.assertIn("make it again", self.run_script("check_sync", "s1"))

    def test_silence_is_not_a_good_score(self):
        wav("track.wav", np.zeros(5 * RATE))
        film("videos/s1.mp4", 4.5, sound="track.wav")
        self.assertIn("no result", self.run_script("check_sync", "s1"))
        film("videos/s1.mp4", 4.5)
        self.assertIn("no result", self.run_script("check_sync", "s1"))


class Frames(Project):
    def test_prompts_for_any_image_tool(self):
        said = self.run_script("frames", "shots", "all", "--print")
        self.assertEqual(said.count("## frames/"), 4)
        self.assertIn("characters/A.png, characters/B.png", said)


if __name__ == "__main__":
    unittest.main()
