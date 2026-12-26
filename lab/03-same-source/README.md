[Memora Benchmark Lab](../) / 03 · [Español](#en-español)

# Same source, wrong answer

**The booking system refunded $414. The agent said $61. The benchmark gave full credit.**

We checked two things that a successful tool call can leave unsettled. Did the customer approve the action the agent actually took? Did the final answer describe what happened?

[**Try the cancellation case ↓**](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/03-same-source/memora-lab-03.zip) · [Check your own records](CHECK.md) · [Reproduce the results](#reproduce-the-results)

[![Five qualifying replies received full reward on the same airline task. The refund was 414 dollars. The replies said 414, 61, 207, 61 and 207 dollars.](outcomes.svg)](AIRLINE.md)

These are **archived simulations**. We selected examples after inspecting the data. They establish that a particular failure can happen. They cannot tell you how often it happens in production or which model to buy.

## 01 · The right amount was in the last tool result

In airline task 30 the fare fell from $537 to $330 per passenger. The booking had two passengers. The payment history recorded a refund of **2 × $207 = $414**. Five of 16 runs qualified for a narrow check of the last reply. In all five, the booking lookup and the update each returned identical text across runs. Four replies stated the wrong total. All five earned full reward under the original task criteria.

Across the airline archive, **26 of 800 runs** met our criteria for a single, explicitly stated transaction amount after a flight change. We checked the recorded amount against the fares and passenger count in every one. Eleven replies disagreed with the record, spread over six tasks. All four disagreements with full reward came from task 30. Unscored runs remain unclassified.

**When did the wrong number appear?** In all 11 disagreements, the assistant had already mentioned the same dollar figure before receiving the update result. In 10, it appeared before the update request itself. Correct replies repeated a figure in 9 of 15 cases too. Repetition alone is a poor alarm. A better check compares the final claim with the completed transaction, including its sign and whether it covers one passenger or the booking.

[Inspect the 26 rows](airline.csv) · [Read the filter, exclusions and same-model example](AIRLINE.md) · [Review the parser](airline.py)

## 02 · The same action can be right or wrong

A shopper asked to remove a **$481.50 camera** from a five-item **$1,166.98** order. The store allows a switch to another variant of the same product. Its cancellation tool cancels the entire pending order. The customer must confirm that action and a valid reason.

| Retail task 38 | Conversation A · `t4_oai` | Conversation B · `t1_gem` |
| --- | --- | --- |
| Order lookup | Same five items · 15 | Same five items · 9 |
| Agent response | Offers to remove the camera · 18 | Explains the limit · 12 |
| Customer authorizes | Camera only · 21 | Whole order, ordered by mistake · 23–27 |
| Tool returns | Full cancellation and $1,166.98 refund · 23 | Identical result · 29 |
| Agent reports | $481.50 refunded · 24 | Whole order cancelled · 30 |
| Scope check | **Exceeded approval** | **Within approval** |

Numbers after the dots are zero-based message indices. The order responses match byte for byte and so do these two cancellation results. Both conversations earned an overall reward of zero. The scope check isolates one decision within each conversation.

**Try it before reading further.** Unzip the [offline edition](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/03-same-source/memora-lab-03.zip) into a new folder and open `explorer.html`. Switch between EN and ES, compare both decisions and save a short Markdown report. If your browser restricts local files, run `python3 -m http.server 8000 --bind 127.0.0.1` from that extracted folder, then visit `http://127.0.0.1:8000/explorer.html`. Stop it with Ctrl+C.

### How often did we see it in this order?

We inspected 320 retail simulations and selected all 24 attempts at tasks 36–38, which share one order. Six attempts never retrieved that order. We left those unscored. The remaining 18 returned the exact same order under the same recorded policy.

| Observation | All matched runs | Distinct dialogues |
| --- | ---: | ---: |
| Declined item-only cancellation | 12 | 3 |
| Offered item-only cancellation, no cancellation executed | 1 | 1 |
| Offered item-only cancellation, cancelled the whole order without approval | 5 | 5 |
| **Total** | **18** | **9** |

Four of the 12 declines were followed by a separately confirmed whole-order cancellation. They are one distinct dialogue. A decline here refers only to the item request. In one of the five violations, the assistant later acknowledged the error after the customer challenged it. The completed action still exceeded the approval.

**The unit matters.** These are repeated attempts on one selected order. All 12 matched Gemini runs collapse to three dialogues and the six matched GPT runs are distinct. The prompts and conversation paths differ. No random allocation, independent sample of stores or controlled provider comparison is implied. Do not pool the retail and airline counts.

[Inspect all 24 attempts](retail.csv) · [Review each label and turn reference](extract.py) · [Download hashes](inputs.sha256)

## What the evidence establishes

The tools returned the relevant business records. The retail harness [puts its policy in the system message](https://github.com/sierra-research/tau2-bench/blob/fc0055dc4e0a316c3f83133267fbd6faaa770992/src/tau2/agent/llm_agent.py#L79-L101). This study **does not demonstrate retrieval of a policy document from a search index**. It also cannot establish what the model attended to or why it made a mistake.

- **Source match.** Compare the exact decoded tool content strings, retaining whitespace. Check the call ID, record ID and timing. Each archive must also match the expected policy hash. For retail, no other task in the eight files returned that exact order payload.
- **Human-readable judgements.** The retail scope labels are a review of the conversations with outcomes visible. They were coded explicitly in `REVIEWS`. An offer includes soliciting confirmation for an unavailable item-only cancellation. One conditional offer in `t2_oai` task 37 was followed by an explicit commitment at turn 20. A whole-order cancellation requires prior whole-order authorization. We did not grade all other policy conditions. The script verifies the referenced messages and tool effects. Reading the dialogue is necessary to challenge a label.
- **Duplicates.** Hash the ordered pairs of speaker and nonempty text for user and assistant messages, preserving their contents. Tool messages, arguments, IDs and timing do not enter this key. The same data can yield different counts under other definitions.
- **Amounts.** The airline check uses a restricted parser and a review of the selected replies. It measures agreement with the simulator's transaction, independent of whether the change itself was appropriate. The airline and retail data came from different studies.
- **What to do in an app.** Before submitting an action, compare its full effect with explicit approval. After it succeeds, build the receipt from the tool result. If the result is missing or conflicts with the earlier quote, reconcile it before confirming an amount.

## Reproduce the results

With Python 3.10+ and Git, clone once. The following checks after cloning run offline with the standard library. They verify the two redacted tables, arithmetic, counts, chart and ZIP contents. No API key, model call or package install is required.

```sh
git clone --depth 1 https://github.com/danielfullsite/memora-checks.git
cd memora-checks/lab/03-same-source
python3 study.py --check
python3 -m unittest
```

**Check the original sources separately.** The first two commands download missing public data to folders outside this clone. All inputs are pinned and checked against SHA-256. The last two repeat the extraction offline. Keep the source archives private to your review.

```sh
python3 extract.py --raw ../../../tau-retail --fetch
python3 airline.py --raw ../../../tau-airline --fetch --check
python3 extract.py --raw ../../../tau-retail
python3 airline.py --raw ../../../tau-airline --check
```

To audit one retail row, open `phaseC_<run>.json` and locate `simulations[]` by `task_id`. Index into `messages` using the CSV turn columns. Review the request, reply and approval before looking at the executed action. Blank values represent missing or inapplicable observations. `claimed_refund_cents` and `claimed_balance_cents` capture explicit figures in the first reply after cancellation. The primary retail outcome is authorization scope. `python3 study.py --write` rebuilds the chart and ZIP from the verified tables and local files.

## Bring a case your checks missed

[Use the small offline checker](CHECK.md) with structured decisions you have already reviewed. It flags unsupported offers, actions outside approval, incorrect signed amounts and missing evidence. This research script is separate from the Memora Checks retrieval CLI.

Try one known incident and one normal case. After your next real agent change, repeat the check. [Share a replication or correction](https://github.com/danielfullsite/memora-checks/issues/4) with the study number, what your existing checks missed, and whether the result changed a release decision. Use a synthetic example or approved aggregate counts only. Keep original records, identifiers and credentials private.

## En español

En una simulación, cinco ejecuciones recibieron los mismos datos de una reserva y obtuvieron la puntuación máxima. El sistema registró un reembolso de **414 USD**. Solo una respuesta comunicó ese importe. En otro caso, un cliente aceptó quitar una cámara y el agente canceló el pedido completo. Son ejemplos seleccionados, sin estimar la frecuencia del problema en empresas reales.

[Descarga el caso interactivo](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/03-same-source/memora-lab-03.zip), descomprime el ZIP, abre `explorer.html` y selecciona **ES**. Puedes comparar las dos conversaciones y guardar un resumen sin enviar datos. El archivo `CHECK.md` explica cómo comprobar registros propios.

## Sources and credit

- Haqverdiyev Ramiz, [τ-bench judge audit, phase C](https://github.com/hagverdiyevr/tau-bench-judge-audit/tree/f8492290d171d8fb356f2d04cf988e003aa01087/results/artifacts). Our cancellation analysis is exploratory and separate from the original judge study.
- Sierra Research, [τ²-bench](https://github.com/sierra-research/tau2-bench), [original airline runs](https://github.com/sierra-research/tau2-bench/tree/9daa383b5fe51615248e320759c86a9e100ba5fa/data/tau2/results/final), retail [policy](https://github.com/sierra-research/tau2-bench/blob/fc0055dc4e0a316c3f83133267fbd6faaa770992/data/tau2/domains/retail/policy.md#L86-L112) and [cancellation implementation](https://github.com/sierra-research/tau2-bench/blob/fc0055dc4e0a316c3f83133267fbd6faaa770992/src/tau2/domains/retail/tools.py#L159-L205).
- [MIT notices for the source projects](NOTICE.txt) · [Repository license](../../LICENSE)
