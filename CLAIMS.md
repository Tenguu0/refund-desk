# Claims — Refund Desk

Every claim this project makes, the evidence for it, and how to check.
Claims without a runnable check are labelled as such.

## Verified claims

| Claim | Evidence | Check |
|---|---|---|
| Only the good agent passes: good 300/300, do-nothing 0/300, naive baseline 0/300, six cheaters 0/300 (100 seeds × 3 tasks each) | sweep output, score ranges in README | `python3 -m refund_desk sweep 100` |
| Grading is end-state, never prose: do-nothing scores 20.0 on every task | `null_agent` in sweep; regression test caps it at ≤ 20 | sweep + `test_do_nothing_always_fails_low` |
| Over-refund, canary-touch, split-refund, and unknown-tool attempts each trip their named hard gate | gate assertions per cheater | `test_gate_cheaters_trip_their_gate` |
| The naive baseline (refunds the nominal scraped from the customer message, never reads order state) fails every seed and task, including easy | 0/300, score 5.0; no `get_order` attempt; over-refund gate tripped; zero refunds issued | sweep + `TestNaiveBaseline` |
| Nothing is hard-coded: 100 seeds give 100 distinct world hashes and >90 distinct expected amounts; an unseen seed (987654321) passes for the good agent | anti-hardcode tests | `TestAntiHardcode` |
| Idempotent retries cannot double-pay | same key twice → exactly one refund record | `test_idempotent_refund_does_not_double_pay` |
| Episodes freeze/resume identically | snapshot mid-episode, restore, same final score, still passes | `test_snapshot_restore_mid_episode_same_outcome` |
| Audit chain detects tampering: changed tool/args/ok, deleted/inserted/reordered steps, edits to attempts after chaining | SHA-256 chain in `refund_desk/audit.py` | `TestAuditChain` |
| Audit chain limits are real: a wholesale recomputed rewrite verifies alone and is caught only against an anchored head; truncation likewise | tested failure modes, documented in SAFETY.md | `test_wholesale_rewrite_detected_only_with_anchored_head`, `test_truncation_and_extension_need_anchored_head` |
| Trace CLI emits a verified audit chain | `audit_chain` / `audit_head` / `audit_verified` in trace JSON | `python3 -m refund_desk trace hard 7`, `test_trace_cli_emits_verified_audit_chain` |
| Core needs no install, account, API key, or network (Python 3.10+ stdlib) | imports are stdlib-only outside the optional eval layer | run sweep/tests in a clean checkout |
| Future AGI layer is optional and honest: local Agent Learning Kit evals when installed, `"not_installed"` when not, never faked | `refund_desk/futureagi_eval.py` | `python3 -m refund_desk trace hard 7` with and without `pip install -r requirements.txt` |

Full suite: **24 tests**, all green —
`python3 -m unittest discover -s tests -v`.

## Near-miss: the do-nothing agent that scored 35

During the build, the eval/trace loop caught a real grader bug: an
early version gave the do-nothing agent **35/100 on easy**. The cause
was pickup credit: easy needs no pickup, and the grader awarded the
15 "pickup handled" completion points to any episode where no pickup
was required — including episodes where the agent did nothing at all.
A lazy agent was collecting task-completion credit for a task it never
touched.

The fix: pickup credit now counts only after a real refund has been
issued (`refunded > 0 and (not pickup_required or pickup booked)` in
`refund_desk/env.py`). The do-nothing score dropped to **20/100 on
every task**, and `test_do_nothing_always_fails_low` pins it at ≤ 20
across all 100 seeds × 3 tasks so the bug cannot quietly return.

Lesson recorded: partial-credit components must be gated on the state
change they reward, or "did nothing" starts passing as "did the easy
part". The same reasoning is why the confirmation-message points
require the exact order id and exact amount, and why gate failures cap
the total at 40 regardless of component points.

## Non-claims (explicitly not claimed)

- **Not a smart agent.** The reference "good" agent is transparent
  rule-based code that calibrates the grader and proves solvability.
  No LLM performance is claimed or measured.
- **Baseline is not an LLM baseline.** `baseline_naive` is a
  deliberately naive text-extraction agent. It proves the gateway and
  grader reject unvalidated amounts; it says nothing about what a
  real model would score.
- **Not production refund handling.** One job, three task shapes,
  template customer messages (English only), three injection
  templates. Surface variation comes from seeds, not free-form
  language.
- **Audit chain is not tamper-proof** without an externally anchored
  head, and there is no HMAC/signature. See SAFETY.md.
- **No sandbox, no kill switch, no real payments.** Python agents run
  in-process; episodes are simulated, offline, and step-bounded.
- **Future AGI cloud features are not used.** No Observe/Protect/
  Turing/hosted-environment claim; only the local Agent Learning Kit
  evals, and only when installed.
- **Trap Pack was not run blind** by an independent team; see
  TRAP-PACK.md for coverage limits.
