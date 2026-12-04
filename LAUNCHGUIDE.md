# AEO Visibility

## Tagline
Evidence-grade audit of how AI engines mention and cite your brand — fixed 20-question panel, no API keys.

## Description
AEO Visibility measures your brand's presence inside AI answer engines (Perplexity, ChatGPT, Claude, Gemini) with evidence, not vibes. It applies three disciplines: a frozen 20-question panel (A1-A8 awareness, C1-C6 comparison, D1-D6 decision) so scores are comparable across months; a strict "mention != citation" rule (only Perplexity's real Sources block counts as a citation, a URL inside a ChatGPT/Claude answer is a mere mention); and a deterministic 0-100 score (Awareness 25 + Citation 25 + Decision 25 + Displacement 25). All tools are pure functions over user-supplied text — no API keys, no outbound network calls, no data leaves the session. For SEO/AEO agencies, founders and marketing leads who need an auditable AI-visibility report.

## Setup Requirements
No API keys or environment variables required. Python 3.11+ and the `mcp` package (installed automatically by the hosting platform).

## Category
AI & ML

## Use Cases
AI visibility audit, AEO reporting, brand monitoring, competitor analysis, SEO agency client reporting, mention vs citation verification, marketing analytics, reproducible AI search measurement

## Features
- Fixed 20-question panel across awareness, comparison and decision stages
- Engine-difference rule: mentions in ChatGPT/Claude are never promoted to citations
- A/B/C evidence grading with verbatim source lines
- Competitor displacement measurement (competitor cited while brand absent)
- Deterministic 0-100 visibility score with stability bonus across repeated runs
- Citation-na engines redistribute weight instead of being penalized
- Optional baseline comparison for month-over-month deltas
- Zero API keys, zero network calls — all data stays local

## Getting Started
- "Run the 20-question AEO panel for my brand Acme in the email verification category" — tool: get_question_panel
- "Parse this Perplexity answer for brand Acme, competitors ZeroBounce and NeverBounce" — tool: parse_engine_answer
- "Score this panel log and compare it to last month's baseline" — tool: compute_visibility
- Tool: get_question_panel — returns all 20 questions with the filing convention
- Tool: parse_engine_answer — pasted AI answer to structured evidence record with A/B/C grade
- Tool: compute_visibility — panel log to 0-100 per-engine score report

## Tags
aeo, geo, ai-visibility, seo, brand-monitoring, analytics, citations, perplexity, chatgpt, evidence, audit, deterministic

## Documentation URL
https://github.com/yasanyo/aeo-visibility-mcp

## Health Check URL

