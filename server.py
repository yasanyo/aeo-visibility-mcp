#!/usr/bin/env python3
"""AEO Visibility MCP server.

Deterministic tools for measuring how a brand shows up inside AI answers:
  - get_question_panel     : the reproducible 20-question panel
  - parse_engine_answer    : pasted answer -> structured evidence record
  - compute_visibility     : panel log -> 0-100 AI visibility score report

No API keys. No network calls. Pure functions over user-supplied text.
"""
import os
import json
from mcp.server.fastmcp import FastMCP

import engine

import os

# Cloud-run hosts must bind 0.0.0.0 (default 127.0.0.1 is unreachable from
# outside the container) and listen on 8080 (the platform's startup probe).
mcp = FastMCP(
    "AEO Visibility",
    instructions=(
        "Evidence-grade audit of how AI engines (Perplexity / ChatGPT / Claude) "
        "mention and cite your brand. Reproducible 20-question panel, A/B/C "
        "evidence grading, competitor displacement, and a 0-100 visibility score."
    ),
    host="0.0.0.0",
    port=int(os.environ.get("PORT", "8080")),
    streamable_http_path="/",  # root endpoint — avoids path-merge 404 on MCP SDK v1
)


@mcp.tool()
def get_question_panel(block: str = "all") -> str:
    """Return the fixed 20-question AEO panel.

    Args:
        block: 'all', 'awareness' (A1-A8), 'comparison' (C1-C6),
               or 'decision' (D1-D6).

    The wording is frozen on purpose: fill the {placeholders} once, then reuse
    the exact questions every month so scores stay comparable.
    """
    block = (block or "all").lower()
    items = engine.PANEL if block == "all" else [
        q for q in engine.PANEL if q["block"] == block
    ]
    return json.dumps({
        "count": len(items),
        "questions": items,
        "filing_convention": engine.FILE_CONVENTION,
        "engine_difference_rule": (
            "Perplexity returns a real Sources block -> a brand-domain URL there "
            "counts as a citation. A URL inside a ChatGPT/Claude answer is only a "
            "mention, not a citation. Never promote mention to citation."
        ),
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def parse_engine_answer(
    answer_text: str,
    brand: str,
    competitors: str = "",
    engine_name: str = "unknown",
    q_id: str = "A0",
    run_no: int = 1,
) -> str:
    """Parse one pasted AI answer into a panel-log record (deterministic).

    Args:
        answer_text: full verbatim answer from the AI engine (no editing)
        brand: brand name to look for
        competitors: comma-separated competitor names
        engine_name: perplexity / chatgpt / claude / gemini / other
        q_id: question id from the panel (A1..A8, C1..C6, D1..D6)
        run_no: 1-based repetition number for stability scoring

    Returns JSON with mentioned, citation, cited_urls, competitors, evidence
    (verbatim line), and a derived evidence_grade A/B/C.
    """
    if not answer_text or not answer_text.strip():
        return json.dumps({"error": "answer_text is empty"}, ensure_ascii=False)
    if not brand or not brand.strip():
        return json.dumps({"error": "brand is required"}, ensure_ascii=False)

    comps = [c.strip() for c in (competitors or "").split(",") if c.strip()]
    rec = engine.parse_answer(answer_text, brand.strip(), comps)

    # Engine-difference rule (the core AEO discipline):
    # only Perplexity-style engines expose a real Sources block with citable
    # URLs. A URL appearing inside a ChatGPT/Claude/Gemini answer is a mere
    # mention. Never promote it to a citation.
    name = (engine_name or "unknown").lower()
    has_sources = bool(engine.CITATION_HINTS.search(answer_text))
    if rec["citation"] and not (name == "perplexity" and has_sources):
        rec["citation"] = False
        rec["urls_seen_not_cited"] = rec.pop("cited_urls")
        rec["citation_demotion_reason"] = (
            f"{name or 'unknown'} answers do not expose a verifiable Sources block"
        )

    rec.update({
        "q_id": q_id,
        "engine": engine_name,
        "run_no": run_no,
    })
    # Evidence grade: A = verbatim + brand-domain URL; B = verbatim mention only;
    # C = competitor-only signal (inference, must be labelled as such).
    if rec["citation"] and rec["evidence"]:
        rec["evidence_grade"] = "A"
    elif rec["mentioned"] or rec["evidence"]:
        rec["evidence_grade"] = "B"
    elif rec["competitors"]:
        rec["evidence_grade"] = "C"
    else:
        rec["evidence_grade"] = "none"
    rec["citation_rule_applied"] = "mention != citation"
    return json.dumps(rec, ensure_ascii=False, indent=2)


@mcp.tool()
def compute_visibility(
    panel_log: str,
    brand: str = "client",
    baseline_report: str = "",
) -> str:
    """Compute a 0-100 AI visibility score report from a panel log.

    Args:
        panel_log: JSON string of a list of records (or dict of lists), each
                   with q_id, engine, mentioned, citation, competitors, etc.
        brand: label for the report
        baseline_report: optional previous report JSON for delta comparison

    Score = Awareness 25 + Citation 25 + Decision 25 + Displacement 25.
    Engines that explicitly log citation_na redistribute citation weight to
    awareness. Reports warn when an engine is missing an A or D block.
    """
    try:
        log = json.loads(panel_log)
    except (TypeError, ValueError) as exc:
        return json.dumps({"error": f"panel_log is not valid JSON: {exc}"}, ensure_ascii=False)
    if not isinstance(log, (list, dict)):
        return json.dumps({"error": "panel_log must be a JSON list or object"}, ensure_ascii=False)

    baseline = None
    if baseline_report:
        try:
            baseline = json.loads(baseline_report)
        except (TypeError, ValueError):
            baseline = None

    report = engine.build_report(log, brand, baseline)
    return json.dumps(report, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    # host/port are constructor settings in MCP SDK v1; run() takes only transport.
    mcp.run(transport=os.environ.get("MCP_TRANSPORT", "streamable-http"))
