#!/usr/bin/env python3
"""Check every data/<id>.json listed in data/categories.json against data/SCHEMA.md."""
import json
import re
import sys
from pathlib import Path

root = Path(__file__).parent / "data"
errors = []
total = 0

for cid in json.loads((root / "categories.json").read_text()):
    path = root / f"{cid}.json"
    try:
        d = json.loads(path.read_text())
    except Exception as e:
        errors.append(f"{path.name}: {e}")
        continue
    if d.get("id") != cid:
        errors.append(f"{path.name}: id is {d.get('id')!r}")
    for key in ("title", "rules", "exercises"):
        if not d.get(key):
            errors.append(f"{path.name}: missing {key}")
    seen = set()
    for i, x in enumerate(d.get("exercises", []), 1):
        where = f"{path.name} #{i} ({x.get('id')})"
        if x.get("id") != f"{cid}-{i:03d}":
            errors.append(f"{where}: expected id {cid}-{i:03d}")
        if x.get("sentence", "").count("___") != 1:
            errors.append(f"{where}: sentence must have exactly one ___")
        ans = x.get("answers")
        if not ans or not all(isinstance(a, str) and a == a.strip().lower() and a for a in ans):
            errors.append(f"{where}: answers must be non-empty lowercase strings")
        if re.search(r"_{4,}", x.get("sentence", "")):
            errors.append(f"{where}: too many underscores")
        s = x.get("sentence")
        if s in seen:
            errors.append(f"{where}: duplicate sentence")
        seen.add(s)
    for i, x in enumerate(d.get("translations", []), 1):
        where = f"{path.name} t#{i} ({x.get('id')})"
        if x.get("id") != f"{cid}-t{i:03d}":
            errors.append(f"{where}: expected id {cid}-t{i:03d}")
        if not x.get("en"):
            errors.append(f"{where}: missing en")
        ans = x.get("answers")
        if not ans or not all(isinstance(a, str) and a == a.strip().lower() and a for a in ans):
            errors.append(f"{where}: answers must be non-empty lowercase strings")
        for h in x.get("hints", []):
            if h.get("word") not in x.get("en", ""):
                errors.append(f"{where}: hint word {h.get('word')!r} not in sentence")
        prep = x.get("prep") or []
        if prep and not any(f" {p} " in f" {a} " for a in ans or [] for p in prep):
            errors.append(f"{where}: no answer contains any of {prep}")
    n = len(d.get("exercises", []))
    t = len(d.get("translations", []))
    total += n + t
    print(f"{cid:24} {n:3} exercises, {t:3} translations, {len(d.get('rules', []))} rule sections")

print(f"{'total':24} {total:3} items")
for e in errors:
    print("ERROR", e)
sys.exit(1 if errors else 0)
