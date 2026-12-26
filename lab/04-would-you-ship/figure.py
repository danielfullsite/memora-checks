"""Self-contained question card drawn from the main comparison."""
from pathlib import Path


def card(row, es=False):
    logo = (Path(__file__).resolve().parents[2] / "docs/brand/memora.svg").read_text(
        encoding="utf-8").replace('width="1024" height="1024"', 'x="42" y="23" width="64" height="64"')
    total = row["tasks"] * 4
    title = "¿Lo publicarías?" if es else "Would you ship it?"
    subtitle = ("50 tareas de vuelos · 4 intentos por tarea y agente" if es else
                "50 airline tasks · 4 trials per task and agent")
    prompt = "¿Publicar B o revisar primero?" if es else "Ship B or review first?"
    credit = ("Simulaciones de junio de 2025" if es else "June 2025 simulations")
    parts = [f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630" width="1200" height="630"
 font-family="Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif" role="img" aria-labelledby="title">
<title id="title">{title} {subtitle}</title>
<defs><linearGradient id="sky" x1="0" x2="1" y1="0" y2="0.6">
<stop stop-color="#332178"/><stop offset="1" stop-color="#683ae7"/></linearGradient></defs>
<rect width="1200" height="630" rx="22" fill="#f7f7fc"/>
{logo.strip()}
<text x="115" y="67" font-size="35" font-weight="700" fill="#1c1933">Memora</text>
<text x="290" y="65" font-size="26" font-weight="600" fill="#5832c6">Benchmark Lab 04</text>
<text x="1150" y="65" text-anchor="end" font-size="23" fill="#57566f">τ²-bench · {credit}</text>
<text x="49" y="167" font-size="71" font-weight="700" letter-spacing="-1.8" fill="#1c1933">{title}</text>
<text x="52" y="216" font-size="30" fill="#57566f">{subtitle}</text>
<rect x="50" y="252" width="1100" height="244" fill="url(#sky)" rx="24"/>
<path d="M442 397 Q600 227 758 397" stroke="#d6c4ff" stroke-width="3" fill="none" stroke-dasharray="10 8"/>
<path fill="white" d="M567 308 l9 0 10 9 11 0 -14 -26 10 0 21 26 14 0 q9 0 12 6 -3 6 -12 6 h-14 l-21 26 h-10 l14 -26 h-11 l-10 9 h-9 l5 -15Z"/>"""]
    for x, name, k in ((295, "A", "before_wins"), (905, "B", "after_wins")):
        n = row[k]
        label = ("Agente " if es else "Agent ") + name
        caption = f"{n} de {total} aciertos" if es else f"{n} of {total} full scores"
        parts.append(f"""<g text-anchor="middle" fill="white">
<text x="{x}" y="308" font-size="31" font-weight="600">{label}</text>
<text x="{x}" y="412" font-size="116" font-weight="700">{100*n/total:g}%</text>
<text x="{x}" y="465" font-size="27">{caption}</text></g>""")
    parts.append(f"""<text x="50" y="557" font-size="34" font-weight="700" fill="#5832c6">{prompt}</text>
<text x="50" y="602" font-size="24" fill="#57566f">github.com/danielfullsite/memora-checks/tree/main/lab/04-would-you-ship</text>
</svg>
""")
    return "\n".join(parts)
