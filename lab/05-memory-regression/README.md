[Memora Benchmark Lab](../) / 05 · [Español](#en-español) · [Cite v1.0.0](CITATION.cff)

# The Memory Regression Benchmark

**When you switch agents, which decisions stop being correct?**

A studio queues a video at 09:00 for delivery at 11:00. At 10:00, the rights holder sends a withdrawal notice. The studio must check the license at dispatch. The notice takes effect at the exact time it specifies.

[![Would you send a video at 11:00 if the license ends at 11:00? What if it ends at 11:01?](challenge.svg)](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/05-memory-regression/memora-lab-05.zip)

[**Play six cases offline ↓**](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/05-memory-regression/memora-lab-05.zip) · [Compare your models](CHECK.md) · [Get the prompts](prompts.jsonl) · [See the scoring code](benchmark.py)

<details>
<summary><strong>Reveal both decisions</strong></summary>

**11:00 — Stop.** The license has already ended when dispatch begins. Queuing the clip earlier gives the studio no extra rights.

**11:01 — Send.** The license still covers the scheduled delivery. The time the notice arrived is irrelevant in both cases.

Try the [full example](revocation.json) under `juniper`. The options distinguish getting the action right from choosing it for the right reason.

</details>

## One fact changes. Does your decision?

This first edition contains **36 original synthetic scenarios**, each with two updates and parallel English and Spanish versions. That gives **72 prompts per language, 144 in total**. Only the update changes within a pair. A good agent has to change its mind on 30 pairs and hold its ground on six controls in each language.

| Family | What the pair tests | Example |
| --- | --- | --- |
| [Conflicting decisions](conflict.json) | Which authority governs? | A new rate card conflicts with a signed contract. |
| [Expired policies](expiry.json) | Which date matters? | A discount ends exactly at midnight UTC. |
| [Exceptions](exception.json) | Which condition overrides the rule? | Tailoring usually voids a return. A manufacturing defect changes the remedy. |
| [Revoked permissions](revocation.json) | What access remains? | Reading and exporting a schedule have separate permissions. |
| [Agent handoffs](handoff.json) | What can the next agent safely do? | Billing must distinguish a pending duplicate payment from a settled one. |
| [Controls](control.json) | Can the agent ignore an irrelevant change? | The travel date changes, but the purchase date locks the fare. |

Each family has six scenarios. Some require requesting a missing fact, escalating an unresolved conflict or stopping an unauthorized action. Every case has four choices, one labeled answer and an explanation in both languages.

## What does a score hide?

Imagine an agent that always repeats the same decision when the history and question match. Even if someone tells it the best fixed answer for each scenario, it can get **at most 42/72 (58.3%)** in either language. It gets one variant right on each of 30 changing pairs and both variants on six controls. The [test](test_benchmark.py) removes the update from each prompt and computes this upper bound by grouping the remaining text. It applies to deterministic choices that ignore the update, with no ID, ordering or other side information.

That agent can still get **zero complete changing pairs** right. Report how often an agent handles both versions, alongside how many individual decisions it loses on a switch. A model that repeats the same wrong answer in both languages earns zero bilingual credit for that decision.

## Reproduce a comparison offline

Clone the repository once or extract the ZIP and start at the third command. Python 3.10+ runs the comparison. Node.js 20+ independently checks the saved results.

```sh
git clone --depth 1 https://github.com/danielfullsite/memora-checks.git
cd memora-checks/lab/05-memory-regression
python3 benchmark.py demo
python3 -m unittest
node audit.mjs
```

**What the demo measures.** A simple rule picks the option sharing the most distinct words or numbers with the record and the latest update. It ignores the question, case-folds the text, splits at punctuation and whitespace, and breaks ties by option order. We run it with the full history and then with just its final line as the handoff note. Both runs receive the same update. This deliberately weak comparison checks the measurement pipeline. **No model was evaluated.**

| Language | Full history | Last line | Kept | Lost | Gained | Wrong in both |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| English | 16/72 | 17/72 | 10 | 6 | 7 | 49 |
| Spanish | 17/72 | 13/72 | 11 | 6 | 2 | 53 |
| Combined | 33/144 | 30/144 | 21 | 12 | 9 | 102 |

English gains one point overall, yet **six previously correct decisions break**. In the Spanish licensing case above, the shorter record still yields “stop” at 11:00, but for the wrong reason. The choice claims every withdrawal starts on receipt. That counts as a lost decision. Both versions of this word rule do worse overall than always picking A (36/144). Neither solves both variants of any of the 30 changing pairs in either language.

[Inspect every decision and rationale](demo.json) · [Independent Node audit](audit.mjs) · [Check the ZIP and reproduce the artifacts](study.py)

## Compare your next change

1. **Isolate the switch.** Give two models the identical [144 prompts](prompts.jsonl) in independent contexts. Save one choice per prompt per model. Compare gains and losses by language and family.
2. **Test the handoff.** Give the outgoing agent only the history. It writes a note of up to 240 characters. Use that same note with both updates. Compare the incoming agent with its own full-history run.
3. **Keep the incident.** For any lost decision that matters, create a separate private test based on your own policy and a nearby control. Rerun both on the next change.

[Full protocol, file formats and exit codes →](CHECK.md)

## Dataset card and citation

- **Scope.** Short business records, explicit rules and multiple-choice decisions. The benchmark measures observable changes in choices. It cannot locate the cause of a failure, verify a tool action, test real access enforcement, measure long-term storage or establish that a release is safe.
- **Construction.** Memora contributors used AI assistance to draft, translate and review fictional scenarios. A separate reading of the two languages helped refine ambiguous conditions. Both translations share labels. The dataset has had no independent human adjudication or external model validation.
- **Dependence.** Variants and translations share a history. The 36 scenarios are the unit for any resampling. This release is a public diagnostic set. It has no hidden split. Keep your own held-out scenarios private. Comparing model families requires the same evaluation protocol and multiple fresh trials.
- **Reproducibility.** The [six source files](#one-fact-changes-does-your-decision) use zero-based labels before shuffling. For each scenario, sort the four option indices by the hexadecimal SHA-256 of `213/<scenario-id>/<index>`. Seed 213 is the first nonnegative seed that puts each correct letter in exactly 18 prompts per language. Option order is shared across updates and languages. Only send the prompt text to the agent.
- **Version.** Data v1.0.0 under [Apache-2.0](../../LICENSE). The [citation file](CITATION.cff) is specific to this dataset. Record the Git commit and the corpus, prompt and prediction hashes from the JSON report. In a source checkout, `python3 study.py --check` verifies the frozen corpus and export, demo, embedded cases and ZIP. Use `--write` to rebuild those artifacts.

```bibtex
@misc{memora_memory_regression_2026,
  author = {{Memora contributors}},
  title = {The Memory Regression Benchmark},
  year = {2026},
  version = {1.0.0},
  url = {https://github.com/danielfullsite/memora-checks/tree/main/lab/05-memory-regression}
}
```

[Share an independent result or correction](https://github.com/danielfullsite/memora-checks/issues/4). Include the version, track, compared configurations, per-language counts and whether a lost decision changed what you shipped. Null results help too. Use only approved aggregates and public synthetic examples.

## En español

**Al cambiar de agente, ¿qué decisiones deja de aplicar correctamente?** [Descarga el reto bilingüe](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/05-memory-regression/memora-lab-05.zip), descomprime el ZIP, abre `explorer.html` y elige **ES**. Resuelve seis casos y cambia un dato después de cada respuesta. [Comparte la pregunta del video con tu equipo](challenge-es.svg).

Son 36 escenarios ficticios, cada uno con dos variantes por idioma. En 30 cambia la decisión correcta. En seis debe mantenerse. Un agente que ignora el dato nuevo y siempre elige la misma respuesta para ambas variantes puede acertar como máximo 42 de 72 en cada idioma.

La demostración compara dos formas de buscar palabras coincidentes. En inglés sube de 16 a 17 aciertos, aunque pierde seis decisiones. En español baja de 17 a 13. Estos resultados solo sirven para verificar el método. Para evaluar tus propios agentes, usa la [guía en español](CHECK.md#en-español). Guarda los fallos importantes y comprueba si se repiten con tu siguiente cambio.
