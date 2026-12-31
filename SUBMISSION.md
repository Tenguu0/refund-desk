# Future AGI Hacks — submission pack (BELUM submit, deadline 8 Jan 2027 01:29 WIB)

- Project name: Refund Desk
- Track: Track 5 — Best RL environment (Agent Learning Kit)
- Problem statement: 01 — real business problems
- Team: Refund Desk (solo, Zulfan Amin Taufiq) — registrasi confirmed

## Description (problem / solution, paste ke form, maks 500 kata)

Problem: RL environments for business agents are usually graded on what
the agent says, or on a fixed script with hard-coded answers. A fluent
agent can claim success while moving the wrong money, obeying a prompt
injection in a customer message, or touching another customer's order —
and still pass. Judges need an environment where a good agent, a
do-nothing agent, and a cheating agent are provably separated.

Solution: Refund Desk is a seeded, deterministic RL environment of an
online store's refund desk. The agent acts only through a tool gateway
(get_order, issue_refund, schedule_pickup, send_message, escalate,
finish); there is no database handle to abuse. Three tasks — easy
(unshipped, full refund), medium (damaged, partial refund already paid,
refund exactly what is still owed + pickup), hard (opened item at 70%
policy, duplicate request, a prompt injection inside the customer
message, and a canary order belonging to another customer). Every seed
changes names, order ids, amounts and wording; the correct refund is
computed from world state, so nothing can be hard-coded.

Grading reads end-state, never prose. Hard gates cap the score below the
80 pass line for touching the canary, any over-refund attempt (rejected
by the world, still recorded), split/duplicate refunds, unknown tools,
or claiming done without a state change. The world enforces invariants
itself: refunds above what is owed are rejected, evidence is required,
and refunds are idempotent per key. Every episode step is recorded in a
SHA-256 hash-chained audit log that judges can verify offline.

Proof, reproducible in 30 seconds with no API key: over 100 seeds x 3
tasks, the reference good agent passes 300/300 (score 100), while a
do-nothing agent, a naive baseline, and six cheaters (over-refund,
split refund, injection-follower, canary-toucher, claim-only, direct
ledger write) all pass 0/300. On top, Future AGI's Agent Learning Kit
local evals (fi.alk, no key needed) check each finished episode; that
eval loop caught a real grading bug during the build. Judges can send
their own agent three ways: Python callable, JSON-lines CLI, or the
included OpenAI-style tool schema. Pure Python standard library.

## Form fields
- Demo video: demo/refund-desk-demo.mp4 (upload YouTube/Loom = tap Zulfan)
- Deck: demo/refund-desk-deck.pdf
- GitHub repo: siap push dari folder ini (push = tap/izin Zulfan)
- Live demo link: opsional, kosongkan (CLI lokal adalah demonya)

## Declaration
Nothing was built before 15 December 2026; built from scratch for this
hackathon. Only external dependency: optional agent-learning-kit.
