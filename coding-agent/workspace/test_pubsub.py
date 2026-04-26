"""Tests for the EventBus pub/sub system."""

import pytest
from pubsub import EventBus


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_recorder():
    """Return a callable that records every call it receives."""
    calls = []

    def recorder(*args, **kwargs):
        calls.append((args, kwargs))

    recorder.calls = calls
    return recorder


# ---------------------------------------------------------------------------
# subscribe / publish
# ---------------------------------------------------------------------------

class TestSubscribeAndPublish:

    def test_handler_is_called_on_publish(self):
        bus = EventBus()
        rec = make_recorder()
        bus.subscribe("ping", rec)
        bus.publish("ping")
        assert len(rec.calls) == 1

    def test_publish_returns_handler_count(self):
        bus = EventBus()
        bus.subscribe("evt", make_recorder())
        bus.subscribe("evt", make_recorder())
        count = bus.publish("evt")
        assert count == 2

    def test_publish_forwards_positional_args(self):
        bus = EventBus()
        rec = make_recorder()
        bus.subscribe("data", rec)
        bus.publish("data", 1, 2, 3)
        assert rec.calls[0] == ((1, 2, 3), {})

    def test_publish_forwards_keyword_args(self):
        bus = EventBus()
        rec = make_recorder()
        bus.subscribe("data", rec)
        bus.publish("data", user="alice", role="admin")
        assert rec.calls[0] == ((), {"user": "alice", "role": "admin"})

    def test_publish_forwards_mixed_args(self):
        bus = EventBus()
        rec = make_recorder()
        bus.subscribe("mixed", rec)
        bus.publish("mixed", 42, flag=True)
        assert rec.calls[0] == ((42,), {"flag": True})

    def test_multiple_handlers_all_called(self):
        bus = EventBus()
        rec1, rec2, rec3 = make_recorder(), make_recorder(), make_recorder()
        for r in (rec1, rec2, rec3):
            bus.subscribe("event", r)
        bus.publish("event", "hello")
        for r in (rec1, rec2, rec3):
            assert len(r.calls) == 1
            assert r.calls[0] == (("hello",), {})

    def test_publish_unknown_event_returns_zero(self):
        bus = EventBus()
        assert bus.publish("ghost") == 0

    def test_publish_unknown_event_does_not_raise(self):
        bus = EventBus()
        bus.publish("no-one-is-listening")  # should be silent

    def test_duplicate_subscribe_is_noop(self):
        """Subscribing the same handler twice must not double-fire it."""
        bus = EventBus()
        rec = make_recorder()
        bus.subscribe("evt", rec)
        bus.subscribe("evt", rec)   # duplicate
        bus.publish("evt")
        assert len(rec.calls) == 1

    def test_handler_receives_multiple_publishes(self):
        bus = EventBus()
        rec = make_recorder()
        bus.subscribe("tick", rec)
        bus.publish("tick")
        bus.publish("tick")
        bus.publish("tick")
        assert len(rec.calls) == 3

    def test_events_are_independent_channels(self):
        bus = EventBus()
        rec_a, rec_b = make_recorder(), make_recorder()
        bus.subscribe("a", rec_a)
        bus.subscribe("b", rec_b)
        bus.publish("a")
        assert len(rec_a.calls) == 1
        assert len(rec_b.calls) == 0

    def test_non_callable_raises_typeerror(self):
        bus = EventBus()
        with pytest.raises(TypeError):
            bus.subscribe("evt", "not-a-function")


# ---------------------------------------------------------------------------
# unsubscribe
# ---------------------------------------------------------------------------

class TestUnsubscribe:

    def test_handler_not_called_after_unsubscribe(self):
        bus = EventBus()
        rec = make_recorder()
        bus.subscribe("evt", rec)
        bus.unsubscribe("evt", rec)
        bus.publish("evt")
        assert len(rec.calls) == 0

    def test_unsubscribe_unknown_handler_is_silent(self):
        bus = EventBus()
        rec = make_recorder()
        bus.unsubscribe("evt", rec)   # never subscribed – should not raise

    def test_unsubscribe_unknown_event_is_silent(self):
        bus = EventBus()
        bus.unsubscribe("ghost", lambda: None)  # should not raise

    def test_only_targeted_handler_is_removed(self):
        bus = EventBus()
        rec1, rec2 = make_recorder(), make_recorder()
        bus.subscribe("evt", rec1)
        bus.subscribe("evt", rec2)
        bus.unsubscribe("evt", rec1)
        bus.publish("evt")
        assert len(rec1.calls) == 0
        assert len(rec2.calls) == 1

    def test_resubscribe_after_unsubscribe(self):
        bus = EventBus()
        rec = make_recorder()
        bus.subscribe("evt", rec)
        bus.unsubscribe("evt", rec)
        bus.subscribe("evt", rec)
        bus.publish("evt")
        assert len(rec.calls) == 1


# ---------------------------------------------------------------------------
# unsubscribe_all
# ---------------------------------------------------------------------------

class TestUnsubscribeAll:

    def test_clears_all_handlers_for_event(self):
        bus = EventBus()
        rec1, rec2 = make_recorder(), make_recorder()
        bus.subscribe("evt", rec1)
        bus.subscribe("evt", rec2)
        bus.unsubscribe_all("evt")
        bus.publish("evt")
        assert len(rec1.calls) == 0
        assert len(rec2.calls) == 0

    def test_unsubscribe_all_unknown_event_is_silent(self):
        bus = EventBus()
        bus.unsubscribe_all("ghost")  # should not raise

    def test_unsubscribe_all_does_not_affect_other_events(self):
        bus = EventBus()
        rec_a, rec_b = make_recorder(), make_recorder()
        bus.subscribe("a", rec_a)
        bus.subscribe("b", rec_b)
        bus.unsubscribe_all("a")
        bus.publish("b")
        assert len(rec_b.calls) == 1


# ---------------------------------------------------------------------------
# subscribers() helper
# ---------------------------------------------------------------------------

class TestSubscribersHelper:

    def test_returns_registered_handlers(self):
        bus = EventBus()
        rec = make_recorder()
        bus.subscribe("evt", rec)
        assert rec in bus.subscribers("evt")

    def test_returns_empty_list_for_unknown_event(self):
        bus = EventBus()
        assert bus.subscribers("ghost") == []

    def test_returns_snapshot_not_live_view(self):
        bus = EventBus()
        rec = make_recorder()
        bus.subscribe("evt", rec)
        snapshot = bus.subscribers("evt")
        bus.unsubscribe_all("evt")
        # snapshot should still contain the handler
        assert rec in snapshot


# ---------------------------------------------------------------------------
# repr
# ---------------------------------------------------------------------------

class TestRepr:

    def test_repr_shows_event_counts(self):
        bus = EventBus()
        bus.subscribe("login", make_recorder())
        r = repr(bus)
        assert "login" in r
        assert "EventBus" in r
