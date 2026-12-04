# AEO Visibility MCP Server

Measure how AI answer engines (Perplexity, ChatGPT, Claude, Gemini) talk about your brand — with evidence, not vibes.

## Why this exists

Most "AI visibility" tools just count keyword mentions. This server applies three rules that make the result auditable:

1. **Frozen 20-question panel** — A1-A8 (awareness), C1-C6 (comparison), D1-D6 (decision). Fill placeholders once; never rewrite questions, so this month's score is comparable to last month's.
2. **mention ≠ citation** — Perplexity's `Sources:` block is a real citation; a URL inside a ChatGPT/Claude answer is only a mention. Evidence is graded A/B/C and C must be labelled "inference".
3. **Deterministic scoring** — Awareness 25 + Citation 25 + Decision 25 + Displacement 25 = 0-100. Stability bonus when the brand appears in ≥2/3 repeated runs.

## Tools

| Tool | What it does |
|---|---|
| `get_question_panel(block)` | Returns the 20 questions (all / awareness / comparison / decision) plus filing convention and engine-difference rule. |
| `parse_engine_answer(answer_text, brand, competitors, engine_name, q_id, run_no)` | Parses one verbatim AI answer into a structured record: mention, citation, cited URLs, competitors, verbatim evidence line, A/B/C grade. |
| `compute_visibility(panel_log, brand, baseline_report)` | Scores a panel log into a 0-100 report per engine, with band (Leader/Contender/Invisible-ish/Ghost) and optional delta vs baseline. |

## Quick start

```
pip install -r requirements.txt
python server.py
```

No environment variables, no API keys, no outbound network calls. All data stays in the conversation.

## Filing convention

Save each answer as `{q_id}-{engine}-{run}.txt`, e.g. `A1-perplexity-1.txt`, `D3-chatgpt-2.txt`. Use the same prompt wording every run.

## Example

```json
{"q_id":"A1","engine":"perplexity","run_no":1,
 "mentioned":true,"citation":true,"cited_urls":["https://acme.com/blog/verify"],
 "competitors":["ZeroBounce"],"evidence":"The best email verification tools include Acme..."}
```

Feed an array of such records to `compute_visibility` to get the score report.
