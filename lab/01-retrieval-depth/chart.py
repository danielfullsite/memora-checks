"""Render the fixed top-three loss cohort for the study README."""


from pathlib import Path


def draw(rows):
    mark = Path(__file__).resolve().parents[2] / "docs/brand/memora.svg"
    logo = mark.read_text(encoding="utf-8").replace(
        'width="1024" height="1024"', 'x="23" y="19" width="48" height="48"')
    pooled = {r["k"]: r for r in rows if r["model"] == "mpnet" and r["corpus"] == "all"}
    initial = pooled[3]["lost"]
    recovered = pooled[6]["recovered"]
    same = pooled[6]["same_doc"]
    svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 414" width="820" height="414"
  font-family="Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif" role="img" aria-labelledby="title desc">
<title id="title">How many of the {initial} lost hits come back?</title>
<desc id="desc">Cumulative recovery at three cutoffs after switching from MiniLM-L6 to MPNet.
At six results, {same} queries recover an original source and {recovered - same} find only a different relevant source.</desc>
<defs>
  <radialGradient id="bg" cx="5%" cy="0%" r="88%"><stop stop-color="#38256a"/><stop offset="1" stop-color="#151324"/></radialGradient>
</defs>
<rect width="820" height="414" rx="20" fill="url(#bg)"/>
{logo.strip()}
<text x="76" y="49" font-size="16" font-family="ui-monospace,monospace" letter-spacing="1.2" fill="#ded5ff">MEMORA BENCHMARK LAB  /  01</text>
<text x="786" y="50" text-anchor="end" font-size="18" fill="#d7d2ed">MiniLM-L6 → MPNet</text>
<text x="32" y="108" font-size="35" font-weight="700" letter-spacing="-1.1" fill="#ffffff">How many of the {initial} lost hits come back?</text>"""]
    for x, color, title in [(35, "#b79cff", "Original source"), (245, "#69e3ce", "Other relevant source only"),
                            (558, "#67617e", "Still missing")]:
        svg.append(f'<rect x="{x}" y="136" width="15" height="15" rx="3" fill="{color}"/>'
                   f'<text x="{x+24}" y="150" fill="#e0dcf2" font-size="17">{title}</text>')
    for i, k in enumerate((6, 10, 20)):
        r = pooled[k]
        y = 185 + 57 * i
        width = 486 / initial
        first = r["same_doc"] * width
        total = r["recovered"] * width
        svg.append(f"""<g transform="translate(0 {y})">
  <text x="34" y="23" fill="#ffffff" font-size="21" font-weight="600">Top {k}</text>
  <rect x="128" width="486" height="31" fill="#67617e"/>
  <rect x="128" width="{first:.2f}" height="31" fill="#b79cff"/>
  <rect x="{128+first:.2f}" width="{total-first:.2f}" height="31" fill="#69e3ce"/>
  <text x="785" y="23" fill="#ffffff" text-anchor="end" font-size="21">{r['recovered']} / {initial}</text>
</g>""")
    svg.append(f"""<path d="M34 356H786" stroke="#403959"/>
<text x="33" y="390" font-size="19" fill="#e0dcf2">At six results, {same} queries regain an original source and {recovered-same} find a different one.</text>
</svg>""")
    return "\n".join(svg) + "\n"
