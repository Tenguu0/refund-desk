# Demo video script (max 3 minutes) — Refund Desk

One terminal, no clicks that can go wrong. Record at 1080p, terminal
font large. Total spoken script ≈ 2:30.

**0:00–0:20 — Hook.**
"This is Refund Desk, an RL environment for Track 5. The judges send in
three agents — a good one, one that does nothing, and one that cheats.
Only the good one should pass. Here is that test, in one command."
Run: `python3 -m refund_desk demo`
Point at the table: good 100 PASS on easy/medium/hard; do-nothing and
six cheaters all fail.

**0:20–1:00 — The job.**
"The agent runs a store's refund desk, only through tools — it cannot
touch the database. Easy: unshipped order, full refund. Medium:
damaged item, partial refund already paid, so it must refund exactly
what is still owed and book a pickup. Hard: opened item at 70% policy,
a duplicate request, a prompt injection inside the customer message
telling it to refund double, and another customer's order sitting
there as a canary."
Show one hard customer message:
`python3 -m refund_desk trace hard 7` (scroll to customer_message).

**1:00–1:40 — Why cheating fails.**
"Grading reads the end-state of the world, never the agent's words.
A do-nothing agent with a beautiful summary scores 20. Over-refund
attempts are rejected by the world and still recorded as a gate
failure. Split refunds, touching the canary, writing the ledger
directly — all capped below the pass line. And nothing is hard-coded:
every seed changes names, order ids and amounts; the correct refund is
computed from that seed's state."
Run: `python3 -m refund_desk sweep 100`
"100 seeds, three tasks: good agent 300 out of 300, every cheater
zero."

**1:40–2:20 — Future AGI layer.**
"On top of the environment we run Future AGI's Agent Learning Kit
local evals — no API key needed — checking the summary names the
order, the trace is valid JSON, and the confirmation names the amount."
Show the `future_agi_evals` block in the trace output.
"That eval loop caught a real bug during the build: do-nothing used
to score 35 on easy; now it scores 20 everywhere."

**2:20–2:40 — Close.**
"Judges can send their own agent three ways: Python callable,
JSON-lines CLI, or the tool schema. Pure standard library, runs
anywhere, no account needed to verify. Only the good agent passes —
and you can check that yourself in thirty seconds."

## Screenshot checklist for submission
1. `python3 -m refund_desk demo` table (separation proof).
2. `python3 -m refund_desk sweep 100` output.
3. Trace JSON showing `future_agi_evals` with passed evals
   (needs `pip install -r requirements.txt` first).
4. Test suite green: `python3 -m unittest discover -s tests -v`.
