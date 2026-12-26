"""Render chart.svg from results.txt. Python 3.11+ standard library. Run from research/rank-v6."""
import ast, re
from pathlib import Path

rows = {}
for line in Path("results.txt").read_text().splitlines():
    m = re.match(r"(\w+) combined (\{.*\})", line)
    if m:
        rows[m.group(1)] = ast.literal_eval(m.group(2))
order = [("trunc256", "256 tokens instead of 128, one vector per document"), ("chunk64", "64-token windows, best window wins"),
         ("chunk128", "128-token windows, best window wins"), ("chunk256", "256-token windows, best window wins")]
n = next(iter(rows.values()))["n"]
width, left, bar_h, gap, top = 960, 360, 26, 18, 70
scale = (width - left - 40) / max(r["top1"] for r in rows.values())
out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{top + len(order) * (bar_h + gap) + 60}" font-family="Public Sans, Helvetica, Arial, sans-serif" font-size="14">',
       '<rect width="100%" height="100%" fill="white"/>',
       f'<text x="{left}" y="28" font-size="18" font-weight="700" fill="#111">Same {n:,} BEIR queries, same model, four ways to read each document</text>',
       f'<text x="{left}" y="50" fill="#555">Queries whose first returned document changed · of which a judged hit left the top three</text>']
y = top
for key, label in order:
    r = rows[key]
    out.append(f'<text x="{left - 12}" y="{y + 18}" text-anchor="end" fill="#111">{label}</text>')
    out.append(f'<rect x="{left}" y="{y}" width="{r["top1"] * scale:.1f}" height="{bar_h}" fill="#f0b8b0"/>')
    out.append(f'<rect x="{left}" y="{y}" width="{r["out3"] * scale:.1f}" height="{bar_h}" fill="#c0392b"/>')
    out.append(f'<text x="{left + r["top1"] * scale + 8:.1f}" y="{y + 18}" fill="#333">{r["top1"]:,} first results changed · {r["out3"]} left top 3</text>')
    y += bar_h + gap
out.append(f'<text x="{left}" y="{y + 24}" fill="#777" font-size="12">Baseline: all-MiniLM-L6-v2 fp32, first 128 tokens (rank-v5). Left-top-3 counts are over queries whose judged hit set at 10 is unchanged. Source: results.txt</text>')
out.append("</svg>")
Path("chart.svg").write_text("\n".join(out) + "\n")
print("chart.svg written for", list(rows))
