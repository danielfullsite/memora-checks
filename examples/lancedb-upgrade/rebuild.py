"""Rebuild the GitHub table, charts and interactive demo from the two public runs."""
import argparse
import html
import json
from pathlib import Path
import re
import zipfile

HERE = Path(__file__).resolve().parent


def read_run(filename):
    run = {}
    for i, line in enumerate((HERE / filename).read_text(encoding="utf-8").splitlines(), 1):
        record = json.loads(line)
        question = record["id"]
        sources, hits = record["relevant"], record["retrieved"]
        if (not isinstance(question, str) or not question or question in run
                or not isinstance(sources, list) or len(sources) != 1
                or not isinstance(hits, list) or len(hits) != 10
                or not all(isinstance(s, str) and s for s in sources + hits)
                or len(set(hits)) != len(hits)):
            raise ValueError(f"{filename}:{i} needs a unique question, one expected source and ten distinct hits")
        source = sources[0]
        run[question] = (source, hits.index(source) + 1 if source in hits else 0)
    return run


def paired_rows():
    before, after = read_run("before.jsonl"), read_run("after.jsonl")
    if before.keys() != after.keys() or len(before) != 300:
        raise ValueError("Both runs must cover the same 300 questions")
    rows = []
    for question, (source, old) in before.items():
        target, new = after[question]
        if target != source:
            raise ValueError(f"Expected source changed for {question!r}")
        rows.append((question, source, old, new))
    return rows


def cell(text):
    return html.escape(" ".join(text.split()), quote=False).replace("|", "&#124;").replace("`", "&#96;")


def report(rows):
    def hits(k, column):
        return {row[0] for row in rows if 0 < row[column] <= k}

    def loss_table(lost):
        header = "| Question and expected paragraph | Before | After |\n| --- | ---: | ---: |"
        return header + "\n" + "\n".join(
            f"| {cell(q)}<br><code>{cell(src)}</code> | {a} | {b or '>10'} |"
            for q, src, a, b in rows if q in lost
        )

    old, new = hits(5, 2), hits(5, 3)
    lost = old - new
    recovered = len(lost & hits(10, 3))
    scores, panels = [], []
    for k in (1, 3, 5, 10):
        before, after = hits(k, 2), hits(k, 3)
        dropped = before - after
        scores.append(f"| {k} | {len(before)} | {len(after)} | {len(dropped)} | {len(after - before)} |")
        if k != 5:
            panels.append(
                f"<details>\n<summary>Top {k} · {len(dropped)} losses</summary>\n\n"
                f"{loss_table(dropped)}\n\n</details>"
            )
    table = "\n".join(scores)
    panels_text = "\n\n".join(panels)
    return f"""# {len(lost)} questions lost their source in the top five

**LanceDB 0.17.0 → 0.42.1** · Full-text search · 300 English questions · 2,067 paragraphs

The number of questions with the expected paragraph in the top five rose from **{len(old)} to {len(new)}**. That gain hides two shifts. **{len(new - old)}** questions gained a source and **{len(lost)}** lost one. Here is where each missing paragraph ranked. The question text matches the original dataset, including spelling.

{loss_table(lost)}

**{recovered} of these {len(lost)}** still have their source in the top ten. **>10** means the source was absent from the ten saved results. Its exact rank is unknown.

## How many passages reach your model?

| Results per query | Before | After | Lost | Gained |
| ---: | ---: | ---: | ---: | ---: |
{table}

Choose the cutoff your app uses to see which questions lost their source. A lost source warrants review. The experiment did not measure whether the model answered correctly.

{panels_text}

## Reproduce the comparison

From [this directory](./), run the command below. Exit code 1 is expected when a question regresses. Change `--k` to check another cutoff.

```sh
uvx memora-checks@0.1.13 before.jsonl after.jsonl --k 5
```

To verify the table, charts and [interactive demo](README.md#explore-the-300-questions) against the saved ranks, run `python3 rebuild.py --check`. Omit `--check` to regenerate them.

[What changed in the index](README.md) · [Six-library study](../../reports/2026-12-two-year-upgrade/)

Ranks derived from the first saved [before](before.jsonl) and [after](after.jsonl) runs. Questions and paragraph names from [SQuAD 1.1](https://github.com/rajpurkar/SQuAD-explorer) by Rajpurkar et al. Adapted data licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
"""


def preview(rows, narrow):
    """Use the same question order and top-five cutoff as the interactive view."""
    width, height = (440, 466) if narrow else (880, 308)
    left, top = (36, 189) if narrow else (480, 32)
    palette = {"lost": "#ff829f", "gained": "#62e5bf", "lower": "#fbc17c", "same": "#403c56"}
    marks = {key: [] for key in palette}
    old = new = 0
    for pos, (_, _, x, y) in enumerate(rows):
        a, b = 0 < x <= 5, 0 < y <= 5
        old += a
        new += b
        group = ("lost" if a and not b else "gained" if b and not a
                 else "lower" if a and b and x < y else "same")
        col, row = pos % 25, pos // 25
        point = f"M{left + 15*col} {top + 15*row}"
        glyph = "m5 -1l6 6-6 6-6-6z" if group == "lost" else "h10v10h-10z"
        marks[group].append(point + glyph)

    elements = []
    for group, paths in marks.items():
        elements.append(f'<path fill="{palette[group]}" d="{"".join(paths)}"/>')
    for index, (group, word) in enumerate((("lost", "lost"), ("gained", "gained"), ("lower", "lower"))):
        x, y = (36 + index*122, 427) if narrow else (480 + index*122, 265)
        elements.append(f'<text x="{x}" y="{y}" fill="{palette[group]}" font-size="21" font-weight="600">'
                        f'{len(marks[group])} {word}</text>')

    lost = len(marks["lost"])
    aside = '' if narrow else f'<text x="34" y="265" font-size="19" fill="#d6d1ee">LanceDB 0.17.0 → 0.42.1</text>'
    shift = 0 if narrow else 21
    logo = (HERE.parents[1] / "docs/brand/memora.svg").read_text(encoding="utf-8")
    logo = logo.replace('width="1024" height="1024"', 'x="26" y="22" width="50" height="50"')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"
  font-family="Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif" role="img" aria-labelledby="t d">
<title id="t">More hits, {lost} lost sources</title>
<desc id="d">Each shape represents a question. Pink diamonds mark the {lost} that lost their source from the top five.</desc>
<defs><radialGradient id="glow" cx="13%" cy="0%" r="85%">
<stop stop-color="#352264"/><stop offset="1" stop-color="#131120"/></radialGradient></defs>
<rect width="100%" height="100%" rx="20" fill="url(#glow)"/>
<g transform="translate(0 {shift})">
{logo.strip()}
<text x="82" y="53" font-family="ui-monospace,monospace" font-size="16" letter-spacing="1.4" fill="#d9ceff">MEMORA CHECKS</text>
<text x="32" y="120" font-weight="700" font-size="58" letter-spacing="-2.5" fill="#ffffff">{old} <tspan fill="#b89bff">→</tspan> {new}<tspan font-size="28" letter-spacing="-1" fill="#c3bddc"> / {len(rows)}</tspan></text>
<text x="35" y="154" fill="#d6d1ee" font-size="19">Expected source in the top 5</text>
</g>
{aside}
{chr(10).join(elements)}
</svg>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail on drift without writing")
    args = parser.parse_args()
    rows = paired_rows()
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    data = data.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    demo = HERE / "demo.html"
    page, count = re.subn(r"^const data=\[.*\];$", lambda _: f"const data={data};",
                          demo.read_text(encoding="utf-8"), flags=re.MULTILINE)
    if count != 1:
        raise ValueError("Expected exactly one const data array in demo.html")
    outputs = {
        HERE / "eight-losses.md": report(rows),
        HERE / "preview.svg": preview(rows, narrow=False),
        HERE / "preview-mobile.svg": preview(rows, narrow=True),
        demo: page,
    }
    for path, content in outputs.items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"{path.name} is stale. Run python3 {Path(__file__).name}")
        else:
            path.write_bytes(content.encode("utf-8"))

    # Keep the standalone demo and the provenance of the adapted SQuAD data together.
    archive = HERE / "memora-demo.zip"
    credit = (
        "# Memora Checks · LanceDB upgrade\n\n"
        "Open demo.html in your browser. The interactive demo works offline.\n\n"
        "Questions and paragraph names from SQuAD 1.1 by Rajpurkar et al.\n"
        "https://github.com/rajpurkar/SQuAD-explorer\n\n"
        "Adapted questions and rankings licensed under CC BY-SA 4.0.\n"
        "https://creativecommons.org/licenses/by-sa/4.0/\n\n"
        "Code, original data files and reproduction steps\n"
        "https://github.com/danielfullsite/memora-checks/tree/main/examples/lancedb-upgrade/\n"
    )
    files = {"demo.html": page, "sources.md": credit}
    if args.check:
        with zipfile.ZipFile(archive) as z:
            if z.namelist() != list(files) or any(z.read(n) != s.encode("utf-8") for n, s in files.items()):
                raise SystemExit("The demo ZIP is stale")
    else:
        with zipfile.ZipFile(archive, "w") as z:
            for name, content in files.items():
                z.writestr(zipfile.ZipInfo(name), content.encode("utf-8"))


if __name__ == "__main__":
    main()
