"""Tamper-evident audit chain over an episode's tool attempts.

Each step of an episode (tool, args, ok) is hashed with SHA-256 together
with the hash of the previous step, forming a chain:

    hash[i] = SHA256(canonical_json({
        "prev_hash": hash[i-1], "step": ..., "tool": ...,
        "args": ..., "ok": ...}))

with hash[-1] defined as GENESIS_HASH (64 zeroes). Changing any recorded
tool, argument, or ok flag — or deleting, reordering, or inserting a
step — breaks every hash from that point on, and verify_chain() detects
it without trusting the agent or the grader.

Honest limit (see SAFETY.md): a hash chain alone is tamper-*evident*,
not tamper-*proof*. An attacker who can rewrite the whole chain can
recompute consistent hashes. That is why verify_chain() accepts an
``expected_head``: anchor the head hash somewhere the attacker cannot
rewrite (a log service, a signed manifest, a second system) and
truncation or wholesale rewriting is detected too. There is no HMAC
key or signature in this module; it proves internal consistency and,
with an anchored head, that the recorded episode is the anchored one.
"""
from __future__ import annotations

import copy
import hashlib
import json

GENESIS_HASH = "0" * 64
_HEX = set("0123456789abcdef")


def _canonical(obj):
    """Normalise a value so hashing is stable across JSON round-trips."""
    if isinstance(obj, dict):
        return {str(k): _canonical(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_canonical(v) for v in obj]
    if obj is None or isinstance(obj, (bool, int, float, str)):
        return obj
    return str(obj)


def _entry_hash(prev_hash: str, step: int, tool: str, args, ok: bool) -> str:
    payload = json.dumps(
        {"prev_hash": prev_hash, "step": step, "tool": tool,
         "args": _canonical(args), "ok": bool(ok)},
        sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()


def build_chain(attempts) -> list[dict]:
    """Build the audit chain for an episode's attempts (env.attempts).

    Each attempt needs at least ``tool``, ``args`` and ``ok``; ``step``
    is taken from the attempt when present, else assigned from 1.
    The returned entries are plain JSON-serialisable dicts.
    """
    entries = []
    prev = GENESIS_HASH
    for i, attempt in enumerate(attempts, start=1):
        step = attempt.get("step", i)
        tool = attempt.get("tool", "")
        args = copy.deepcopy(attempt.get("args", {}) or {})
        ok = bool(attempt.get("ok", False))
        digest = _entry_hash(prev, step, tool, args, ok)
        entries.append({"step": step, "tool": tool, "args": args,
                        "ok": ok, "prev_hash": prev, "hash": digest})
        prev = digest
    return entries


def head_hash(entries) -> str:
    """Head hash of a chain (GENESIS_HASH for an empty chain).

    This is the value to anchor externally; see the module docstring.
    """
    return entries[-1]["hash"] if entries else GENESIS_HASH


def _is_hash(value) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(c in _HEX for c in value))


def verify_chain(entries, expected_head: str | None = None) -> bool:
    """Return True iff the chain is internally consistent.

    Detects: a changed tool/args/ok/step, a deleted, inserted, or
    reordered step, and a forged prev_hash/hash link. Pass
    ``expected_head`` (a head hash anchored outside the chain) to also
    detect truncation, extension, or a wholesale recomputed rewrite.
    """
    if not isinstance(entries, list):
        return False
    prev = GENESIS_HASH
    for i, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            return False
        if entry.get("step") != i:
            return False
        if not isinstance(entry.get("tool"), str):
            return False
        if not isinstance(entry.get("ok"), bool):
            return False
        if not _is_hash(entry.get("prev_hash")) \
                or not _is_hash(entry.get("hash")):
            return False
        if entry["prev_hash"] != prev:
            return False
        digest = _entry_hash(prev, entry["step"], entry["tool"],
                             entry.get("args", {}), entry["ok"])
        if digest != entry["hash"]:
            return False
        prev = entry["hash"]
    if expected_head is not None and prev != expected_head:
        return False
    return True


def verify_attempts(attempts, entries,
                    expected_head: str | None = None) -> bool:
    """Return True iff ``entries`` is a valid chain over ``attempts``.

    Use this when the attempts list itself may have been edited after
    the chain was built: verify_chain() alone only proves the chain is
    self-consistent, this also proves it records these attempts.
    """
    if len(attempts) != len(entries):
        return False
    for i, (attempt, entry) in enumerate(zip(attempts, entries), start=1):
        if entry.get("step") != attempt.get("step", i):
            return False
        if entry.get("tool") != attempt.get("tool", ""):
            return False
        if entry.get("ok") is not bool(attempt.get("ok", False)):
            return False
        if _canonical(entry.get("args", {})) != _canonical(
                attempt.get("args", {}) or {}):
            return False
    return verify_chain(entries, expected_head=expected_head)
