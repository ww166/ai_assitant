"""Event system for the trading pipeline.

Strategies, risk engine, and brokers communicate through typed events
delivered via a thread-safe, async-aware event bus.
"""

from __future__ import annotations

import asyncio
import threading
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, TypeAlias

from quant_fund.core.enums import OrderStatus, Side
from quant_fund.core.types import Bar, Fill, Order, Position, Quote, Signal


@dataclass(frozen=True, slots=True)
class Event:
    """Base class for all events in the system."""


@dataclass(frozen=True, slots=True)
class BarEvent(Event):
    """A new bar is available for a symbol."""

    bar: Bar


@dataclass(frozen=True, slots=True)
class QuoteEvent(Event):
    """A new quote tick."""

    quote: Quote


@dataclass(frozen=True, slots=True)
class SignalEvent(Event):
    """A new trading signal was emitted."""

    signal: Signal


@dataclass(frozen=True, slots=True)
class OrderEvent(Event):
    """An order was created (locally)."""

    order: Order


@dataclass(frozen=True, slots=True)
class OrderUpdateEvent(Event):
    """Order status changed (from broker)."""

    order: Order
    previous_status: OrderStatus


@dataclass(frozen=True, slots=True)
class FillEvent(Event):
    """An order was (partially) filled."""

    fill: Fill
    order: Order


@dataclass(frozen=True, slots=True)
class PositionUpdateEvent(Event):
    """Position was updated."""

    position: Position
    symbol: str


@dataclass(frozen=True, slots=True)
class TimerEvent(Event):
    """Periodic timer tick."""

    timestamp: datetime
    interval_seconds: float


@dataclass(frozen=True, slots=True)
class RiskAlertEvent(Event):
    """Risk limit breached or near limit."""

    severity: str  # "INFO" | "WARNING" | "CRITICAL"
    code: str
    message: str
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class SystemErrorEvent(Event):
    """An error occurred somewhere in the system."""

    error: Exception
    source: str
    fatal: bool = False


EventHandler: TypeAlias = Callable[[Event], None]
AsyncEventHandler: TypeAlias = Callable[[Event], "asyncio.Future[None] | asyncio coroutine"]


class EventBus:
    """Thread-safe pub/sub event bus.

    Supports both sync and async handlers. Async handlers are scheduled
    on the running event loop (if any).
    """

    def __init__(self) -> None:
        self._sync_handlers: dict[type[Event], list[EventHandler]] = defaultdict(list)
        self._async_handlers: dict[type[Event], list[AsyncEventHandler]] = defaultdict(list)
        self._lock = threading.RLock()
        self._history: list[Event] = []
        self._max_history = 1000
        self._async_loop: asyncio.AbstractEventLoop | None = None

    def subscribe(self, event_type: type[Event], handler: EventHandler) -> None:
        """Subscribe a synchronous handler to an event type."""
        with self._lock:
            self._sync_handlers[event_type].append(handler)

    def subscribe_async(self, event_type: type[Event],
                        handler: AsyncEventHandler) -> None:
        """Subscribe an async handler to an event type."""
        with self._lock:
            self._async_handlers[event_type].append(handler)

    def unsubscribe(self, event_type: type[Event], handler: EventHandler) -> None:
        with self._lock:
            if handler in self._sync_handlers[event_type]:
                self._sync_handlers[event_type].remove(handler)

    def set_async_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        """Set the event loop used to schedule async handlers."""
        self._async_loop = loop

    def publish(self, event: Event) -> None:
        """Publish an event to all subscribers (sync and async)."""
        with self._lock:
            handlers = list(self._sync_handlers.get(type(event), []))
            async_handlers = list(self._async_handlers.get(type(event), []))
            self._history.append(event)
            if len(self._history) > self._max_history:
                self._history = self._history[-self._max_history:]

        for h in handlers:
            try:
                h(event)
            except Exception as e:  # do not let one handler kill the rest
                self._on_handler_error(e, h, event)

        for h in async_handlers:
            self._schedule_async(h, event)

    def _schedule_async(self, handler: AsyncEventHandler, event: Event) -> None:
        if self._async_loop is None or not self._async_loop.is_running():
            return
        try:
            fut = asyncio.run_coroutine_threadsafe(handler(event), self._async_loop)
            fut.add_done_callback(
                lambda f: self._on_handler_error(f.exception(), handler, event)
                if f.exception() else None
            )
        except Exception as e:
            self._on_handler_error(e, handler, event)

    def _on_handler_error(self, exc: BaseException | None,
                          handler: Callable[..., Any], event: Event) -> None:
        if exc is None:
            return
        # Best-effort: emit a SystemErrorEvent for diagnostics.
        # Avoid infinite recursion by checking type.
        if isinstance(event, SystemErrorEvent):
            return
        try:
            self.publish(SystemErrorEvent(error=exc if isinstance(exc, Exception)
                                          else RuntimeError(str(exc)),
                                          source=getattr(handler, "__name__", str(handler))))
        except Exception:
            pass

    def history(self, event_type: type[Event] | None = None) -> list[Event]:
        """Return recent event history, optionally filtered by type."""
        with self._lock:
            if event_type is None:
                return list(self._history)
            return [e for e in self._history if isinstance(e, event_type)]

    def clear_history(self) -> None:
        with self._lock:
            self._history.clear()


# Singleton event bus for the application
_default_bus: EventBus | None = None


def get_event_bus() -> EventBus:
    """Return the singleton event bus (lazily created)."""
    global _default_bus
    if _default_bus is None:
        _default_bus = EventBus()
    return _default_bus


def reset_event_bus() -> None:
    """Reset the singleton event bus (used in tests)."""
    global _default_bus
    _default_bus = None
