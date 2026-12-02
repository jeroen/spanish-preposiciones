# Preposiciones B1–B2

A practice app for Spanish prepositions, based on https://espanol.lingolia.com/es/gramatica/preposiciones.

## Run

```sh
python3 -m http.server 8000
```

Then open http://localhost:8000. The live version is at https://jeroen.github.io/spanish-preposiciones/. A server is needed because browsers block `fetch` on `file://`.

## Use

- Each topic has three steps:
  - **Estudiar**: a narrated video (where available) that shows and pronounces each combination and its example, plus the full rules.
  - **Completar** (easier): 50 sentences with a gap for the preposition.
  - **Traducir** (harder): 30–50 short English sentences to translate into Spanish. Hover over an underlined word to see its Spanish (for verbs: the infinitive without the preposition), or press **Alt+H** to show all hints for the current sentence. Several translations are accepted, and a leading subject pronoun is optional. When an answer is wrong, the app tells you whether the preposition looks right. If your translation is correct but not in the list, press **Es correcta**.
- Type the preposition, then press **Tab** or **Enter**. A correct answer turns green as soon as you type it. A wrong answer turns red when you leave the field. A missing accent is marked separately.
- **Shift+Enter** or the **Mostrar** button shows the answer.
- **Solo fallos** shows only the sentences you got wrong at least once. With it checked, **Reiniciar** clears only those sentences, so you can redo them.
- Progress is saved in your browser's localStorage.

## Data

The exercises are plain JSON in `data/`, one file per topic. The display order is in `data/categories.json`, and the format is described in `data/SCHEMA.md`. Run `python3 validate.py` after editing them.

## Videos

`python3 tools/make_video.py <topic-id>` renders the study video for a topic from its `rules`. It uses the macOS voice Mónica for speech, headless Google Chrome to draw the slides, and ffmpeg to combine them. It writes `video/<id>.mp4`, a `.vtt` transcript and a poster image, and adds a `video` key to the topic's JSON file.
