"""Tests for core domain types and events."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

import pytest

from quant_fund.core.enums import (
    AdjustmentType,
    AssetClass,
    Exchange,
    OrderStatus,
    OrderType,
    PositionSide,
    Side,
    TimeInForce,
)
from quant_fund.core.events import (
    BarEvent,
    EventBus,
    OrderUpdateEvent,
    SignalEvent,
    SystemErrorEvent,
    get_event_bus,
    reset_event_bus,
)
from quant_fund.core.exceptions import (
    DataError,
    DataValidationError,
    InvalidSignalError,
    LookAheadBiasDetected,
    RiskLimitExceeded,
)
from quant_fund.core.types import (
    Bar,
    Fill,
    Instrument,
    Order,
    Position,
    Quote,
    Signal,
    bars_to_dataframe,
    bars_to_polars,
)


class TestBar:
    def test_valid_bar(self) -> None:
        bar = Bar(
            symbol="600000.SH",
            datetime=datetime(2024, 1, 2),
            open=10.0,
            high=10.5,
            low=9.8,
            close=10.2,
            volume=1_000_000.0,
        )
        assert bar.typical_price == pytest.approx(10.1666, rel=1e-3)
        assert bar.range_pct == pytest.approx(0.07, rel=1e-2)
        assert bar.return_pct == pytest.approx(0.02, rel=1e-2)

    def test_negative_price_rejected(self) -> None:
        with pytest.raises(ValueError, match="must be positive"):
            Bar("600000.SH", datetime(2024, 1, 2), -1, 2, 1, 1, 100)

    def test_high_must_be_max(self) -> None:
        with pytest.raises(ValueError, match="High must be the highest"):
            Bar("600000.SH", datetime(2024, 1, 2), 10, 9, 8, 9, 100)

    def test_low_must_be_min(self) -> None:
        with pytest.raises(ValueError, match="Low must be the lowest"):
            Bar("600000.SH", datetime(2024, 1, 2), 5, 10, 6, 5, 100)

    def test_negative_volume_rejected(self) -> None:
        with pytest.raises(ValueError, match="non-negative"):
            Bar("600000.SH", datetime(2024, 1, 2), 10, 11, 9, 10, -1)

    def test_to_dict_roundtrip(self) -> None:
        bar = Bar("600000.SH", datetime(2024, 1, 2), 10, 11, 9, 10, 100, 1000)
        d = bar.to_dict()
        assert d["symbol"] == "600000.SH"
        assert d["open"] == 10

    def test_bars_to_dataframe(self) -> None:
        bars = [
            Bar("A", datetime(2024, 1, 2), 10, 11, 9, 10, 100),
            Bar("A", datetime(2024, 1, 3), 10, 12, 10, 11, 200),
            Bar("B", datetime(2024, 1, 2), 20, 21, 19, 20, 50),
        ]
        df = bars_to_dataframe(bars)
        assert len(df) == 3
        assert set(df.columns) >= {"symbol", "datetime", "open", "high", "low", "close", "volume"}
        df_polars = bars_to_polars(bars)
        assert df_polars.shape[0] == 3


class TestQuote:
    def test_valid_quote(self) -> None:
        q = Quote(
            symbol="600000.SH", datetime=datetime(2024, 1, 2),
            last=10.0, bid=9.99, ask=10.01, bid_size=100, ask_size=200,
            open=10, high=10.5, low=9.8, prev_close=9.9, volume=1_000_000,
        )
        assert q.spread == pytest.approx(0.02)
        assert q.spread_bps == pytest.approx(20.02, rel=1e-2)
        assert q.mid_price == pytest.approx(10.0)

    def test_ask_lt_bid_rejected(self) -> None:
        with pytest.raises(ValueError, match="Ask must be"):
            Quote("X", datetime(2024, 1, 2), 10, 11, 10, 100, 100, 10, 11, 9, 10, 1000)


class TestInstrument:
    def test_valid(self) -> None:
        inst = Instrument(
            symbol="600000.SH", name="浦发银行", asset_class=AssetClass.STOCK,
            exchange=Exchange.SSE, lot_size=100, tick_size=0.01,
            industry="银行", listed_date=datetime(1999, 11, 10),
        )
        assert inst.lot_size == 100
        assert inst.is_tradable_on(datetime(2020, 1, 1))
        assert not inst.is_tradable_on(datetime(1990, 1, 1))

    def test_lot_size_must_be_positive(self) -> None:
        with pytest.raises(ValueError, match="lot_size"):
            Instrument("X", "X", AssetClass.STOCK, Exchange.SSE, lot_size=0)

    def test_suspended(self) -> None:
        inst = Instrument("X", "X", AssetClass.STOCK, Exchange.SSE, is_suspended=True)
        assert not inst.is_tradable_on(datetime.now())


class TestSignal:
    def test_valid_long(self) -> None:
        sig = Signal(symbol="600000.SH", datetime=datetime(2024, 1, 2), side=Side.BUY)
        assert sig.strength == 1.0
        assert sig.confidence == 1.0

    def test_strength_out_of_range(self) -> None:
        with pytest.raises(ValueError, match="strength"):
            Signal("X", datetime.now(), Side.BUY, strength=1.5)

    def test_confidence_out_of_range(self) -> None:
        with pytest.raises(ValueError, match="confidence"):
            Signal("X", datetime.now(), Side.BUY, confidence=-0.1)

    def test_nan_rejected(self) -> None:
        with pytest.raises(ValueError, match="nan"):
            Signal("X", datetime.now(), Side.BUY, strength=float("nan"))


class TestOrder:
    def test_market_order_no_price(self) -> None:
        o = Order("C1", "X", Side.BUY, OrderType.MARKET, 100)
        assert o.status == OrderStatus.PENDING
        assert o.notional() == Decimal(0)

    def test_limit_requires_price(self) -> None:
        with pytest.raises(ValueError, match="LIMIT order requires"):
            Order("C1", "X", Side.BUY, OrderType.LIMIT, 100)

    def test_market_rejects_price(self) -> None:
        with pytest.raises(ValueError, match="MARKET order should not"):
            Order("C1", "X", Side.BUY, OrderType.MARKET, 100, price=10)

    def test_quantity_must_be_positive(self) -> None:
        with pytest.raises(ValueError, match="quantity"):
            Order("C1", "X", Side.BUY, OrderType.MARKET, 0)

    def test_limit_notional(self) -> None:
        o = Order("C1", "X", Side.BUY, OrderType.LIMIT, 100, price=10.0)
        assert o.notional() == Decimal("1000")

    def test_remaining_quantity(self) -> None:
        o = Order("C1", "X", Side.BUY, OrderType.MARKET, 100)
        o.filled_quantity = 30
        assert o.remaining_quantity == 70

    def test_is_complete(self) -> None:
        o = Order("C1", "X", Side.BUY, OrderType.MARKET, 100)
        assert not o.is_complete
        o.status = OrderStatus.FILLED
        assert o.is_complete


class TestFill:
    def test_valid_buy(self) -> None:
        f = Fill("C1", "X", Side.BUY, 100, 10.0, Decimal(5.0), datetime(2024, 1, 2))
        assert f.notional == Decimal("1000")
        assert f.total_cost == Decimal("1005")

    def test_valid_sell(self) -> None:
        f = Fill("C1", "X", Side.SELL, 100, 10.0, Decimal(5.0), datetime(2024, 1, 2))
        assert f.total_cost == Decimal("995")

    def test_negative_qty_rejected(self) -> None:
        with pytest.raises(ValueError):
            Fill("C1", "X", Side.BUY, -10, 10, Decimal(0), datetime.now())

    def test_negative_commission_rejected(self) -> None:
        with pytest.raises(ValueError):
            Fill("C1", "X", Side.BUY, 10, 10, Decimal(-1), datetime.now())


class TestPosition:
    def _make_fill(self, side: Side, qty: float, price: float,
                   ts: datetime | None = None) -> Fill:
        return Fill("C1", "X", side, qty, price, Decimal(0), ts or datetime.now())

    def test_open_long(self) -> None:
        p = Position("X")
        p.apply_fill(self._make_fill(Side.BUY, 100, 10.0))
        assert p.side == PositionSide.LONG
        assert p.quantity == 100
        assert p.avg_cost == 10.0
        assert p.unrealized_pnl == Decimal(0)

    def test_long_with_profit(self) -> None:
        p = Position("X")
        p.apply_fill(self._make_fill(Side.BUY, 100, 10.0))
        p.update_market_price(11.0)
        assert p.unrealized_pnl == Decimal(100)
        assert p.market_value == Decimal("1100")

    def test_close_long_realizes_pnl(self) -> None:
        p = Position("X")
        p.apply_fill(self._make_fill(Side.BUY, 100, 10.0))
        p.apply_fill(self._make_fill(Side.SELL, 100, 11.0))
        assert p.side == PositionSide.FLAT
        assert p.realized_pnl == Decimal(100)
        assert p.unrealized_pnl == Decimal(0)

    def test_add_to_long_updates_avg_cost(self) -> None:
        p = Position("X")
        p.apply_fill(self._make_fill(Side.BUY, 100, 10.0))
        p.apply_fill(self._make_fill(Side.BUY, 100, 12.0))
        assert p.quantity == 200
        assert p.avg_cost == 11.0

    def test_open_short(self) -> None:
        p = Position("X")
        p.apply_fill(self._make_fill(Side.SELL, 100, 10.0))
        assert p.side == PositionSide.SHORT
        assert p.quantity == -100
        assert p.avg_cost == 10.0
        p.update_market_price(9.0)
        assert p.unrealized_pnl == Decimal(100)  # short profits when price falls

    def test_flip_long_to_short(self) -> None:
        p = Position("X")
        p.apply_fill(self._make_fill(Side.BUY, 100, 10.0))
        p.apply_fill(self._make_fill(Side.SELL, 200, 12.0))
        # Closed 100 long @12 = +200; opened 100 short @12
        assert p.quantity == -100
        assert p.avg_cost == 12.0
        assert p.realized_pnl == Decimal(200)

    def test_update_market_price_validates(self) -> None:
        p = Position("X")
        p.apply_fill(self._make_fill(Side.BUY, 100, 10.0))
        with pytest.raises(ValueError):
            p.update_market_price(0)

    def test_position_to_dict(self) -> None:
        p = Position("X")
        p.apply_fill(self._make_fill(Side.BUY, 100, 10.0))
        d = p.to_dict()
        assert d["symbol"] == "X"
        assert d["side"] == "LONG"
        assert d["quantity"] == 100


class TestEventBus:
    def setup_method(self) -> None:
        reset_event_bus()

    def test_subscribe_and_publish(self) -> None:
        bus = EventBus()
        received: list[SignalEvent] = []
        bus.subscribe(SignalEvent, lambda e: received.append(e))
        sig = Signal("X", datetime.now(), Side.BUY)
        bus.publish(SignalEvent(signal=sig))
        assert len(received) == 1
        assert received[0].signal.symbol == "X"

    def test_unsubscribe(self) -> None:
        bus = EventBus()
        received: list[BarEvent] = []
        handler = lambda e: received.append(e)
        bus.subscribe(BarEvent, handler)
        bus.unsubscribe(BarEvent, handler)
        bar = Bar("X", datetime.now(), 10, 11, 9, 10, 100)
        bus.publish(BarEvent(bar=bar))
        assert received == []

    def test_handler_error_doesnt_kill_others(self) -> None:
        bus = EventBus()
        good: list[SignalEvent] = []
        bus.subscribe(SignalEvent, lambda e: (_ for _ in ()).throw(RuntimeError("boom")))
        bus.subscribe(SignalEvent, lambda e: good.append(e))
        bus.publish(SignalEvent(signal=Signal("X", datetime.now(), Side.BUY)))
        assert len(good) == 1

    def test_history_capped(self) -> None:
        bus = EventBus()
        bus._max_history = 3
        for i in range(5):
            bus.publish(SignalEvent(signal=Signal(f"S{i}", datetime.now(), Side.BUY)))
        assert len(bus.history()) == 3

    def test_singleton(self) -> None:
        b1 = get_event_bus()
        b2 = get_event_bus()
        assert b1 is b2


class TestExceptions:
    def test_hierarchy(self) -> None:
        assert issubclass(DataValidationError, DataError)
        assert issubclass(RiskLimitExceeded, Exception)
        assert issubclass(LookAheadBiasDetected, Exception)
        assert issubclass(InvalidSignalError, Exception)
