[Lab 06](README.md) · [Español](#en-español)

# Live handoffs · collection status

**0 of 72 paired comparisons recorded.** No first-party trial exports have been included in this release. A dash means unmeasured. The [archive study](TRAIL.md) and software fixtures do not contribute observations.

| From → to | Scored EN | Scored ES | Kept | Lost | Gained | Both wrong |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude → ChatGPT | 0/6 | 0/6 | — | — | — | — |
| Claude → Gemini | 0/6 | 0/6 | — | — | — | — |
| ChatGPT → Claude | 0/6 | 0/6 | — | — | — | — |
| ChatGPT → Gemini | 0/6 | 0/6 | — | — | — | — |
| Gemini → Claude | 0/6 | 0/6 | — | — | — | — |
| Gemini → ChatGPT | 0/6 | 0/6 | — | — | — | — |

## Collect a trial

[Download the local kit][kit], extract it and open **lab.html** in a browser. No Memora sign-up or API keys are needed. Use only permitted access to the apps. The file never sends prompts or replies automatically. Your provider’s limits still apply. Stop and save progress if a chat would incur a charge.

1. Start with **Disputed approval**. Follow the app shown at each step. Send only the displayed prompt to a fresh isolated chat. Disable memory, tools, projects and personalization. Use the first reply unchanged. Record the visible model label, settings and UTC date separately. If the model is selected automatically, record that.
2. The first three chats produce one note per app. Three more establish how each recipient handles the whole case. Six continuations test each recipient with the other two notes. One case in one language needs 12 chats. A complete bilingual trial takes **144 chats, 48 per app**.
3. Keep incorrect answers. If a reply breaks the sender format or a chat cannot return a usable reply, record the reason privately and skip that step. This excludes only the dependent pairs. A temporary interruption is a reason to save and resume later.
4. **Save progress** before closing. Keep the file private. Use **Restore** to resume. Each accepted response stays fixed. Only recorded replies are saved. Unsubmitted text is lost when you close the page.
5. Open **Results & sharing**. Copy the table or download the summary JSON. Neither contains reply text. The private progress file and the private records contain replies. Keep them outside public repositories.

When all steps are resolved or skipped, open **Review lost decisions privately** if there are any losses. Compare the original note, the two answers and the applicable rule. Keep this view private. The shareable totals exclude these details.

## Before publishing a result

Share only aggregates you have reviewed and have permission to publish. Identify the dataset version, Git revision, collection dates, app labels and settings. Report valid, invalid and pending counts by direction and language. Distinguish a full panel from a partial run. Do not pool different runs or treat translated cases as independent samples.

To recompute an aggregate from the private **progress file** locally, run the following from the extracted kit with Python 3.10 or later.

```sh
python3 report.py ~/Downloads/memora-06-private-progress-v1.0.0.json --json
python3 report.py ~/Downloads/memora-06-private-progress-v1.0.0.json --complete > trial.md
```

Replace the path with your private file. The first command prints the same counts as the browser summary. The second requires 72 valid pairs before emitting a Markdown report. Omit `--complete` for partial results. The commands never upload anything. A score is self-reported even after recomputation. Neither the file nor its validation proves who generated the answers.

**One useful finding** is a case the recipient solved with the full record and missed with the note. Check whether the first step was correct, identify which condition was lost and repeat the trial in a new file after changing the handoff process. Keep each trial separate.

## En español

**0 de 72 comparaciones directas registradas.** Las rayas indican que faltan mediciones. El caso de archivo y los datos sintéticos quedan fuera de los resultados.

1. [Descarga el paquete][kit], descomprímelo y abre **lab.html**. Selecciona **ES** y la tarea **Aprobación en disputa** en español. La interfaz y el idioma de la tarea se eligen por separado.
2. Usa un chat nuevo para cada mensaje. Desactiva memoria, herramientas y personalización. Registra el modelo visible y la fecha. Conserva la primera respuesta de cada agente, incluso si se equivocó. Si el formato es inválido, omite ese intento sin repetirlo.
3. Cada tarea necesita 12 chats por idioma. Si se acaba tu acceso incluido, usa **Guardar avance** y luego **Restaurar**. El archivo de avance contiene las respuestas y debe permanecer privado.
4. En **Ver y compartir**, copia el informe o descarga el resumen sin respuestas. Para revisarlo por separado, ejecuta `python3 report.py ruta/al/avance.json --lang es`. Añade `--complete` si necesitas las 72 comparaciones válidas. Los resultados son autodeclarados. Al terminar, abre **Revisar pérdidas en privado** si hubo pérdidas. Ahí verás la nota, ambas respuestas y la regla aplicable.

[kit]: https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/06-agent-handoff/memora-lab-06.zip
