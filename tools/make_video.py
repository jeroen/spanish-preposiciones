#!/usr/bin/env python3
"""Render a narrated study video from a category's rules.

    python3 tools/make_video.py verbos-1
    VOICE=Mónica python3 tools/make_video.py verbos-1   # offline, with the macOS voice

For every rule item the video first shows and speaks the combination, verb and preposition
as two separate words ("acordarse. de."), then adds and speaks the example sentence. Speech comes from Google Cloud Text-to-Speech
(voice es-ES-Chirp3-HD-Laomedeia, token from `gcloud auth print-access-token`, project from
GOOGLE_CLOUD_PROJECT) or, for a voice name without a language prefix, from macOS `say`.
Generated speech is cached in .tts-cache/, so re-rendering only requests new lines.
Also needs ffmpeg and Google Chrome (used headless to draw the slides). Writes
video/<id>.mp4, a .vtt transcript and a poster image, and sets the "video" key in data/<id>.json.
"""
import base64
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
VOICE = os.environ.get("VOICE", "es-ES-Chirp3-HD-Laomedeia")
GOOGLE = re.match(r"^[a-z]{2}-[A-Z]{2}-", VOICE) is not None  # Google names look like es-ES-…
PROJECT = os.environ.get("GOOGLE_CLOUD_PROJECT", "ladron-de-la-mancha")
# Slightly slower than normal for learners: a factor for Google, words per minute for `say`.
RATE = os.environ.get("RATE", "0.9" if GOOGLE else "150")
CACHE = ROOT / ".tts-cache"
WORD_GAP, COMBO_GAP = 0.3, 0.8  # seconds between verb and preposition, and between combinations
# Removes the silence the voice adds before and after a word, so the gaps above are exact.
TRIM = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
        "silenceremove=start_periods=1:start_threshold=-45dB,areverse")
W, H = 1280, 720
PREPS = {"a", "al", "de", "del", "en", "con", "por", "para", "sobre", "entre", "hacia", "hasta",
         "desde", "sin", "según", "tras", "contra", "ante", "bajo"}

CSS = """
body { margin: 0; width: 1280px; height: 720px; box-sizing: border-box; padding: 56px 96px;
       display: flex; flex-direction: column; background: #fafaf9; color: #1c1917;
       font-family: -apple-system, "Helvetica Neue", Helvetica, sans-serif; }
.top { display: flex; justify-content: space-between; color: #78716c; font-size: 24px; }
.main { flex: 1; display: flex; flex-direction: column; justify-content: center; gap: 28px; }
.head { font-size: 72px; font-weight: 650; line-height: 1.15; letter-spacing: -0.01em; }
.head.m { font-size: 56px; } .head.s { font-size: 44px; }
.p, .ex b { color: #1d4ed8; }
.head b { font-weight: inherit; }
.meaning { font-size: 32px; color: #57534e; }
.ex { font-size: 42px; line-height: 1.35; border-left: 6px solid #1d4ed8; padding-left: 28px; }
.ex + .ex { margin-top: -8px; }
.hidden { visibility: hidden; }
.title { font-size: 76px; font-weight: 700; line-height: 1.1; }
.sub { font-size: 32px; color: #57534e; line-height: 1.4; max-width: 1000px; }
.kicker { font-size: 26px; color: #1d4ed8; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; }
.foot { color: #a8a29e; font-size: 20px; }
"""


def plain(s):
    return re.sub(r"\*+", "", s)


def spoken(s):
    """Text for the voice: no markup, slashes and parentheses become pauses, + and = are read out."""
    s = re.sub(r"\(=[^)]*\)", "", plain(s))  # glosses like "(= sobre)" are only shown, not read
    s = s.replace("/", ",").replace(" = ", ", ").replace("+", " más ")
    s = re.sub(r"[()]", ",", s)
    s = re.sub(r"\s*,[\s,]*", ", ", s)
    return re.sub(r"\s+", " ", s).strip(" ,")


def spoken_parts(head):
    """What to say for a headline, as (text, gap after) pairs.

    A verb + preposition headline is read as separate words ("quedarse." "en."), which sounds
    clearer than a two-word mini-sentence; so are adjectives and nouns ("harto." "de.").
    Prepositional phrases ("a causa de") and any other headline are read as one line.
    """
    combos = re.findall(r"\*\*(.+?)\*\*", head)
    if not head.startswith("**") or not all(re.fullmatch(r"[a-záéíóúüñ() ]+", c) for c in combos):
        return [(spoken(head), 0)]
    parts = []
    for combo in combos:
        words = re.sub(r"\((\w+)\)", r"\1", combo).split()  # echar(se) → echarse
        n = len(words)
        while n > 0 and words[n - 1] in PREPS and words[0] not in PREPS:
            n -= 1
        for chunk in (" ".join(words[:n]), " ".join(words[n:])):
            if chunk:
                parts.append([chunk + ".", WORD_GAP])
        parts[-1][1] = COMBO_GAP
    parts[-1][1] = 0
    return [tuple(p) for p in parts]


def inline(s):
    """HTML for on-screen text: **x** → <b>x</b>, *x* → <i>x</i>."""
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return re.sub(r"\*(.+?)\*", r"<i>\1</i>", s)


def headline(s):
    """Like inline(), and the prepositions inside bold parts are coloured."""
    def mark(m):
        # Whole words only, so "a/de," colours both prepositions but "alguien" stays black.
        return "<b>" + re.sub(r"\b\w+\b", lambda w: f'<span class="p">{w[0]}</span>' if w[0] in PREPS else w[0],
                              m.group(1)) + "</b>"
    return re.sub(r"<b>(.+?)</b>", mark, inline(s))


def page(body, top=("", "")):
    return f"""<!doctype html><meta charset="utf-8"><style>{CSS}</style>
<div class="top"><span>{html.escape(top[0])}</span><span>{html.escape(top[1])}</span></div>
<div class="main">{body}</div><div class="foot">Preposiciones B1–B2</div>"""


def build_segments(c):
    """List of slides: each has the slide HTML, what to say, and the pause after it (seconds)."""
    segs = [dict(html=page(f'<div class="kicker">Estudiar</div><div class="title">{html.escape(c["title"])}</div>'
                           f'<div class="sub">{html.escape(c.get("description", ""))}</div>'),
                 say=f'{c["title"]}. {c.get("description", "")}', pause=1.2)]
    sections = c.get("rules", [])
    for si, sec in enumerate(sections, 1):
        top = (sec["title"], f"{si} / {len(sections)}")
        intro = sec.get("intro", "")
        segs.append(dict(html=page(f'<div class="title">{inline(sec["title"])}</div>'
                                   + (f'<div class="sub">{inline(intro)}</div>' if intro else ""), top),
                         say=spoken(sec["title"] + ". " + intro), pause=1.0))
        for it in sec.get("items", []):
            rule = it["rule"]
            head, _, meaning = rule.partition(": ") if ": " in rule else (rule, "", "")
            size = "s" if len(plain(head)) > 60 else "m" if len(plain(head)) > 30 else ""
            examples = it.get("examples", [])
            def slide(show_ex):
                exs = "".join(f'<div class="ex{"" if show_ex else " hidden"}">{inline(e)}</div>' for e in examples)
                return page(f'<div class="head {size}">{headline(head)}</div>'
                            + (f'<div class="meaning">{inline(meaning)}</div>' if meaning else "") + exs, top)
            segs.append(dict(html=slide(False), say=spoken_parts(head), pause=0.7))
            if examples:
                segs.append(dict(html=slide(True), say=" ".join(spoken(e) for e in examples), pause=1.4))
    segs.append(dict(html=page('<div class="kicker">Siguiente paso</div><div class="title">Ahora, a practicar.</div>'
                               '<div class="sub">Completa las frases y después traduce.</div>'),
                     say="Ahora, a practicar.", pause=1.5))
    return segs


def max_volume(path):
    err = subprocess.run(["ffmpeg", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(re.search(r"max_volume: (-?[\d.]+) dB", err).group(1))


def tts(text, out, token):
    """Write speech for text to out (WAV for Google, AIFF for `say`), reusing cached audio.

    Google sometimes returns near-silence for a one-word input such as "de." or "que.". A
    repeated request often succeeds, and dropping the final period almost always does, so
    silent results are retried, alternating with the period-less spelling.
    """
    key = hashlib.sha1(f"{VOICE}|{RATE}|{text}".encode()).hexdigest()
    cached = CACHE / f"{key}{out.suffix}"
    CACHE.mkdir(exist_ok=True)
    for attempt in range(8):
        if cached.exists() and max_volume(cached) > -25:
            shutil.copy(cached, out)
            return
        if GOOGLE:
            body = {"input": {"text": text if attempt % 2 == 0 else text.rstrip(".")}, "voice": {"languageCode": VOICE[:5], "name": VOICE},
                    "audioConfig": {"audioEncoding": "LINEAR16", "speakingRate": float(RATE)}}
            req = Request("https://texttospeech.googleapis.com/v1/text:synthesize", data=json.dumps(body).encode(),
                          headers={"Authorization": f"Bearer {token}", "x-goog-user-project": PROJECT,
                                   "Content-Type": "application/json"})
            with urlopen(req) as resp:
                cached.write_bytes(base64.b64decode(json.load(resp)["audioContent"]))
        else:
            run("say", "-v", VOICE, "-r", RATE, "-o", str(cached), text)
    raise RuntimeError(f"Speech for {text!r} stays silent after several attempts")


def run(*cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         check=True, capture_output=True, text=True).stdout
    return float(out)


def vtt_time(t):
    return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{t % 60:06.3f}"


def main(cid):
    data_path = ROOT / "data" / f"{cid}.json"
    c = json.loads(data_path.read_text())
    segs = build_segments(c)
    out_dir = ROOT / "video"
    out_dir.mkdir(exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=f"video-{cid}-"))
    lead = 0.25  # silence before each line
    token = subprocess.run(["gcloud", "auth", "print-access-token"], check=True, capture_output=True,
                           text=True).stdout.strip() if GOOGLE else None
    ext = ".wav" if GOOGLE else ".aiff"

    def render(i):
        s = segs[i]
        (tmp / f"{i:03d}.html").write_text(s["html"])
        run(CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={W},{H}",
            f"--screenshot={tmp / f'{i:03d}.png'}", (tmp / f"{i:03d}.html").as_uri())
        # Each part is synthesized on its own and joined with its gap; a single part is used as is.
        parts = s["say"] if isinstance(s["say"], list) else [(s["say"], 0)]
        # Subtitle text: "aprender a / enseñar a" rather than the dotted words sent to the voice.
        s["text"] = "".join(text.rstrip(".") if len(parts) > 1 else text for text, _ in parts[:1]) + "".join(
            (" / " if prev_gap == COMBO_GAP else " ") + text.rstrip(".")
            for (_, prev_gap), (text, _) in zip(parts, parts[1:]))
        inputs, chain = [], ""
        for j, (text, gap) in enumerate(parts):
            raw = tmp / f"{i:03d}-{j}{ext}"
            tts(text, raw, token)
            inputs += ["-i", str(raw)]
            trim = TRIM + "," if len(parts) > 1 else ""
            chain += f"[{j}:a]{trim}aresample=24000,aformat=channel_layouts=mono,apad=pad_dur={gap}[p{j}];"
        speech = tmp / f"{i:03d}.wav"
        run("ffmpeg", "-y", *inputs, "-filter_complex",
            chain + "".join(f"[p{j}]" for j in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1[a]",
            "-map", "[a]", str(speech))
        s["speech"] = duration(speech)
        s["dur"] = lead + s["speech"] + s["pause"]
        run("ffmpeg", "-y", "-loop", "1", "-framerate", "25", "-i", str(tmp / f"{i:03d}.png"),
            "-i", str(speech),
            "-filter_complex", f"[1:a]adelay={int(lead * 1000)}:all=1,apad[a]", "-map", "0:v", "-map", "[a]",
            "-t", f"{s['dur']:.3f}", "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "96k", "-ar", "44100", "-ac", "1", str(tmp / f"{i:03d}.mp4"))
        print(f"  {i + 1}/{len(segs)}", end="\r", flush=True)

    print(f"{cid}: {len(segs)} slides, voice {VOICE}")
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(render, range(len(segs))))

    (tmp / "list.txt").write_text("".join(f"file '{tmp / f'{i:03d}.mp4'}'\n" for i in range(len(segs))))
    mp4 = out_dir / f"{cid}.mp4"
    run("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"), "-c", "copy",
        "-movflags", "+faststart", str(mp4))

    # Transcript as WebVTT, so the page can offer subtitles.
    t, cues = 0.0, []
    for s in segs:
        cues.append(f"{vtt_time(t + lead)} --> {vtt_time(t + lead + s['speech'])}\n{s['text']}\n")
        t += s["dur"]
    (out_dir / f"{cid}.vtt").write_text("WEBVTT\n\n" + "\n".join(cues))
    shutil.copy(tmp / "000.png", out_dir / f"{cid}-poster.png")

    c["video"] = {"src": f"video/{cid}.mp4", "captions": f"video/{cid}.vtt", "poster": f"video/{cid}-poster.png"}
    data_path.write_text(json.dumps(c, ensure_ascii=False, indent=2) + "\n")
    shutil.rmtree(tmp)
    print(f"\n{mp4.relative_to(ROOT)}: {t / 60:.1f} min, {mp4.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    for cid in sys.argv[1:] or sys.exit(__doc__):
        main(cid)
