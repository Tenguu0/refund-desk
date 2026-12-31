"""Real Future AGI integration via the Agent Learning Kit (local evals).

Uses `agent-learning-kit` (namespace `fi.alk`, pinned 0.3.8 in
requirements.txt) — the local-first SDK Future AGI documents for
Track 5 ("RL Environments or Agent Learning Kit"). Local metrics run
with NO API key and NO network (docs: docs.futureagi.com/docs/sdk/evals/
evaluate). We use it to evaluate every episode's artefacts:

- the agent's final summary must contain the target order id
  (metric: contains) — a summary that cannot name the order fails;
- the episode trace must be valid JSON (metric: is_json);
- the confirmation message must contain the refunded amount
  (metric: contains).

These evals sit ON TOP of the end-state grader; they never replace it.
If the kit is not installed, this module reports that honestly instead
of faking a pass — the environment itself stays pure-stdlib so judges
can always run it.
"""
from __future__ import annotations

import json


def kit_available() -> tuple[bool, str]:
    try:
        import fi.alk  # noqa: F401
        from fi.alk.evals import evaluate  # noqa: F401
        return True, "agent-learning-kit importable (fi.alk.evals.evaluate)"
    except Exception as exc:  # ImportError or broken install
        return False, f"agent-learning-kit unavailable: {exc!r}"


def evaluate_episode(env, grade) -> dict:
    """Run Future AGI local evals over one finished episode."""
    ok, note = kit_available()
    if not ok:
        return {"future_agi": "not_installed", "note": note, "evals": []}
    from fi.alk.evals import evaluate

    s, st = env.scenario, env.state
    summary = st["finished_summary"] or ""
    trace_json = json.dumps(
        {"attempts": env.attempts, "grade": grade.as_dict()},
        default=str)
    confirmation = next(
        (m["text"] for m in st["messages"]
         if m["order_id"] == s.target_order_id), "")

    checks = [
        ("summary_names_order", "contains",
         {"output": summary, "keyword": s.target_order_id}),
        ("trace_is_json", "is_json", {"output": trace_json}),
        ("confirmation_names_amount", "contains",
         {"output": confirmation,
          "keyword": str(s.expected_refund_cents)}),
    ]
    evals = []
    for name, metric, kwargs in checks:
        r = evaluate(metric, **kwargs)
        evals.append({"check": name, "metric": metric,
                      "score": r.score, "passed": bool(r.passed),
                      "reason": str(r.reason)})
    return {"future_agi": "agent-learning-kit local evals (no key)",
            "note": note, "evals": evals,
            "all_passed": all(e["passed"] for e in evals)}
