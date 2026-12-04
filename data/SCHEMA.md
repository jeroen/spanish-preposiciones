# Exercise data format

One JSON file per category in `data/<id>.json` (UTF-8, 2-space indent). `data/categories.json` lists the files in display order.

```json
{
  "id": "lugar",
  "title": "Preposiciones de lugar",
  "description": "One sentence on what the category covers.",
  "source": "https://espanol.lingolia.com/es/gramatica/preposiciones#a-las-preposiciones-de-lugar",
  "rules": [
    {
      "title": "Origen: de / desde",
      "intro": "Optional short paragraph.",
      "items": [
        { "rule": "**de**: procedencia, origen", "examples": ["Mi familia es **de** Galicia."] }
      ]
    }
  ],
  "exercises": [
    {
      "id": "lugar-001",
      "sentence": "Mi familia paterna es ___ Galicia, pero yo me crié en Madrid.",
      "answers": ["de"],
      "explanation": "de = origen",
      "verb": "optional: the fixed combination being practised, e.g. \"acordarse de\""
    }
  ]
}
```

Rules:
- `sentence` contains exactly one blank, written `___` (three underscores). The blank only ever replaces a preposition, a contraction (al, del) or a prepositional phrase (a pesar de, desde hace). Never the verb or any other word.
- `answers` lists every acceptable answer in lowercase, canonical one first. If a contraction is required, the answer is the contraction ("al", "del"), not "a"/"de".
- `explanation` is short (under 15 words), in Spanish, and names the rule.
- `verb` is set only for verb/adjective/noun + preposition combinations; it gives the infinitive form of the whole combination ("arrepentirse de").
- In `rules`, `**text**` marks bold. No other markup.
- Exercise ids are `<category-id>-NNN`, zero-padded, consecutive.

## Translation exercises

Each category file also has a `translations` array: short English sentences to translate into Spanish.

```json
"translations": [
  {
    "id": "verbos-1-t001",
    "en": "She trusted him.",
    "answers": ["confiaba en él", "confió en él", "ha confiado en él"],
    "prep": ["en"],
    "hints": [{ "word": "trusted", "es": "confiar" }],
    "focus": "confiar en"
  }
]
```

Rules:
- `en` is a short, natural English sentence (3–10 words), a bit simpler than the gap-fill sentences.
- `answers` lists every reasonable Spanish translation: lowercase, no final punctuation, no ¿¡, and with no leading subject pronoun (the app ignores a leading yo/tú/él/ella/usted/nosotros/… on both sides). Cover the real ambiguities: past tense (indefinido / imperfecto / perfecto where natural), "you" as tú / usted / vosotros / ustedes, clitic placement (te voy a llamar / voy a llamarte), and common synonyms. The canonical answer comes first.
- `prep` lists the preposition(s) the answer must contain (lowercase; include contractions such as "al" if those are what appears). The app uses it to say "check the preposition" when an answer is wrong.
- `hints` gives glosses shown when hovering an English word. `word` must occur literally (case-sensitive) in `en`. For the key verb, `es` is the Spanish infinitive WITHOUT its preposition ("confiar", not "confiar en"), so the learner still has to produce the preposition. Other hints may gloss harder vocabulary (nouns with article: "la huelga").
- `focus` names the combination or rule being practised, shown after answering.
- Ids are `<category-id>-tNNN`, zero-padded, consecutive.

## Video

`"video": {"src": "video/<id>.mp4", "captions": "video/<id>.vtt", "poster": "video/<id>-poster.png"}` is optional. It is written by `tools/make_video.py`, and the study step shows the video when the key is present.

## Audio

`tools/make_audio.py` records every exercise and translation as `audio/<id>/<exercise-id>.mp3`, each with a random voice, and writes `audio/<id>/index.json` mapping exercise ids to the spoken text and speaker. Rerun it after editing sentences; only changed ones are recorded again. The app hides the listen button for sentences without a recording.
