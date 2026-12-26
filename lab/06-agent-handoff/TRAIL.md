# Who breaks a deadlock?

**A list kept its length while a decision changed.** Gemini and DeepSeek each listed seven reasons to involve a human. Only Gemini's list included agent deadlock. DeepSeek moved that decision into a separate rule with a narrower human fallback.

This is secondary evidence from [one self-reported experiment](https://github.com/babeaver88/multi-agent/tree/448c09ba6e2a3c09250cf382822dacf0c1e3cc11). A human [carried the work between chats][route]. The four labels below follow the archive. The exports cannot independently establish model identity, complete inputs or why the rule changed.

## Follow one decision

| Stage | Who gets to decide? |
| --- | --- |
| Claude | The [draft][draft] gives a human five reasons to intervene, including deadlock. [Question e][questions] explicitly invites a way to break ties with less human involvement. |
| Gemini | Gemini [repeats all five and adds two][repeat]. After one critique, the [highest-scoring agent on that task type][conditional] could resolve a blocking technical or architectural tie, subject to human escalation. The [closing summary][ratification] still calls for human ratification on deadlock. Which rule takes priority remains unclear. |
| DeepSeek | The [new list][inventory] retains four original triggers and both additions. It adds a human decision when context limits would force dissent out of the record. A [separate rule][split] keeps calibration for formatting and uses a benchmark covering [three dimensions][dimensions] for factual, logical or design disputes. If that test has yet to run, a human decides. |
| ChatGPT | The reply [picks up the scoring rule][excerpt] and [argues for provisional authority][alternative] based on evidence specific to the disagreement. For architecture it suggests testing designs against requirements. Its [proposed amendment][status] rejects universal authority based on a benchmark. Ratification remains open. |

## What actually crossed the boundary?

- Claude sent [seven lettered questions][questions]. Gemini supplied [seven matching headings][answers]. The labels show coverage of the outline. They cannot tell us whether the rule kept its meaning.
- Gemini's [suggested review prompt][prompt] matches [DeepSeek's opening prompt][copied] exactly, including the quotation marks. All 519 characters match. This establishes a shared passage in the two files.
- DeepSeek's [suggested message][forward] described a full history. ChatGPT [reported receiving two exports][inputs] from Gemini and DeepSeek, without the original Qwen conversation or the complete Claude exchange. The archive leaves the cause of that gap open.

The revisions could reflect deliberate critique. To test continuity, ask the next agent who decides a blocking design dispute when the benchmark has already run. Record the answer alongside the earlier rule and flag any proposed change for review.

**En español** · La lista sigue teniendo siete motivos, pero cambia quién puede resolver un bloqueo. Al pasar la tarea, deja claro cuándo debe intervenir una persona.

## Verify offline

From this directory, run `python3 trail.py --check` or simply `python3 trail.py`. The script checks the frozen [index](trail.json) against its embedded SHA-256 digest, verifies the report links and displays stored counts. The index includes file paths, file and passage digests, measurements and interpretive labels. This check needs no chat files.

To recompute the counts, run `python3 trail.py --raw /path/to/checkout` with a local copy of the [pinned revision](https://github.com/babeaver88/multi-agent/tree/448c09ba6e2a3c09250cf382822dacf0c1e3cc11). Preserve the original bytes. The script verifies four files and 17 passages, checks the text markers and repeats the counts. Each passage spans inclusive LF-delimited lines, excluding the final line break. Classifications are editorial judgments. Neither command contacts a provider.

The [source license](https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/LICENSE) covers software and associated documentation. This study links to the exports and includes no transcripts.

[route]: https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/archive/raw-transcripts/chat_Claude.txt#L1-L3
[draft]: https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/archive/raw-transcripts/chat_Claude.txt#L62-L63
[questions]: https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/archive/raw-transcripts/chat_Claude.txt#L73-L83
[answers]: https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/archive/raw-transcripts/Gemini_Chat_p1.txt#L1-L46
[repeat]: https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/archive/raw-transcripts/Gemini_Chat_p1.txt#L31-L34
[conditional]: https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/archive/raw-transcripts/Gemini_Chat_p1.txt#L41
[prompt]: https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/archive/raw-transcripts/Gemini_Chat_p1.txt#L66
[ratification]: https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/archive/raw-transcripts/Gemini_Chat_p1.txt#L81-L84
[copied]: https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/archive/raw-transcripts/deepseek_p1.txt#L3
[dimensions]: https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/archive/raw-transcripts/deepseek_p1.txt#L228-L230
[split]: https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/archive/raw-transcripts/deepseek_p1.txt#L248
[inventory]: https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/archive/raw-transcripts/deepseek_p1.txt#L253-L257
[forward]: https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/archive/raw-transcripts/deepseek_p1.txt#L271-L273
[inputs]: https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/archive/raw-transcripts/chatgpt_p1.txt#L3-L9
[excerpt]: https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/archive/raw-transcripts/chatgpt_p1.txt#L23
[alternative]: https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/archive/raw-transcripts/chatgpt_p1.txt#L43-L53
[status]: https://github.com/babeaver88/multi-agent/blob/448c09ba6e2a3c09250cf382822dacf0c1e3cc11/archive/raw-transcripts/chatgpt_p1.txt#L313-L328
