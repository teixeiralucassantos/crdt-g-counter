import random

import pytest

from crdt_g_counter import GCounter


class TestBasicCounting:
    def test_increment_and_value(self):
        counter = GCounter("A")
        counter.increment()
        counter.increment(5)
        assert counter.value() == 6

    def test_rejects_a_negative_increment(self):
        counter = GCounter("A")
        with pytest.raises(ValueError):
            counter.increment(-1)


class TestCrdtAlgebraicProperties:
    """The real correctness criterion for a CRDT isn't just 'does
    it add up right' - it's that merge is commutative, associative
    and idempotent, which together guarantee every replica
    converges no matter how messages are delayed, reordered or
    duplicated."""

    def test_merge_is_commutative(self):
        a = GCounter("A")
        a.increment(3)
        b = GCounter("B")
        b.increment(5)

        a_merge_b = GCounter("A")
        a_merge_b.counts = dict(a.counts)
        a_merge_b.merge(b)

        b_merge_a = GCounter("B")
        b_merge_a.counts = dict(b.counts)
        b_merge_a.merge(a)

        assert a_merge_b.value() == b_merge_a.value()

    def test_merge_is_associative(self):
        a = GCounter("A")
        a.increment(1)
        b = GCounter("B")
        b.increment(2)
        c = GCounter("C")
        c.increment(3)

        ab = GCounter("X")
        ab.counts = dict(a.counts)
        ab.merge(b)
        ab_then_c = GCounter("X")
        ab_then_c.counts = dict(ab.counts)
        ab_then_c.merge(c)

        bc = GCounter("Y")
        bc.counts = dict(b.counts)
        bc.merge(c)
        a_then_bc = GCounter("Y")
        a_then_bc.counts = dict(a.counts)
        a_then_bc.merge(bc)

        assert ab_then_c.value() == a_then_bc.value()

    def test_merge_is_idempotent(self):
        a = GCounter("A")
        a.increment(7)
        a_copy = GCounter("A")
        a_copy.counts = dict(a.counts)
        a_copy.merge(a)

        assert a_copy.counts == a.counts


class TestNetworkSimulationConvergence:
    def test_replicas_converge_despite_random_gossip_order_and_duplicates(self):
        """The core correctness property in practice: many
        replicas, each incremented independently, must all reach
        the exact same total after gossiping in random order with
        duplicated messages - no coordination, no locking, just
        the algebraic properties of merge doing the work."""
        rng = random.Random(0)
        replica_ids = ["r1", "r2", "r3", "r4"]
        replicas = {rid: GCounter(rid) for rid in replica_ids}
        total_increments = 0
        for rid in replica_ids:
            n = rng.randint(1, 10)
            replicas[rid].increment(n)
            total_increments += n

        for _ in range(200):
            a_id, b_id = rng.sample(replica_ids, 2)
            replicas[a_id].merge(replicas[b_id])

        final_values = {rid: replicas[rid].value() for rid in replica_ids}
        assert len(set(final_values.values())) == 1
        assert next(iter(final_values.values())) == total_increments
