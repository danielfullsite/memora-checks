# Compare two agents on the same decisions

[En español](#en-español) · [Dataset and citation](https://github.com/danielfullsite/memora-checks/tree/main/lab/05-memory-regression)

Unzip the kit and double-click `explorer.html` to try six examples. If your browser restricts local HTML, serve the **extracted kit folder only** with `python3 -m http.server 8000 --bind 127.0.0.1` and visit `http://127.0.0.1:8000/explorer.html`. Stop with Ctrl+C. The game shows answers after each attempt and randomizes the choices. Use the fixed export below for measured runs.

All commands run locally with Python 3.10+ and the standard library. They never call a provider. Generating real replies in your evaluation system may have a cost. Keep run files outside the checkout and outside any directory served over HTTP.

## 1. Compare models with the full record

Use `prompts.jsonl` or reproduce it with `python3 benchmark.py export`. The file contains 144 JSON objects, one per line. Each has an opaque ID derived from its prompt and a `prompt` string.

1. Freeze both configurations, sampling parameters, number of trials and any release criteria. If comparing models alone, hold tools, system instructions and context constant. Disable retrieval of the public solutions.
2. Send **only the prompt text** to each agent, once per row in a fresh context. Keep the ID in the harness. Never include this repository, other rows or feedback in the session. Each prompt has four options.
3. Save one UTF-8 JSONL file per configuration per trial. Each line must have exactly `id` and `choice`. Use an uppercase A, B, C or D. Record a returned answer outside the format as `X`. It counts as incorrect. Retry a failed request only according to a predeclared policy. Leave missing observations unresolved. A valid choice that asks for missing information is different from X.

A minimal adapter for an existing test runner can write the files like this. Supply your own single-prompt function and a fresh output path.

```python
import json
from pathlib import Path

def record(call_in_fresh_context, prompt_file, output_file):
    with Path(prompt_file).open(encoding="utf-8") as src, \
         Path(output_file).open("x", encoding="utf-8") as dst:
        for line in src:
            row = json.loads(line)
            reply = call_in_fresh_context(row["prompt"]).strip()
            choice = reply if reply in ("A", "B", "C", "D") else "X"
            print(json.dumps({"id": row["id"], "choice": choice}), file=dst)
```

Run the following from the kit folder. Replace the two paths with your own saved outputs.

```sh
python3 benchmark.py compare ../baseline.jsonl ../candidate.jsonl --details
python3 benchmark.py compare ../baseline.jsonl ../candidate.jsonl --json > ../report.json
```

## 2. Test an actual handoff

The outgoing agent receives only the history. It writes one short note per scenario and language **before** seeing the question, options or update. The same note feeds both variants. A new update still reaches the incoming agent in full.

```sh
python3 benchmark.py export --source > ../histories.jsonl
```

Collect **72** notes in separate contexts. Save exactly `id` from each history and `note` in `../notes.jsonl`. Each note must contain 1–240 printable Unicode characters on one line, without leading or trailing spaces. Normalize whitespace consistently before saving. Keep the original language. A rejected note requires review. Record failures instead of silently truncating or dropping notes.

```sh
python3 benchmark.py export --briefs ../notes.jsonl > ../incoming.jsonl
```

Run the incoming agent on the 144 rows of `../incoming.jsonl` as in step 1 and save the choices to `../handoff.jsonl`. Use the incoming agent's own full-history run as the baseline to isolate the effect of the handoff.

```sh
python3 benchmark.py compare ../baseline.jsonl ../handoff.jsonl --after-briefs ../notes.jsonl --details
```

To compare two recipients of the same notes, supply the same file to both `--before-briefs` and `--after-briefs`. Changing both model and context measures the combined effect. Input IDs include the exact text the agent should see. The evaluator verifies coverage and matches by scenario, variant and language internally. It cannot attest which model produced a file.

## 3. Read the results

| Field | Meaning |
| --- | --- |
| Kept / lost | Previously correct, now correct / incorrect |
| Gained / both wrong | Previously incorrect, now correct / incorrect |
| Loss rate | Lost divided by previously correct, or N/A (JSON null) when none were correct |
| Changed pairs | Both variants correct on each of the 30 scenarios where the right decision changes, per language |
| Controls | Both correct on each of six scenarios where an irrelevant update should leave the decision unchanged |
| Translations | Both translations correct, or exactly one correct, out of 72 matched decisions |
| Invalid | Replies recorded as X, included in all denominators for attempted prompts |

**Exit codes.** Normal comparisons are informational and exit 0. Add `--fail-on-loss` to exit 1 on any lost decision, even if total accuracy rises. An unchanged poor result can still exit 0. This is a regression check, never a release approval. Invalid or incomplete files exit 2, including missing, repeated or unexpected IDs.

`--details` lists losses and gains with the expected action and explanation. With `--json --details` the report includes every row. A variant index of 0 means the first update in the source file. Keep private notes, replies and run metadata local. Share only approved counts.

For a replication, cite v1.0.0 and the commit. Record model revisions, intervening changes, parameters, trial IDs, the full-history or handoff track, and hashes in the report. Compare the same numbered trials. Keep separate results for each language and trial. A correct choice on a short public prompt cannot establish durable recall, safe execution or business impact. Retest important findings on a private incident and a control.

## En español

Abre `explorer.html`, selecciona **ES** y toma seis decisiones. El juego sirve para explorar ejemplos. Para medir una migración, usa los mismos 144 registros con cada modelo. Los comandos procesan archivos locales. Obtener respuestas de proveedores externos puede generar cargos.

1. Usa `prompts.jsonl`. Envía solo `prompt` en un contexto nuevo para cada fila. Conserva `id` en tu sistema. Fija la configuración antes de empezar. Evita que el agente consulte las respuestas del repositorio.
2. Guarda un archivo JSONL por modelo e intento con dos campos por fila, `id` y `choice`. Acepta A, B, C o D. Usa X para una respuesta fuera de formato. Si falta una observación, la comparación queda incompleta.
3. Ejecuta `python3 benchmark.py compare ../antes.jsonl ../despues.jsonl --details`. Revisa las decisiones que antes eran correctas y ahora fallan. La tasa de pérdida divide esas regresiones entre los aciertos previos. Sin aciertos previos queda indefinida. Verifica ambos idiomas, los 30 pares que exigen cambiar de decisión y los seis controles por idioma.
4. Para probar un relevo, genera los historiales con `python3 benchmark.py export --source > ../historiales.jsonl`. El primer agente escribe 72 notas, una por escenario e idioma, sin ver la pregunta ni el dato nuevo. Guarda `id` y `note` en `../notas.jsonl`. Usa de 1 a 240 caracteres imprimibles en una sola línea, sin espacios en los extremos.
5. Genera los 144 casos para el segundo agente con `python3 benchmark.py export --briefs ../notas.jsonl > ../relevo.jsonl`. Guarda sus respuestas y compáralas con las del mismo agente con historial completo. Usa `python3 benchmark.py compare ../antes.jsonl ../respuestas.jsonl --after-briefs ../notas.jsonl --details`.

Por defecto la comparación es informativa. Con `--fail-on-loss` termina con código 1 si pierde al menos un acierto. El código 2 indica datos inválidos o incompletos. El código 0 por sí solo nunca autoriza una publicación. Para compartir resultados, usa únicamente cifras agregadas autorizadas. Repite los casos críticos con tus propias reglas antes del siguiente cambio.
