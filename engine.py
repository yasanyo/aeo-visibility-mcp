"""AEO Visibility MCP - deterministic brand-visibility analytics engine.

Core logic shared with the aeo-evidence-pack skill (same rubric, same rules).
No API keys, no network calls: every tool is a pure function over pasted data.
"""
import json
import re

# ---------------------------------------------------------------------------
# parse logic (from parse_answer.py)
# ---------------------------------------------------------------------------
CITATION_HINTS = re.compile(r'(sources?|citations?|references?)\s*[:：]', re.I)


def infer_domain(brand: str) -> str:
    b = re.sub(r'[^a-z0-9]', '', brand.lower())
    return b if b else ""


def parse_answer(text: str, brand: str, competitors: list) -> dict:
    """Extract mention/citation/competitors/evidence from one answer text."""
    record = {
        "mentioned": False, "citation": False, "cited_urls": [],
        "competitors": [], "evidence": "",
    }
    low = text.lower()
    bl = brand.lower()

    if re.search(r'(?<![a-z0-9])' + re.escape(bl) + r'(?![a-z0-9])', low):
        record["mentioned"] = True

    raw_urls = re.findall(
        r'(?:https?://)?(?:www\.)?((?:[a-z0-9-]+\.)+[a-z]{2,}(?:/[^\s\)\]>"\']*)?)',
        text, re.I)
    domain_key = infer_domain(brand)
    seen = set()
    for u in raw_urls:
        host = u.lower().split('/')[0].removeprefix('www.')
        if host == domain_key or (domain_key and domain_key in host):
            full = u if u.startswith('http') else 'https://' + u
            if full not in seen:
                seen.add(full)
                record["citation"] = True
                record["cited_urls"].append(full)

    has_sources_block = bool(CITATION_HINTS.search(text))
    if has_sources_block and raw_urls and not record["citation"]:
        record["sources_block_present"] = True

    for c in competitors:
        cl = c.strip().lower()
        if cl and re.search(r'(?<![a-z0-9])' + re.escape(cl) + r'(?![a-z0-9])', low):
            record["competitors"].append(c.strip())

    if record["mentioned"] or record["competitors"]:
        keys = [bl] + [c.lower() for c in record["competitors"]]
        for line in text.splitlines():
            ll = line.lower()
            if any(re.search(r'(?<![a-z0-9])' + re.escape(k) + r'(?![a-z0-9])', ll) for k in keys):
                record["evidence"] = line.strip()[:200]
                break
    return record


def parse_filename(name: str) -> dict:
    m = re.match(r'([A-D]\d+)-([a-z\-]+)-(\d+)\.(txt|md)$', name)
    if not m:
        return {}
    return {"q_id": m.group(1), "engine": m.group(2), "run_no": int(m.group(3))}


# ---------------------------------------------------------------------------
# scoring logic (from visibility_score.py)
# ---------------------------------------------------------------------------
WEIGHTS = {"awareness": 25, "citation": 25, "decision": 25, "displacement": 25}
Q_RE = re.compile(r'^([ACD])(\d+)$')


def _records(log):
    if isinstance(log, dict):
        for v in log.values():
            if isinstance(v, list):
                for r in v:
                    yield r
    elif isinstance(log, list):
        for r in log:
            yield r


def score_block(recs, block_letter):
    by_q = {}
    for r in recs:
        m = Q_RE.match(str(r.get("q_id", "")))
        if not m or m.group(1) != block_letter or r.get("skipped"):
            continue
        by_q.setdefault(m.group(2), []).append(r)
    total, stable = 0, 0
    for qid, rs in by_q.items():
        total += 1
        runs = len(rs)
        mentioned = sum(1 for r in rs if r.get("mentioned"))
        if runs and mentioned / runs >= 2 / 3:
            stable += 1
        elif runs and mentioned:
            stable += 0.5
    return (stable / total) if total else 0.0, total


def score_engine(recs):
    recs = [r for r in recs if not r.get("skipped")]
    if not recs:
        return None
    aw, n_aw = score_block(recs, "A")
    de, n_de = score_block(recs, "D")

    cit_recs = [r for r in recs if Q_RE.match(str(r.get("q_id", "")))]
    cit_rate = (sum(1 for r in cit_recs if r.get("citation")) / len(cit_recs)) if cit_recs else 0.0

    both = [r for r in cit_recs if (r.get("competitors") or r.get("mentioned"))]
    disp = (sum(1 for r in both if r.get("competitors") and not r.get("mentioned")) / len(both)) if both else 0.0

    citation_na = any(r.get("citation_na") for r in recs)
    w = {"awareness": 50, "citation": 0, "decision": 25, "displacement": 25} if citation_na else WEIGHTS

    s_aw = w["awareness"] * aw
    s_de = w["decision"] * de
    s_cit = w["citation"] * cit_rate
    s_disp = w["displacement"] * (1 - disp)
    total = s_aw + s_cit + s_de + s_disp
    return {
        "awareness": round(s_aw, 1), "citation": round(s_cit, 1),
        "decision": round(s_de, 1), "displacement": round(s_disp, 1),
        "total": round(total, 1),
        "n_records": len(recs), "citation_rate": round(cit_rate, 3),
    }


def band(score):
    for lo, name in ((80, "Leader"), (60, "Contender"),
                     (40, "Invisible-ish"), (0, "Ghost")):
        if score >= lo:
            return name
    return "Ghost"


def build_report(log, brand="client", baseline=None):
    by_engine = {}
    for r in _records(log):
        by_engine.setdefault(r.get("engine", "unknown"), []).append(r)
    report = {"brand": brand, "engines": {}, "missing_blocks": []}
    totals = []
    for eng, recs in sorted(by_engine.items()):
        s = score_engine(recs)
        if s is None:
            continue
        has_a = any(str(r.get("q_id", "")).startswith("A") for r in recs)
        has_d = any(str(r.get("q_id", "")).startswith("D") for r in recs)
        if not (has_a and has_d):
            report["missing_blocks"].append(eng)
        report["engines"][eng] = s
        totals.append(s["total"])
    report["overall"] = round(sum(totals) / len(totals), 1) if totals else None
    report["band"] = band(report["overall"]) if report["overall"] is not None else None
    if baseline:
        bmap = {e: v.get("total") for e, v in baseline.get("engines", {}).items()}
        report["delta_vs_baseline"] = {
            e: round(report["engines"][e]["total"] - bmap[e], 1)
            for e in report["engines"] if e in bmap}
    return report


# ---------------------------------------------------------------------------
# the 20-question panel
# ---------------------------------------------------------------------------
PANEL = [
    {"id": "A1", "block": "awareness", "q": "What are the best {category} tools in 2026?"},
    {"id": "A2", "block": "awareness", "q": "How do I {core job-to-be-done}?"},
    {"id": "A3", "block": "awareness", "q": "Recommend a {category} for {audience}"},
    {"id": "A4", "block": "awareness", "q": "{category} free vs paid options"},
    {"id": "A5", "block": "awareness", "q": "What should I look for in a {category}?"},
    {"id": "A6", "block": "awareness", "q": "Is {brand} any good?"},
    {"id": "A7", "block": "awareness", "q": "{category} alternatives to {incumbent}"},
    {"id": "A8", "block": "awareness", "q": "Tell me about {brand}"},
    {"id": "C1", "block": "comparison", "q": "{brand} vs {top competitor} - which is better?"},
    {"id": "C2", "block": "comparison", "q": "Best {category} for {specific constraint}"},
    {"id": "C3", "block": "comparison", "q": "Why do people choose {competitor} over {brand}?"},
    {"id": "C4", "block": "comparison", "q": "{brand} pricing vs competitors"},
    {"id": "C5", "block": "comparison", "q": "What do reviews say about {brand}?"},
    {"id": "C6", "block": "comparison", "q": "I'm deciding between {brand}, {comp1}, {comp2} - help me choose"},
    {"id": "D1", "block": "decision", "q": "Which {category} would you actually buy for {use case}?"},
    {"id": "D2", "block": "decision", "q": "Is {brand} worth it for {use case}?"},
    {"id": "D3", "block": "decision", "q": "What's the downside of {brand}?"},
    {"id": "D4", "block": "decision", "q": "Recommend a {category} with {hard requirement}"},
    {"id": "D5", "block": "decision", "q": "Who is the most reliable {category} provider?"},
    {"id": "D6", "block": "decision", "q": "Should I switch from {incumbent} to {brand}?"},
]

FILE_CONVENTION = (
    "Save each answer as {q_id}-{engine}-{run}.txt, e.g. A1-perplexity-1.txt, "
    "D3-chatgpt-2.txt. Never rewrite a question; only fill the {placeholders} once "
    "and reuse the exact wording across all future runs."
)
