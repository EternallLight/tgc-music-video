import argparse
import difflib
import json
import re
from pathlib import Path

import numpy as np

import mv
import voice

RATE = voice.RATE
XLSR = "jonatasgrosman/wav2vec2-large-xlsr-53-"
MODELS = {"en": "english", "fr": "french", "de": "german", "es": "spanish", "it": "italian", "pt": "portuguese",
          "nl": "dutch", "pl": "polish", "ru": "russian", "ja": "japanese", "zh": "chinese-zh-cn", "fi": "finnish",
          "hu": "hungarian", "el": "greek"}


def letters(text):
    return re.sub(r"[\W_]", "", text.lower())


def from_suno(path, lines):
    data = json.loads(Path(path).read_text("utf-8"))
    words = data["words"] if isinstance(data, dict) else data
    if not words:
        mv.die(f"{path} has no words. If its status is 'processing', ask Suno again later")
    heard = [(ch, w["start_s"], w["end_s"]) for w in words for ch in letters(w["word"])]
    owner = [i for i, l in enumerate(lines) for _ in letters(l.text)]
    match = difflib.SequenceMatcher(None, "".join(letters(l.text) for l in lines), "".join(h[0] for h in heard), autojunk=False)
    hits = [[] for _ in lines]
    for block in match.get_matching_blocks():
        for k in range(block.size):
            hits[owner[block.a + k]].append(heard[block.b + k])
    return [(h[0][1], h[-1][2], len(h) / max(1, len(letters(l.text)))) if h else None for l, h in zip(lines, hits)]


def windows(sections, lines, length):
    for n, (_, window) in enumerate(sections):
        members = [i for i, l in enumerate(lines) if l.section == n]
        if members:
            yield (*(window or (0, length)), members)


def check_windows(sections, lines):
    used = {l.section for l in lines}
    open_ended = [name or "?" for n, (name, w) in enumerate(sections) if n in used and not w]
    if open_ended and len(used) > 1:
        mv.die(f"lyrics.txt: these sections need a time like [Verse | 0:22-0:51 | A]: {', '.join(open_ended)}")


def with_ctc(model_id, x, sections, lines):
    import torch
    import torchaudio
    from transformers import AutoModelForCTC, Wav2Vec2Processor
    processor = Wav2Vec2Processor.from_pretrained(model_id)
    model = AutoModelForCTC.from_pretrained(model_id).eval()
    vocab = processor.tokenizer.get_vocab()
    blank, space = processor.tokenizer.pad_token_id, vocab.get("|")
    known = {ch: vocab.get(ch, vocab.get(ch.upper())) for ch in {ch for l in lines for ch in l.text.lower()} if ch.isalnum() or ch == "'"}
    out = [None] * len(lines)
    for start, end, members in windows(sections, lines, len(x) / RATE):
        part = x[int(start * RATE):int(end * RATE)]
        chunk, edge, scores = 30 * RATE, 2 * RATE, []
        for a in range(0, len(part), chunk):
            left, right = max(0, a - edge), min(len(part), a + chunk + edge)
            piece = np.pad(part[left:right], (0, max(0, RATE - (right - left))))
            values = processor(piece, sampling_rate=RATE, return_tensors="pt").input_values
            with torch.inference_mode():
                e = torch.log_softmax(model(values).logits[0], -1)
            step = len(piece) / len(e)
            scores.append(e[round((a - left) / step):round((min(a + chunk, len(part)) - left) / step)])
        e = torch.cat(scores)
        ids, owner = [], []
        for i in members:
            for word in lines[i].text.lower().split():
                word_ids = [known[ch] for ch in word if known.get(ch) is not None]
                ids += word_ids
                owner += [i] * len(word_ids)
                if word_ids and space is not None:
                    ids.append(space)
                    owner.append(None)
        if not ids:
            continue
        if len(ids) * 1.2 > len(e):
            mv.die(f"the section at {mv.stamp(start)}-{mv.stamp(end)} is too short for its {len(members)} lines. Fix its time in lyrics.txt")
        path, score = torchaudio.functional.forced_align(e[None], torch.tensor([ids]), blank=blank)
        spans = torchaudio.functional.merge_tokens(path[0], score[0].exp(), blank=blank)
        step = len(part) / RATE / len(e)
        for i in members:
            mine = [s for s, o in zip(spans, owner) if o == i]
            if mine:
                first, sure = mine[0].start * step, sum(s.score for s in mine) / len(mine)
                if len(mine) > 1 and mine[1].start * step - first > 0.5 and mine[0].score < 0.3:
                    first, sure = mine[1].start * step - 0.1, 0
                out[i] = (start + first, start + mine[-1].end * step, sure)
    return out


def with_whisper(language, x, sections, lines):
    import stable_whisper
    model = stable_whisper.load_model("large-v3-turbo")
    out = [None] * len(lines)
    for start, end, members in windows(sections, lines, len(x) / RATE):
        part = x[int(start * RATE):int(end * RATE)]
        made = model.align(part, "\n".join(lines[i].text for i in members), language=language, original_split=True, verbose=None)
        if made is None or len(made.segments) != len(members):
            mv.die(f"Whisper lost lines in the section at {mv.stamp(start)}. Check its time in lyrics.txt, or pin its lines with @time")
        for i, s in zip(members, made.segments):
            out[i] = (start + s.start, start + s.end, sum(w.probability for w in s.words) / len(s.words))
    return out


def last_sound(x, start, limit):
    h = RATE // 50
    part = x[int(start * RATE):int(limit * RATE)]
    n = len(part) // h
    if not n:
        return limit
    loud = np.flatnonzero(np.sqrt((part[:n * h].reshape(n, h) ** 2).mean(1)) > 0.02)
    return start + (loud[-1] + 1) / 50 if len(loud) else limit


def before_pause(voiced, start, end):
    for (_, stop), (again, _) in zip(voiced, voiced[1:]):
        if start < stop < end and end - again < 0.5:
            return stop
    return end


def finish(c, lines, found, x, doubt):
    length = mv.duration(c["song"])
    voiced = voice.stretches(x) if x is not None else []
    lost = [l.text for l, f in zip(lines, found) if f is None and l.pin is None]
    if lost:
        mv.die("no time found for these lines. Put @time in front of each in lyrics.txt:\n  " + "\n  ".join(lost))
    starts = [l.pin if l.pin is not None else f[0] for l, f in zip(lines, found)]
    out, doubtful = [], []
    for i, (l, f) in enumerate(zip(lines, found)):
        later = [s for s in starts[i + 1:] if s > starts[i]]
        room = min([length, *later])
        end = f[1] if f and f[1] > starts[i] else last_sound(x, starts[i], room) if x is not None else min(room, starts[i] + 5)
        end = before_pause(voiced, starts[i], end)
        nearest = next((j for j in range(i + 1, len(lines)) if starts[j] > starts[i]), None)
        same = nearest is not None and (lines[nearest].singers == l.singers or f is None or end - starts[nearest] < 0.3)
        end = max(end, min(end + 0.4, room - 0.08))
        if same:
            end = min(end, starts[nearest] - 0.08)
        if l.pin_end is not None:
            end = l.pin_end
        start = max(0, starts[i] - (0 if l.pin is not None else 0.05))
        end = min(length, max(end, start + 0.2))
        out.append({"id": i, "text": l.text, "singers": l.singers, "start": round(start, 3), "end": round(end, 3)})
        if l.pin is None and (f[2] < doubt or end - start < 0.5 or (i and starts[i] < starts[i - 1])):
            doubtful.append(i)
    mv.write_json("lyrics.json", {"song": mv.fingerprint(Path(c["song"])), "lyrics": mv.fingerprint(Path("lyrics.txt")), "lines": out})
    clock = lambda t: "%02d:%02d:%02d,%03d" % (t // 3600, t // 60 % 60, t % 60, round(t * 1000) % 1000)
    blocks = [f"{n}\n{clock(a)} --> {clock(b)}\n" + "\n".join(l["text"] for l in active) + "\n"
              for n, (a, b, active) in enumerate(mv.screens(out), 1)]
    Path("lyrics.srt").write_text("\n".join(blocks), "utf-8")
    for l in out:
        print(f"{'?' if l['id'] in doubtful else ' '} {mv.stamp(l['start']):>7} - {mv.stamp(l['end']):>7}  {l['singers'] or '-':3} {l['text']}")
    print(f"wrote lyrics.json and lyrics.srt. {len(doubtful)} doubtful lines are marked with ?")


if __name__ == "__main__":
    p = argparse.ArgumentParser(prog="run align", description="Find when every line is sung.")
    p.add_argument("--suno", metavar="FILE", help="a saved reply of Suno's audio-lyrics-alignment")
    p.add_argument("--whisper", action="store_true", help="use Whisper even if there is a better model for the language")
    p.add_argument("--hear", action="store_true", help="only write down what Whisper hears, to find the section times")
    a = p.parse_args()
    c = mv.config()
    if c["instrumental"]:
        mv.die("this song is instrumental, there is nothing to time")
    language = c["language"].split("-")[0].lower()
    if a.hear:
        import stable_whisper
        for s in stable_whisper.load_model("large-v3-turbo").transcribe(voice.vocals(c), language=language, verbose=None).segments:
            print(f"{mv.stamp(s.start):>7} - {mv.stamp(s.end):>7}  {s.text.strip()}")
        raise SystemExit
    sections, lines = mv.lyrics(c)
    if a.suno:
        x = voice.vocals(c) if Path("audio/vocals.json").exists() else None
        finish(c, lines, from_suno(a.suno, lines), x, 0.8)
    elif all(l.pin is not None for l in lines):
        finish(c, lines, [None] * len(lines), voice.vocals(c), 0)
    else:
        check_windows(sections, lines)
        x = voice.vocals(c)
        model = c.get("align_model") or (XLSR + MODELS[language] if language in MODELS else None)
        if model and not a.whisper:
            finish(c, lines, with_ctc(model, x, sections, lines), x, 0.3)
        else:
            finish(c, lines, with_whisper(language, x, sections, lines), x, 0.5)
