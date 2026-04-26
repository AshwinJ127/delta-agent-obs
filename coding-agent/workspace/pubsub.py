"""
A simple Publish-Subscribe (Pub/Sub) event system.

Usage:
    bus = EventBus()
    bus.subscribe("user.login", my_handler)
    bus.publish("user.login", user="alice")
    bus.unsubscribe("user.login", my_handler)
"""

from collections import defaultdict
from typing import Callable


class EventBus:
    """A lightweight publish-subscribe event bus."""

    def __init__(self):
        # Maps event name -> set of subscriber callables
        self._subscribers: dict[str, set[Callable]] = defaultdict(set)

    # ------------------------------------------------------------------
    # Core API
    # ------------------------------------------------------------------

    def subscribe(self, event: str, handler: Callable) -> None:
        """Register *handler* to be called whenever *event* is published.

        Subscribing the same handler to the same event more than once is a
        no-op (handlers are stored in a set).

        Args:
            event:   Arbitrary string that names the event channel.
            handler: Any callable; receives whatever args/kwargs are passed
                     to :meth:`publish`.
        """
        if not callable(handler):
            raise TypeError(f"handler must be callable, got {type(handler)!r}")
        self._subscribers[event].add(handler)

    def unsubscribe(self, event: str, handler: Callable) -> None:
        """Remove *handler* from *event*.

        Silently ignores attempts to unsubscribe a handler that was never
        registered.

        Args:
            event:   The event channel the handler was previously subscribed to.
            handler: The callable to remove.
        """
        self._subscribers[event].discard(handler)

    def publish(self, event: str, *args, **kwargs) -> int:
        """Broadcast *event* to all registered handlers.

        Extra positional and keyword arguments are forwarded unchanged to
        every handler.

        Args:
            event:    The event channel to broadcast on.
            *args:    Positional arguments forwarded to each handler.
            **kwargs: Keyword arguments forwarded to each handler.

        Returns:
            The number of handlers that were called.
        """
        handlers = list(self._subscribers.get(event, set()))
        for handler in handlers:
            handler(*args, **kwargs)
        return len(handlers)

    # ------------------------------------------------------------------
    # Convenience helpers
    # ------------------------------------------------------------------

    def unsubscribe_all(self, event: str) -> None:
        """Remove **all** handlers for *event*."""
        self._subscribers.pop(event, None)

    def subscribers(self, event: str) -> list[Callable]:
        """Return a snapshot list of handlers currently subscribed to *event*."""
        return list(self._subscribers.get(event, set()))

    def __repr__(self) -> str:
        summary = {e: len(h) for e, h in self._subscribers.items() if h}
        return f"EventBus(subscriptions={summary})"
