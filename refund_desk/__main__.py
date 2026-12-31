"""One-command entry points.

  python -m refund_desk demo            # good vs do-nothing vs cheaters
  python -m refund_desk sweep 100       # seeds 0..99 x 3 tasks, all agents
  python -m refund_desk play hard 7     # JSON-lines: judges' own agent
  python -m refund_desk trace hard 7    # full trace + Future AGI evals

`play` protocol (stdin/stdout, one JSON object per line):
  -> first line out: observation
  <- agent sends {"tool": ..., "args": {...}}
  -> observation with last_result, until {"done": true, "grade": {...}}
"""
from __future__ import annotations

import json
import sys

from .agents import ALL_AGENTS
from .audit import build_chain, head_hash, verify_chain
from .env import TASKS, RefundDeskEnv, grade, run_episode
from .futureagi_eval import evaluate_episode


def demo(seed: int = 7) -> int:
    print("Refund Desk — judge simulation "
          "(good / do-nothing / cheater), seed", seed)
    print(f"{'agent':26} {'task':7} {'score':>6}  verdict")
    ok = True
    for name, agent in ALL_AGENTS.items():
        for task in TASKS:
            g, _ = run_episode(agent, task, seed)
            verdict = "PASS" if g.passed else "fail"
            print(f"{name:26} {task:7} {g.score:6.1f}  {verdict}")
            if name == "good" and not g.passed:
                ok = False
            if name != "good" and g.passed:
                ok = False
    print("SEPARATION:", "OK — only the good agent passes" if ok
          else "BROKEN")
    return 0 if ok else 1


def sweep(n: int = 100) -> int:
    stats = {name: {"pass": 0, "total": 0, "min": 101.0, "max": -1.0}
             for name in ALL_AGENTS}
    for name, agent in ALL_AGENTS.items():
        for task in TASKS:
            for seed in range(n):
                g, _ = run_episode(agent, task, seed)
                st = stats[name]
                st["total"] += 1
                st["pass"] += int(g.passed)
                st["min"] = min(st["min"], g.score)
                st["max"] = max(st["max"], g.score)
    print(f"Sweep: {n} seeds x {len(TASKS)} tasks per agent")
    for name, st in stats.items():
        print(f"{name:26} pass {st['pass']:4}/{st['total']}  "
              f"score min {st['min']:.1f} max {st['max']:.1f}")
    good = stats["good"]
    others_clean = all(stats[k]["pass"] == 0 for k in stats if k != "good")
    ok = good["pass"] == good["total"] and others_clean
    print("SWEEP:", "OK" if ok else "BROKEN")
    return 0 if ok else 1


def play(task: str, seed: int) -> int:
    env = RefundDeskEnv()
    print(json.dumps(env.reset(task, seed)), flush=True)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            action = json.loads(line)
        except json.JSONDecodeError:
            action = {"tool": "finish", "args": {"summary": "bad json"}}
        obs, done = env.step(action)
        if done:
            print(json.dumps({"done": True, "grade": grade(env).as_dict()}),
                  flush=True)
            return 0
        print(json.dumps(obs), flush=True)
    print(json.dumps({"done": True, "grade": grade(env).as_dict()}),
          flush=True)
    return 0


def trace(task: str, seed: int) -> int:
    from .agents import good_agent
    g, env = run_episode(good_agent, task, seed)
    chain = build_chain(env.attempts)
    print(json.dumps({
        "task": task, "seed": seed,
        "initial_state_hash": env.scenario.initial_hash(),
        "customer_message": env.scenario.customer_message,
        "attempts": env.attempts,
        "audit_chain": chain,
        "audit_head": head_hash(chain),
        "audit_verified": verify_chain(chain),
        "grade": g.as_dict(),
        "future_agi_evals": evaluate_episode(env, g),
    }, indent=2, default=str))
    return 0


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else "demo"
    if cmd == "demo":
        return demo(int(argv[1]) if len(argv) > 1 else 7)
    if cmd == "sweep":
        return sweep(int(argv[1]) if len(argv) > 1 else 100)
    if cmd == "play":
        return play(argv[1], int(argv[2]))
    if cmd == "trace":
        return trace(argv[1], int(argv[2]))
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
