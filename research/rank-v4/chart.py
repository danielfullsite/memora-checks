"""Render chart.svg from results.txt. Python 3.11+ standard library. Run from research/rank-v4."""
import ast, re
from pathlib import Path

rows = {}
for line in Path("results.txt").read_text().splitlines():
    m = re.match(r"(\w+) combined (\{.*\})", line)
    if m:
        rows[m.group(1)] = ast.literal_eval(m.group(2))
order = [("cross", "Cross-encoder rerank"), ("rerank", "Bi-encoder rerank"), ("hybrid", "Hybrid (RRF)"), ("dense", "Dense")]
n = next(iter(rows.values()))["n"]
width, left, bar_h, gap, top = 920, 230, 26, 18, 70
scale = (width - left - 210) / max(r["down"] for r in rows.values())  # 210 leaves room for the labels
out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{top + len(order) * (bar_h + gap) + 60}" font-family="Public Sans, Helvetica, Arial, sans-serif" font-size="14">',
       '<rect width="100%" height="100%" fill="white"/>',
       f'<text x="{left}" y="28" font-size="18" font-weight="700" fill="#111">Same {n:,} BEIR queries, four retrieval changes</text>',
       f'<text x="{left}" y="50" fill="#555">First judged hit moved down · of which it left the top three (queries with identical hit sets at 10)</text>']
y = top
for key, label in order:
    r = rows[key]
    out.append(f'<text x="{left - 12}" y="{y + 18}" text-anchor="end" fill="#111">{label}</text>')
    out.append(f'<rect x="{left}" y="{y}" width="{r["down"] * scale:.1f}" height="{bar_h}" fill="#f0b8b0"/>')
    out.append(f'<rect x="{left}" y="{y}" width="{r["out3"] * scale:.1f}" height="{bar_h}" fill="#c0392b"/>')
    out.append(f'<text x="{left + r["down"] * scale + 8:.1f}" y="{y + 18}" fill="#333">{r["down"]} worse · {r["out3"]} left top 3</text>')
    y += bar_h + gap
out.append(f'<text x="{left}" y="{y + 24}" fill="#777" font-size="12">Rerank arms keep Recall@10 identical by construction. Dense and hybrid change it. Source: results.txt</text>')
out.append("</svg>")
Path("chart.svg").write_text("\n".join(out) + "\n")
print("chart.svg written for", list(rows))
