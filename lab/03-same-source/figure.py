"""Render the five qualifying task 30 replies in archive order."""
from pathlib import Path


def render(cases):
    logo = (Path(__file__).resolve().parents[2] / "docs/brand/memora.svg").read_text(
        encoding="utf-8").replace('width="1024" height="1024"',
                                  'x="41" y="22" width="66" height="66"')
    refund = -int(cases[0]["ledger_usd"])
    parts = [f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630" width="1200" height="630"
    role="img" aria-labelledby="title desc" font-family="Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif">
<title id="title">Same source, wrong answer</title>
<desc id="desc">Five simulated updates earned full credit. Only one final reply matched the refund of ${refund}.</desc>
<rect width="1200" height="630" rx="22" fill="#17152a"/>
{logo.strip()}
<text x="117" y="66" fill="white" font-size="32" font-weight="700">Memora</text>
<text x="268" y="64" fill="#ccb8ff" font-size="22" font-family="monospace" letter-spacing="1.2">BENCHMARK LAB  /  03</text>
<text x="1150" y="64" fill="#ccc7dd" font-size="22" text-anchor="end">Airline · Task 30 · Synthetic data</text>
<text x="48" y="159" fill="white" font-weight="700" font-size="55" letter-spacing="-1.4">Five full scores. Four wrong answers.</text>
<text x="51" y="214" fill="#d4cee9" font-size="27">Each run returned the same booking and recorded a <tspan font-weight="700" fill="#83edd5">${refund} refund.</tspan></text>
<path d="M50 255 H1150 M50 348 H1150 M50 515 H1150" stroke="#423c58" stroke-width="2"/>
<g font-size="25" fill="#dfd9f3">
<text x="50" y="309">Original reward</text>
<text x="50" y="416">Refund reported</text>
<text x="50" y="464">Matches record?</text>
</g>"""]
    for i, row in enumerate(cases):
        x = 350 + 178 * i
        color, label = ("#83edd5", "Yes") if row["result"] == "match" else ("#ffaf95", "No")
        parts.append(f"""<g text-anchor="middle">
<rect x="{x-53}" y="277" width="106" height="50" rx="25" fill="#213c3e"/>
<text x="{x}" y="311" font-size="26" fill="#83edd5" font-weight="600">1 / 1</text>
<text x="{x}" y="418" fill="white" font-size="42" font-weight="700">${-int(row['reply_usd'])}</text>
<text x="{x}" y="465" fill="{color}" font-size="26" font-weight="600">{label}</text>
</g>""")
    parts.append("""<text x="50" y="560" font-size="23" fill="#d4cee9">5 of 16 runs met the amount check criteria. Each column represents one qualifying reply.</text>
<text x="50" y="599" font-size="21" fill="#b5accd">Source · τ²-bench, June 2025 archive</text>
<text x="1150" y="599" font-size="21" text-anchor="end" fill="#cbb3ff">github.com/danielfullsite/memora-checks</text>
</svg>
""")
    return "\n".join(parts)
