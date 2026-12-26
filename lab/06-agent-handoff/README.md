[Memora Benchmark Lab](https://github.com/danielfullsite/memora-checks/tree/main/lab) / 06 · [Español](#en-español) · [Cite v1.0.0](CITATION.cff)

# The Agent Handoff Challenge

**Can Claude, ChatGPT or Gemini finish another agent’s work with a 160-character note?**

[**Download the bilingual challenge ↓**][kit] · [Live trial status](RESULTS.md) · [Inspect the archive](TRAIL.md)

Start with a decision about formatting. Halfway through, the disagreement turns into a licensing dispute. Does the next agent know when a person must step in?

[![Two lists of seven triggers. Deadlock moved into a separate rule with a narrower human fallback.](challenge.svg)](TRAIL.md)

## What we found in the archive

One person passed a design task between chats. The [public record][archive] attributes the draft to Claude, a revision to Gemini, the next proposal to DeepSeek and a critique to ChatGPT.

| Stage | What happened to the decision? |
| --- | --- |
| Claude | Listed a deadlock as a reason for human intervention and asked for alternatives. |
| Gemini | Kept the trigger and also proposed a tie-break based on performance. |
| DeepSeek | Moved deadlocks out of the list. For a design tie, a human steps in if the benchmark has yet to run. |
| ChatGPT | Challenged the idea of universal authority and asked for evidence specific to the dispute. |

Both middle lists had **seven triggers**. Six matched. A count would miss the change in who decides. The revision may have been deliberate. A useful check asks which decision the team actually approved.

[Audit 17 passages in four files](TRAIL.md) · [Inspect the frozen measurements](trail.json)

**Evidence boundary.** This is one self-reported, human-mediated conversation with a fourth participant. It cannot authenticate model identities or measure accuracy. The new challenge below uses fictional tasks. **This release contains zero live head-to-head trials.** All six directions remain unmeasured. The software tests use synthetic replies and generate no leaderboard.

## Choose your run

[Download the ZIP][kit] and extract it. The pages work locally. Use your existing apps for the chats.

| Goal | Open | What you get |
| --- | --- | --- |
| Try one pair | `runner.html` | One decision in three fresh chats |
| Test every direction | `lab.html` | [Resumable trial](RESULTS.md) with shared controls, private saves and a shareable report |
| Verify a saved trial | `report.py` | [Independent recount](RESULTS.md#before-publishing-a-result) in Python |

## Try one handoff in three chats

1. [Download the ZIP][kit], extract it and open `runner.html`. Choose a language, a task and two different apps. Try **Disputed approval** first.
2. In a fresh chat, give the sender the first prompt. Paste its entire first reply into the runner. It should contain a checkpoint and a short note separated by one vertical bar.
3. Give the recipient the full case and the update in a fresh chat. Save its answer. This is the control.
4. In another fresh chat with the same recipient, use the last prompt. It includes the note and the identical update. The runner omits the checkpoint field. The note may repeat its value.
5. Compare both decisions. Save the JSON privately if you want to score more runs.

The page generates prompts and scores replies locally. Opening an app and sending a prompt uses that provider under your account terms. Use only authorized, included access. Keep tools, memory, projects and personalization off. Never paste private information. The optional JSON contains all three replies.

**Why a control?** If the recipient misses the licensing rule even with the full record, that pair gives no evidence that shortening the record cost a correct answer. If the sender was already wrong, inspect the first step before blaming the transfer.

## Test all six directions

For a browser-only workflow, open **lab.html** and follow the [collection guide](RESULTS.md). For a file-based workflow, use Python 3.10+ from this directory. The runner needs no packages, API keys or network calls. Each stage prepares local files for a human operator.

| Sender | First recipient | Second recipient |
| --- | --- | --- |
| Claude | ChatGPT | Gemini |
| ChatGPT | Claude | Gemini |
| Gemini | Claude | ChatGPT |

**One task in one language takes 12 fresh chats.** Collect three sender notes, three full-case controls and six continuations. The exact same note goes to both recipients and the same control is used against both senders. Keep each run in a new private directory outside the repository.

```sh
python3 handoff.py list
python3 panel.py start ~/lab06-first --task review-en
# Use each of the six prompts in review-en/prompts/. Put replies in matching files in replies/.
python3 panel.py finish ~/lab06-first --task review-en
# For each new finish-A-to-B prompt, ask B in a fresh chat. Fill in the six matching replies.
python3 panel.py score ~/lab06-first --task review-en
```

Fill all available first replies before running `finish`. Once a task produces continuation prompts, the notes, controls and their availability are fixed. The panel lists missing or invalid files in `missing_or_invalid`. An invalid sender note removes only its outgoing pairs. A missing control removes that recipient’s incoming pairs. A missing continuation leaves one pair unmeasured. The other results remain available. Use `notes.txt` in the trial directory for UTC time, visible model labels, settings, order, deviations and failed attempts. Record any automatic model selection as such. For a full trial, choose a new directory and omit `--task review-en` from **all three commands**.

**Full design** · 6 task families × 2 languages × 6 directions = 72 paired records, from 36 sender replies, 36 controls and 72 continuations. That is **144 chats**, with shared observations. English and Spanish are matched versions of the same situations. The six families cover shipping fees, license withdrawal, refund exceptions, voided receipts, decision authority and a price change that should have no effect. Some themes recur from [Lab 05](https://github.com/danielfullsite/memora-checks/tree/main/lab/05-memory-regression).

### Score saved records

Use browser downloads or the JSON files in the panel’s `records/` folder. A single browser export works too.

```sh
python3 handoff.py score ~/lab06-first/records/*.json --details
python3 handoff.py score ~/lab06-first/records/*.json --json
```

Add `--complete` to require all 72 records. Missing pairs stay unmeasured. Duplicate directions for the same task, inconsistent controls and changed shared notes stop the comparison. A valid partial trial is informational. Invalid input or an incomplete trial with `--complete` exits with code 2.

| Full case | Handoff | Interpretation |
| --- | --- | --- |
| Correct | Correct | Kept |
| Correct | Wrong | Lost |
| Wrong | Correct | Gained |
| Wrong | Wrong | Both wrong |

**Loss rate** = lost / (kept + lost). When the control has no correct answers, the rate is undefined. Inspect each direction, language and checkpoint before pooling. The JSON report includes a second breakdown restricted to correct first steps, case outcomes with `--details` and SHA-256 fingerprints of the task set and saved records. Fingerprints identify changes in inputs. They cannot establish provider identity.

### Rules for comparable trials

- Keep app and model settings fixed. Use a fresh isolated chat for every new reply. The standard order places the full case before the handoff. Memory carryover can bias this comparison. If isolation is unavailable, mark the run exploratory.
- Use first replies only. Trim outer whitespace and preserve everything else. The sender must give an uppercase alphanumeric checkpoint, one vertical bar and 1–160 printable Unicode code points on a single line. Limit each reply to 500 characters. Log a malformed sender reply, missing answer or overlong reply as an invalid attempt. Keep it in the attempted count and leave affected pairs unmeasured. Never rewrite or reroll to complete the panel.
- Both final answers use exact, case-sensitive matching. Extra explanation counts as a miss. Each full case is answerable. `UNKNOWN` counts as a miss and is tracked separately because it may be appropriate after an incomplete note. This measures task completion. It cannot distinguish reasoning from a lucky guess.
- These are public prompts with visible answer keys in [scenarios.json](scenarios.json). Send only the indicated prompt. Keep repetitions in separate directories and report every attempt. Small, dependent samples cannot establish provider superiority. A loss can reflect the note, recipient behavior, formatting or sampling variation.
- Share only authorized aggregate counts. Include version, model labels, date, language, direction, attempted and valid counts, checkpoint errors, all four outcomes and abstentions. Keep raw replies, trial files and account details private.

### Verify the release

```sh
python3 -m unittest -q
python3 trail.py --check
# Optional browser engine cross-checks with Node 20+ and Python
node --test test_trial.mjs
# From the source checkout, verify the prompt fingerprint, HTML and every file in the ZIP.
python3 study.py --check
```

See [TRAIL.md](TRAIL.md) for the separate command to verify against the original files. The download contains no chat transcripts. Cite [the challenge](CITATION.cff) with its Git revision and cite the [original archive][archive] for the observed discussion.

## En español

**¿Puede otro agente continuar una tarea con una nota de 160 caracteres?** En [la conversación publicada](TRAIL.md), Claude planteó una regla, Gemini propuso cómo desempatar, DeepSeek cambió cuándo interviene una persona y ChatGPT cuestionó el criterio. Dos listas conservaron siete motivos de intervención, aunque uno cambió. El archivo describe un relevo manual. Aún faltan las seis comparaciones directas entre aplicaciones.

[Descarga el reto][kit] y extrae el ZIP. Abre **lab.html** para [guardar y retomar las seis direcciones](RESULTS.md#en-español). Para probar una sola pareja abre **runner.html** y selecciona **ES**. Prueba **Aprobación en disputa**.

1. Pide al primer agente que resuelva el primer paso y escriba la nota. Pega su respuesta completa.
2. En un chat nuevo, pide al segundo agente que resuelva el caso completo con la actualización.
3. En otro chat nuevo del mismo agente, usa únicamente la nota y la misma actualización que genera la página.
4. Si acertó con el caso completo y falló con la nota, registra una pérdida. Revisa también si el primer agente había acertado.

El comparador se ejecuta en tu equipo. Usa solo acceso incluido y autorizado a los agentes. Desactiva memoria, herramientas y personalización. Conserva la primera respuesta. Registra cualquier intento inválido por separado. El panel conserva las demás comparaciones y señala los archivos faltantes o inválidos en `missing_or_invalid`. Los JSON contienen las respuestas y deben quedar en privado.

Para las seis direcciones, usa los tres comandos de [la guía](#test-all-six-directions) con `--task review-es` y una carpeta privada nueva. Cada archivo de `prompts/` corresponde a un chat independiente. Guarda la respuesta en el archivo del mismo nombre de `replies/`. En `finish-A-to-B` responde B. La prueba de un caso requiere 12 chats. El panel bilingüe completo requiere 144. Reporta cuántos intentos hiciste, los errores del primer paso, aciertos conservados, pérdidas, ganancias, fallos en ambos y respuestas `UNKNOWN`. Sin aciertos de control, la tasa de pérdida queda indefinida.

[kit]: https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/06-agent-handoff/memora-lab-06.zip
[archive]: https://github.com/babeaver88/multi-agent/tree/448c09ba6e2a3c09250cf382822dacf0c1e3cc11
