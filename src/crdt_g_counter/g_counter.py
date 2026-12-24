"""The G-Counter CRDT - built from scratch - a grow-only counter
that many replicas can increment independently and concurrently,
with no coordination between them, and still always converge to
the same total once their updates have all reached each other by
any path, in any order, possibly more than once.

## One counter per replica, summed to read the total

Each replica keeps a count *per replica* (including its own) in a
dict, incrementing only its own entry locally. The externally
visible value is just the sum of every replica's entry - so an
increment on replica A is never confused with one on replica B,
even though both eventually appear in everyone's copy.

## Why merge is entrywise max, and why that makes it a CRDT

Merging two replicas' states takes the entrywise maximum of each
replica's count. That single choice gives merge exactly the three
algebraic properties a state-based CRDT needs for every replica to
converge no matter how messages are delayed, reordered, or
duplicated across an unreliable network:

- **commutative**: `max(a, b) == max(b, a)`, so merging A-then-B
  gives the same result as B-then-A;
- **associative**: `max(max(a, b), c) == max(a, max(b, c))`, so
  the order in which more than two replicas' states are combined
  doesn't matter either;
- **idempotent**: `max(a, a) == a`, so merging the same state in
  twice (a duplicated or re-delivered message) changes nothing.

Because each individual replica's own count only ever increases
(this is a *grow-only* counter - no decrement), the merged state
can likewise only grow, which is what guarantees every replica's
view eventually settles on the same number instead of oscillating.
"""

from __future__ import annotations

__all__ = ["GCounter"]


class GCounter:
    def __init__(self, replica_id: str):
        self.replica_id = replica_id
        self.counts: dict = {replica_id: 0}

    def increment(self, amount: int = 1) -> None:
        if amount < 0:
            raise ValueError("a G-Counter can only grow; amount must be non-negative")
        self.counts[self.replica_id] = self.counts.get(self.replica_id, 0) + amount

    def value(self) -> int:
        return sum(self.counts.values())

    def merge(self, other: "GCounter") -> None:
        for replica, count in other.counts.items():
            self.counts[replica] = max(self.counts.get(replica, 0), count)
