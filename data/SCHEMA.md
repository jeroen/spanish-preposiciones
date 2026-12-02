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
