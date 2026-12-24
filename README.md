# crdt-g-counter

The G-Counter CRDT - built entirely from scratch - a grow-only
counter that many replicas can increment independently, with no
coordination, and still always converge to the same total once
their updates reach each other, by any path, in any order,
possibly more than once.

## Decisions worth knowing

- **One counter per replica, summed to read the total**: each
  replica tracks a count *per replica it knows about*, incrementing
  only its own entry locally. The visible value is just the sum,
  so one replica's increments are never confused with another's.
- **Why merge is entrywise max, and why that makes it a CRDT**:
  taking `max` per replica gives merge the three properties a
  state-based CRDT needs - commutative (`max(a,b) == max(b,a)`,
  order of merging two replicas doesn't matter), associative
  (`max(max(a,b),c) == max(a,max(b,c))`, order of merging many
  doesn't matter either), and idempotent (`max(a,a) == a`, merging
  a duplicated message changes nothing). Combined with each
  replica's own count only ever growing, these guarantee every
  replica's view settles on the same number.

## Usage

```python
from crdt_g_counter import GCounter

server = GCounter("us-east")
server.increment(42)
server.merge(other_server)   # entrywise max, safe to call repeatedly
server.value()                # the converged total
```

## Tests

`pytest` (6 tests, including dedicated commutativity, associativity
and idempotency checks on merge itself) plus an end-to-end demo: a
multi-region "like counter" scenario and a 6-server randomized
gossip-convergence stress check with duplicated merges.

- `test_replicas_converge_despite_random_gossip_order_and_duplicates`
  is the strongest available correctness check - many independently
  incremented replicas must all reach the exact same total after
  gossiping in random order with repeats, with no coordination at
  all beyond the algebraic properties of merge.

## Known limitations

- **Grow-only**: there is deliberately no decrement - a true
  distributed decrement needs a second grow-only counter subtracted
  from the first (a PN-Counter), which this project doesn't
  implement.
- Memory grows with the number of distinct replicas ever seen,
  since every replica ID that has ever incremented stays in the
  dict forever - not suitable for a system with unboundedly many,
  constantly-churning replica identities.
