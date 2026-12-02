# Preposiciones B1–B2

A practice app for Spanish prepositions, based on https://espanol.lingolia.com/es/gramatica/preposiciones.

## Run

```sh
python3 -m http.server 8000
```

Then open http://localhost:8000. A server is needed because browsers block `fetch` on `file://`.

## Use

- Each topic starts with a summary of the rules (collapsed once you have opened it), followed by 50 sentences.
- Type the preposition, then press **Tab** or **Enter**. A correct answer turns green as soon as you type it. A wrong answer turns red when you leave the field. A missing accent is marked separately.
- **Shift+Enter** or the **Mostrar** button shows the answer.
- **Solo fallos** shows only the sentences you got wrong at least once. With it checked, **Reiniciar** clears only those sentences, so you can redo them.
- Progress is saved in your browser's localStorage.

## Data

The exercises are plain JSON in `data/`, one file per topic. The display order is in `data/categories.json`, and the format is described in `data/SCHEMA.md`. Run `python3 validate.py` after editing them.
