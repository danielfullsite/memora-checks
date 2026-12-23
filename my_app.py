"""Keyword search over the start of each document."""

import re
from pathlib import Path

WORDS_INDEXED = 40
STOP = set("a an and are can do every from has have how i is of on or the to what when you".split())


def words(text):
    return [w.rstrip("s") for w in re.findall(r"[a-z]+", text.lower()) if w not in STOP]


INDEX = {
    path.name: set(words(" ".join(path.read_text().split()[:WORDS_INDEXED])))
    for path in sorted(Path(__file__).with_name("docs").glob("*.md"))
}


def search(question, limit):
    asked = set(words(question))
    score = {name: len(asked & indexed) / len(asked) for name, indexed in INDEX.items()}
    ranked = sorted(score, key=score.get, reverse=True)
    return [{"source": name} for name in ranked if score[name] > 0.5][:limit]
