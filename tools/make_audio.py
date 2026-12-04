#!/usr/bin/env python3
"""Record every completar and traducir sentence as an mp3, each with a random voice.

    python3 tools/make_audio.py            # all categories
    python3 tools/make_audio.py verbos-1   # one category

Speech comes from https://aura.ropensci.org/api/tts (Deepgram Aura-2 es). Writes
audio/<category>/<exercise-id>.mp3 plus audio/<category>/index.json, which maps each id to
the spoken text and speaker. Sentences whose text is unchanged are not requested again, so
the script can be rerun after editing data or after hitting the API's daily limit (HTTP 429).
"""
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
TTS = "https://aura.ropensci.org/api/tts"
SPEAKERS = ["aquila", "alvaro", "carina", "celeste", "diana", "estrella", "javier", "nestor", "selena", "sirio"]


class DailyLimit(Exception):
    pass


def spanish_text(x):
    if "sentence" in x:
        return x["sentence"].replace("___", x["answers"][0])
    # Translation answers are stored lowercase without punctuation; restore it from the English.
    a, end = x["answers"][0], x["en"].strip()[-1]
    t = a[0].upper() + a[1:]
    return "¿" + t + "?" if end == "?" else "¡" + t + "!" if end == "!" else t + "."


def record(text, speaker, path):
    body = json.dumps({"text": text, "speaker": speaker, "format": "mp3"}).encode()
    req = Request(TTS, body, {"content-type": "application/json"})
    try:
        with urlopen(req, timeout=60) as r:
            path.write_bytes(r.read())
    except HTTPError as e:
        if e.code == 429:
            raise DailyLimit() from e
        raise RuntimeError(f"{path.name}: HTTP {e.code} {e.read().decode(errors='replace')}") from e


def make(cat):
    data = json.loads((ROOT / "data" / f"{cat}.json").read_text())
    out = ROOT / "audio" / cat
    out.mkdir(parents=True, exist_ok=True)
    index_path = out / "index.json"
    old = json.loads(index_path.read_text()) if index_path.exists() else {}
    index, todo = {}, []
    for x in data["exercises"] + data.get("translations", []):
        text, prev = spanish_text(x), old.get(x["id"])
        path = out / f"{x['id']}.mp3"
        if prev and prev["text"] == text and path.exists():
            index[x["id"]] = prev
        else:
            todo.append((x["id"], text, random.choice(SPEAKERS), path))

    def one(job):
        id, text, speaker, path = job
        record(text, speaker, path)
        return id, {"text": text, "speaker": speaker}

    limited, done = False, 0
    with ThreadPoolExecutor(4) as pool:
        for fut in [pool.submit(one, j) for j in todo]:
            try:
                id, entry = fut.result()
                index[id] = entry
                done += 1
            except DailyLimit:
                limited = True
    for f in out.glob("*.mp3"):
        if f.stem not in index:
            f.unlink()
    index_path.write_text(json.dumps(dict(sorted(index.items())), ensure_ascii=False, indent=2) + "\n")
    print(f"{cat}: {done} of {len(todo)} new recordings, {len(index)} in total")
    return limited


def main():
    cats = sys.argv[1:] or json.loads((ROOT / "data" / "categories.json").read_text())
    for cat in cats:
        if make(cat):
            sys.exit("Daily TTS limit reached; rerun tomorrow to record the rest.")


if __name__ == "__main__":
    main()
