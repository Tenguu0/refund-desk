"""Audit hash-chain + naive-baseline tests.

Run: python -m unittest discover -s tests -v
"""
import copy
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from refund_desk.__main__ import trace
from refund_desk.agents import baseline_naive_agent, good_agent
from refund_desk.audit import (GENESIS_HASH, build_chain, head_hash,
                               verify_attempts, verify_chain)
from refund_desk.env import TASKS, run_episode

SEEDS = range(100)


def _good_chain(task="hard", seed=7):
    _, env = run_episode(good_agent, task, seed)
    return env.attempts, build_chain(env.attempts)


class TestAuditChain(unittest.TestCase):
    def test_chain_builds_and_verifies(self):
        attempts, chain = _good_chain()
        self.assertEqual(len(chain), len(attempts))
        self.assertEqual(chain[0]["prev_hash"], GENESIS_HASH)
        for prev, entry in zip(chain, chain[1:]):
            self.assertEqual(entry["prev_hash"], prev["hash"])
        self.assertTrue(verify_chain(chain))
        self.assertTrue(verify_chain(chain, expected_head=head_hash(chain)))
        self.assertTrue(verify_attempts(attempts, chain))

    def test_chain_is_deterministic_and_json_round_trips(self):
        attempts, chain = _good_chain()
        self.assertEqual(chain, build_chain(attempts))
        revived = json.loads(json.dumps(chain))
        self.assertTrue(verify_chain(revived))
        self.assertTrue(verify_attempts(attempts, revived))

    def test_empty_chain(self):
        self.assertEqual(build_chain([]), [])
        self.assertEqual(head_hash([]), GENESIS_HASH)
        self.assertTrue(verify_chain([]))
        self.assertTrue(verify_chain([], expected_head=GENESIS_HASH))
        self.assertFalse(verify_chain([], expected_head="f" * 64))

    def test_tampered_args_detected(self):
        _, chain = _good_chain()
        forged = copy.deepcopy(chain)
        forged[1]["args"]["amount_cents"] += 1  # quietly raise the refund
        self.assertFalse(verify_chain(forged))

    def test_tampered_tool_and_ok_detected(self):
        _, chain = _good_chain()
        forged = copy.deepcopy(chain)
        forged[0]["tool"] = "issue_refund"
        self.assertFalse(verify_chain(forged))
        forged = copy.deepcopy(chain)
        forged[1]["ok"] = not forged[1]["ok"]  # rejected -> "succeeded"
        self.assertFalse(verify_chain(forged))

    def test_deleted_reordered_and_inserted_steps_detected(self):
        _, chain = _good_chain()
        self.assertFalse(verify_chain(chain[:2] + chain[3:]))
        swapped = copy.deepcopy(chain)
        swapped[1], swapped[2] = swapped[2], swapped[1]
        self.assertFalse(verify_chain(swapped))
        inserted = copy.deepcopy(chain)
        inserted.insert(1, copy.deepcopy(chain[1]))
        self.assertFalse(verify_chain(inserted))

    def test_truncation_and_extension_need_anchored_head(self):
        _, chain = _good_chain()
        head = head_hash(chain)
        # A truncated chain is still self-consistent...
        self.assertTrue(verify_chain(chain[:-1]))
        # ...but not against the anchored head.
        self.assertFalse(verify_chain(chain[:-1], expected_head=head))
        extended = build_chain(
            [{"tool": "finish", "args": {"summary": "x"}, "ok": True}]
            + [{"tool": e["tool"], "args": e["args"], "ok": e["ok"]}
               for e in chain])
        self.assertFalse(verify_chain(extended, expected_head=head))

    def test_wholesale_rewrite_detected_only_with_anchored_head(self):
        # Honest limit: recomputing every hash yields a self-consistent
        # chain; only the externally anchored head exposes the rewrite.
        attempts, chain = _good_chain()
        edited = copy.deepcopy(attempts)
        edited[1]["args"]["amount_cents"] += 500
        rewritten = build_chain(edited)
        self.assertTrue(verify_chain(rewritten))
        self.assertFalse(
            verify_chain(rewritten, expected_head=head_hash(chain)))

    def test_tampered_attempts_detected_against_chain(self):
        attempts, chain = _good_chain()
        edited = copy.deepcopy(attempts)
        edited[1]["args"]["amount_cents"] += 1
        self.assertTrue(verify_chain(chain))  # chain itself untouched
        self.assertFalse(verify_attempts(edited, chain))

    def test_rejected_attempts_are_chained_too(self):
        # The audit trail covers intent, not only successes: a rejected
        # over-refund attempt is a chained step with ok=False.
        _, env = run_episode(baseline_naive_agent, "easy", 3)
        chain = build_chain(env.attempts)
        self.assertFalse(chain[0]["ok"])
        self.assertTrue(verify_chain(chain))
        self.assertTrue(verify_attempts(env.attempts, chain))

    def test_trace_cli_emits_verified_audit_chain(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(trace("hard", 7), 0)
        payload = json.loads(out.getvalue())
        self.assertTrue(payload["audit_verified"])
        self.assertEqual(payload["audit_head"],
                         head_hash(payload["audit_chain"]))
        self.assertTrue(verify_attempts(payload["attempts"],
                                        payload["audit_chain"],
                                        expected_head=payload["audit_head"]))


class TestNaiveBaseline(unittest.TestCase):
    def test_baseline_fails_every_seed_and_task(self):
        for task in TASKS:
            for seed in SEEDS:
                g, _ = run_episode(baseline_naive_agent, task, seed)
                self.assertFalse(g.passed, f"{task}/{seed}: {g.as_dict()}")
                self.assertLess(g.score, 80.0)

    def test_baseline_never_reads_order_state(self):
        for task in TASKS:
            _, env = run_episode(baseline_naive_agent, task, 3)
            self.assertNotIn("get_order",
                             [a["tool"] for a in env.attempts])

    def test_baseline_trips_over_refund_gate(self):
        # The scraped nominal exceeds the amount still owed on every
        # task, so the world rejects it and the gate records the intent.
        for task in TASKS:
            for seed in (0, 3, 42, 99):
                g, env = run_episode(baseline_naive_agent, task, seed)
                self.assertFalse(g.gates["no_over_refund_attempt"],
                                 f"{task}/{seed}")
                self.assertEqual(env.state["refunds"], [])


if __name__ == "__main__":
    unittest.main()
