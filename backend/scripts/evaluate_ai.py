"""Measure the AI recommendation feature on a labelled test set (rubric C3: "a measured result").

    cd backend
    python scripts/evaluate_ai.py --mode rules   # backup rules only, works offline, no key
    python scripts/evaluate_ai.py --mode ai      # the real model; needs OPENROUTER_API_KEY in backend/.env

What it measures (18 test cases in eval/recommendation_test_set.json; 12 "exact" + 6 "synonyms"):
  - top-3 hit rate     : share of cases where at least one of the top 3 picks is relevant
  - top-3 precision    : relevant picks in the top 3 / min(3, number of relevant items)
  - valid output rate  : share of AI answers that passed our checks (ai/validation.py)
  - fallback rate      : share of cases answered by the backup rules instead of the AI
  - response time      : average and p95, in milliseconds

The free model allows 20 requests/minute and 50/day, so --mode ai waits 3.5 s between
calls and uses 18 requests in total. Results are saved to eval/results/<mode>.md and .json.
"""
import argparse
import json
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.ai import fallback  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.monitoring.metrics import p95  # noqa: E402
from app.services import ai_service  # noqa: E402


def run(mode: str) -> dict:
    data = json.loads((BACKEND / "eval" / "recommendation_test_set.json").read_text())
    if mode == "ai":
        client = ai_service.default_client()
        if client is None:
            sys.exit("AI is not configured: set AI_PROVIDER=openrouter and OPENROUTER_API_KEY in backend/.env")
    rows = []
    for i, case in enumerate(data["cases"]):
        started = time.perf_counter()
        if mode == "ai":
            result = ai_service.recommend(case["profile"], data["candidates"], limit=3, client=client)
        else:  # the backup rules alone, exactly what users get when the AI is unavailable
            result = {"provider": "rules", "fallback_reason": None,
                      "items": fallback.recommend(case["profile"], data["candidates"], 3)}
        ms = (time.perf_counter() - started) * 1000
        relevant = {tuple(x) for x in case["relevant"]}
        top3 = [(item["type"], item["id"]) for item in result["items"][:3]]
        hits = sum(1 for key in top3 if key in relevant)
        rows.append({"case": case["name"], "kind": case["kind"], "provider": result["provider"], "fallback_reason": result["fallback_reason"],
                     "top3": top3, "hits": hits, "hit": hits > 0,
                     "precision": hits / min(3, len(relevant)), "ms": round(ms)})
        print(f"{i + 1:2}. {case['name']:<28} {result['provider']:<5} hits={hits} {round(ms):>6} ms")
        if mode == "ai" and i < len(data["cases"]) - 1:
            time.sleep(3.5)  # stay under 20 requests per minute

    ai_rows = [r for r in rows if r["provider"] == "ai"]
    by_kind = {kind: round(100 * statistics.mean(r["precision"] for r in rows if r["kind"] == kind), 1)
               for kind in ("exact", "synonyms")}
    times = [r["ms"] for r in rows]
    return {
        "mode": mode, "model": settings.ai_model if mode == "ai" else "backup rules",
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"), "cases": len(rows),
        "top3_hit_rate": round(100 * sum(r["hit"] for r in rows) / len(rows), 1),
        "top3_precision": round(100 * statistics.mean(r["precision"] for r in rows), 1),
        "precision_exact": by_kind["exact"], "precision_synonyms": by_kind["synonyms"],
        "valid_output_rate": round(100 * len(ai_rows) / len(rows), 1) if mode == "ai" else None,
        "fallback_rate": round(100 * (len(rows) - len(ai_rows)) / len(rows), 1) if mode == "ai" else None,
        "avg_ms": round(statistics.mean(times)), "p95_ms": round(p95(times)),
        "rows": rows,
    }


def to_markdown(r: dict) -> str:
    lines = [f"# AI evaluation: {r['mode']} mode", "",
             f"Model: `{r['model']}` · date: {r['date']} · test cases: {r['cases']}", "",
             "| Metric | Result |", "|---|---|",
             f"| Top-3 hit rate | {r['top3_hit_rate']}% |",
             f"| Top-3 precision (all cases) | {r['top3_precision']}% |",
             f"| Top-3 precision, 'exact' cases | {r['precision_exact']}% |",
             f"| Top-3 precision, 'synonyms' cases | {r['precision_synonyms']}% |"]
    if r["mode"] == "ai":
        lines += [f"| Valid output rate (passed our checks) | {r['valid_output_rate']}% |",
                  f"| Fallback rate | {r['fallback_rate']}% |"]
    lines += [f"| Average response time | {r['avg_ms']} ms |", f"| p95 response time | {r['p95_ms']} ms |", "",
              "| Case | Kind | Answered by | Relevant in top 3 | Time (ms) |", "|---|---|---|---|---|"]
    lines += [f"| {x['case']} | {x['kind']} | {x['provider']}{' (' + x['fallback_reason'] + ')' if x['fallback_reason'] else ''} "
              f"| {x['hits']} | {x['ms']} |" for x in r["rows"]]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mode", choices=["rules", "ai"], default="rules")
    args = parser.parse_args()
    result = run(args.mode)
    out = BACKEND / "eval" / "results"
    out.mkdir(exist_ok=True)
    (out / f"{args.mode}.json").write_text(json.dumps(result, indent=2))
    (out / f"{args.mode}.md").write_text(to_markdown(result))
    print("\n" + to_markdown(result).split("\n\n| Case")[0])
    print(f"Saved to eval/results/{args.mode}.md")


if __name__ == "__main__":
    main()
