"""Shareable panel for Lab 02. Labels use all 20-question subsets as denominator."""

from pathlib import Path


def draw(rows):
    key = {(r["model"], r["corpus"], r["k"]): r for r in rows}
    mark = Path(__file__).resolve().parents[2] / "docs/brand/memora.svg"
    logo = mark.read_text(encoding="utf-8").replace(
        'width="1024" height="1024"', 'x="39" y="26" width="64" height="64"')
    panels = [
        ("LanceDB upgrade", key["lancedb", "squad", 5]),
        ("MiniLM precision", key["l6_fp32", "all", 3]),
        ("MiniLM to MPNet", key["mpnet", "all", 3]),
    ]
    parts = [f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630" width="1200" height="630"
  font-family="Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif" role="img" aria-labelledby="title desc">
<title id="title">Will 20 questions catch a retrieval regression?</title>
<desc id="desc">For each change, the sample can omit every loss, contain losses offset by gains, or show a decline in hit rate.</desc>
<rect width="1200" height="630" rx="22" fill="#161426"/>
{logo.strip()}
<text x="115" y="68" fill="#ffffff" font-size="32" font-weight="700">Memora</text>
<text x="268" y="66" fill="#c6b1ff" font-size="22" font-family="monospace" letter-spacing="1.3">BENCHMARK LAB  /  02</text>
<text x="1150" y="65" fill="#cac4de" text-anchor="end" font-size="21">github.com/danielfullsite/memora-checks</text>
<text x="49" y="159" font-size="50" font-weight="700" letter-spacing="-1.7" fill="#ffffff">Will 20 questions catch a retrieval regression?</text>
<text x="50" y="203" font-size="25" fill="#d6d0ec">Every possible random sample of 20 distinct questions falls into one of three groups.</text>"""]
    colors = ("#655f7e", "#bc9dff", "#6de4ce")
    labels = [(50, "No losses sampled"), (372, "Losses offset by gains"), (791, "Hit rate declined")]
    for (x, label), color in zip(labels, colors):
        parts.append(f'<rect x="{x}" y="252" width="19" height="19" rx="3" fill="{color}"/>'
                     f'<text x="{x+30}" y="269" fill="#f9f7ff" font-size="23">{label}</text>')
    for i, (name, row) in enumerate(panels):
        y = 308 + 78 * i
        parts.append(f'<text x="50" y="{y+22}" fill="white" font-size="25" font-weight="600">{name}</text>'
                     f'<text x="50" y="{y+50}" fill="#c7c1dd" font-size="20">'
                     f'Top {row["k"]} · {row["lost"]} losses in {row["n"]:,}</text>')
        x = 328
        for j, field in enumerate(("miss20_pct", "masked20_pct", "decline20_pct")):
            value = float(row[field])
            width = 8.22 * value
            ink = "#ffffff" if j == 0 else "#161426"
            parts.append(f'<rect x="{x:.3f}" y="{y}" width="{width:.3f}" height="53" fill="{colors[j]}"/>'
                         f'<text x="{x + width/2:.3f}" y="{y+35}" font-size="23" font-weight="700" '
                         f'text-anchor="middle" fill="{ink}">{value:.1f}%</text>')
            x += width
    parts.append("""<path d="M50 551H1150" stroke="#4e4766"/>
<text x="50" y="597" fill="#d6d0ec" font-size="23">A loss means a previously successful query lost its last judged hit within the cutoff.</text>
</svg>""")
    return "\n".join(parts) + "\n"
