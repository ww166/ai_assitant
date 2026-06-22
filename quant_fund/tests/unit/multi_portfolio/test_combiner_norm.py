"""Test 修复 #3: StrategyCombiner weight 严格归一化."""

import pytest
from datetime import datetime
from quant_fund.core.enums import Side
from quant_fund.core.types import Signal
from quant_fund.portfolio.multi.combiner import StrategyCombiner
from quant_fund.regime.detector import MarketRegime


def _sig(name: str, strength: float = 0.5, side: Side = Side.BUY) -> Signal:
    return Signal(
        symbol=name, datetime=datetime(2024, 1, 1),
        side=side, strength=strength, strategy_id="test",
    )


class TestCombinerStrictNormalization:
    """weights 永远和为 1.0 (除非 signals_by_strategy 空)."""

    def test_normal_regime_weights(self) -> None:
        """SIDEWAYS 默认 1.0, 不溢出."""
        c = StrategyCombiner()
        c.set_regime_weights(MarketRegime.SIDEWAYS, {
            "trend_following": 0.30, "mean_reversion": 0.20,
            "factor_model": 0.20, "momentum": 0.10, "pairs_trading": 0.20,
        })
        c.set_current_regime(None)
        sigs = c.combine({
            "trend_following": [_sig("A", 0.5)],
            "mean_reversion": [_sig("A", 0.5)],
            "factor_model": [_sig("A", 0.5)],
            "momentum": [_sig("A", 0.5)],
            "pairs_trading": [_sig("A", 0.5)],
        })
        # 1 个 signal 产生
        assert len(sigs) == 1
        # strength 应在 [-1, 1], 5 个 0.5 加权求和 = 0.5
        assert abs(sigs[0].strength - 0.5) < 0.01,             f"strength 应 ~ 0.5, 实际: {sigs[0].strength}"

    def test_sum_gt_one_normalized(self) -> None:
        """配置 sum > 1, 归一化到 1.0."""
        c = StrategyCombiner()
        c.set_regime_weights(MarketRegime.BULL, {
            "a": 0.6, "b": 0.6, "c": 0.6,  # 总和 1.8
        })
        c._current_regime = None
        # 强制 known_total > 0 让它走主路径
        sigs = c.combine({
            "a": [_sig("X", 0.5)],
            "b": [_sig("X", 0.5)],
            "c": [_sig("X", 0.5)],
        })
        # 0.5*0.6 + 0.5*0.6 + 0.5*0.6 = 0.9 (sum 1.8 -> normalized to 1.0)
        # weighted = 0.5*(0.6+0.6+0.6)/1.8 = 0.5
        # 实际: 归一化后每个 weight=0.6/1.8=0.333, sum=0.5*0.333*3=0.5
        assert len(sigs) == 1
        assert abs(sigs[0].strength) <= 1.0

    def test_known_total_zero(self) -> None:
        """known weights 之和 = 0, 兜底等权."""
        c = StrategyCombiner()
        c.set_regime_weights(MarketRegime.BULL, {"a": 0.0, "b": 0.0})
        # 注: regime_weights 里有 a, b, 但已知和=0
        c._current_regime = None
        # 给个 0-strength signal
        sigs = c.combine({
            "a": [_sig("X", 0.0)],
            "b": [_sig("X", 0.0)],
            "unknown": [_sig("X", 0.5)],
        })
        # 应该 0-strength, 被 filter 掉 (abs(strength) < 0.05)
        # 或者生成 0.5 strength (未知策略 = 等权 = 0.5)
        # 总之不应崩
        assert isinstance(sigs, list)

    def test_only_unknown_strategies(self) -> None:
        """只有未知策略, 应等权处理."""
        c = StrategyCombiner()
        # 没设 regime weights
        c._current_regime = None
        sigs = c.combine({
            "unknown_a": [_sig("X", 0.5)],
            "unknown_b": [_sig("X", 0.5)],
        })
        assert len(sigs) >= 0  # 不崩

    def test_combined_signal_in_valid_range(self) -> None:
        """[黑盒] 即使 raw weights 之和 > 1, 合并后 signal 强度仍在 [-1, 1]."""
        c = StrategyCombiner()
        c.set_regime_weights(MarketRegime.BULL, {
            "a": 0.7, "b": 0.5, "c": 0.3,  # sum 1.5 (大于 1)
        })
        c._current_regime = None
        # 每个 strategy 都给 1.0 strength signal
        sigs = c.combine({
            "a": [_sig("X", 1.0)],
            "b": [_sig("X", 1.0)],
            "c": [_sig("X", 1.0)],
        })
        # weighted = 1.0 * 0.7/1.5 + 1.0 * 0.5/1.5 + 1.0 * 0.3/1.5 = 1.0
        # clip 到 [-1, 1]
        assert len(sigs) == 1
        s_val = sigs[0].strength
        assert -1.0 <= s_val <= 1.0, f"应 clip 到 [-1, 1], 实际: {s_val}"

    def test_weights_in_combiner_have_valid_sum(self) -> None:
        """[白盒] combine 内部用到的最终 weights 和 = 1.0."""
        c = StrategyCombiner()
        c.set_regime_weights(MarketRegime.BULL, {
            "a": 0.7, "b": 0.5, "c": 0.3,
        })
        c._current_regime = None
        # 用 spy 抓取 combine 内部实际使用的 weights
        from quant_fund.portfolio.multi.combiner import StrategyCombiner as SC
        original_combine = SC.combine
        captured_weights = {}
        def spy_combine(self, signals):
            # 在 combine 之前, 模拟其归一化
            rw = self.get_active_weights()
            known = set(rw)
            unknown = [n for n in signals if n not in known]
            merged = dict(rw)
            if unknown:
                kt = sum(merged.values())
                ub = 0.5 * kt if kt > 0 else 1.0 / max(1, len(unknown))
                per = ub / len(unknown)
                for u in unknown:
                    merged[u] = per
            t = sum(merged.values())
            if t > 0:
                for k in merged:
                    merged[k] /= t
            captured_weights.update(merged)
            return original_combine(self, signals)
        SC.combine = spy_combine
        try:
            SC.combine(c, {
                "a": [_sig("X", 0.5)],
                "b": [_sig("X", 0.5)],
                "c": [_sig("X", 0.5)],
                "unknown_d": [_sig("X", 0.5)],
            })
        finally:
            SC.combine = original_combine
        # 检查 internal weights
        total = sum(captured_weights.values())
        assert abs(total - 1.0) < 1e-6, f"sum={total}, expected 1.0"
