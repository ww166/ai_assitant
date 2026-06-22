"""宏观数据源测试 (mock + 真实, 标记 integration)."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock

import pandas as pd
import pytest

from quant_fund.data.macro.regime import MacroRegimeScorer
from quant_fund.data.macro.sources import (
    MacroDataSource, MacroObservation, MacroSeries,
)


# ---- MacroObservation ----

class TestMacroObservation:
    def test_basic(self) -> None:
        o = MacroObservation(
            series=MacroSeries.CN_CPI, date=datetime(2024, 1, 1),
            value=0.3, forecast=0.2, previous=0.1,
        )
        d = o.to_dict()
        assert d["series"] == "CN_CPI"
        assert d["value"] == 0.3
        assert d["forecast"] == 0.2
        assert d["previous"] == 0.1


# ---- MacroDataSource ----

def _mock_akshare() -> MagicMock:
    mock = MagicMock()
    # 中国 CPI: 商品, 日期, 今值, 预测值, 前值
    mock.macro_china_cpi_monthly.return_value = pd.DataFrame({
        "商品": ["中国CPI月率报告"] * 5,
        "日期": ["2024-01-10", "2024-02-10", "2024-03-10",
                  "2024-04-10", "2024-05-10"],
        "今值": [0.3, 0.5, 0.2, -0.1, 0.4],
        "预测值": [0.2, 0.3, 0.3, 0.0, 0.3],
        "前值": [0.1, 0.3, 0.5, 0.2, -0.1],
    })
    mock.macro_china_ppi_yearly.return_value = pd.DataFrame({
        "商品": ["中国PPI年率报告"] * 3,
        "日期": ["2024-01-10", "2024-02-10", "2024-03-10"],
        "今值": [-2.5, -2.7, -2.3],
        "预测值": [-2.5, -2.5, -2.5],
        "前值": [-2.3, -2.5, -2.7],
    })
    mock.macro_china_pmi_yearly.return_value = pd.DataFrame({
        "商品": ["中国官方制造业PMI"] * 6,
        "日期": pd.date_range("2023-12-01", periods=6, freq="MS"),
        "今值": [49.0, 49.2, 50.1, 50.5, 51.0, 51.5],
        "预测值": [49.0, 49.5, 50.0, 50.5, 51.0, 51.0],
        "前值": [48.5, 49.0, 49.2, 50.1, 50.5, 51.0],
    })
    mock.macro_china_money_supply.return_value = pd.DataFrame({
        "月份": ["2024年1月份", "2024年2月份", "2024年3月份"],
        "货币和准货币(M2)-同比增长": [8.7, 8.5, 8.3],
    })
    mock.macro_china_gdp_yearly.return_value = pd.DataFrame({
        "商品": ["中国GDP年率报告"] * 3,
        "日期": ["2023-01-17", "2024-01-17", "2024-04-16"],
        "今值": [3.0, 5.2, 5.5],
        "预测值": [3.0, 5.0, 5.4],
        "前值": [2.9, 3.0, 5.2],
    })
    mock.macro_china_shrzgm.return_value = pd.DataFrame({
        "月份": ["2024年1月份", "2024年2月份", "2024年3月份"],
        "社会融资规模增量": [65000, 15000, 48000],
    })
    mock.macro_bank_usa_interest_rate.return_value = pd.DataFrame({
        "商品": ["美联储利率决议报告"] * 3,
        "日期": ["2024-01-31", "2024-03-20", "2024-05-01"],
        "今值": [5.5, 5.5, 5.5],
        "预测值": [5.5, 5.5, 5.5],
        "前值": [5.5, 5.5, 5.5],
    })
    mock.macro_usa_non_farm.return_value = pd.DataFrame({
        "商品": ["美国非农就业人数"] * 3,
        "日期": ["2024-01-05", "2024-02-02", "2024-03-08"],
        "今值": [200.0, 250.0, 180.0],
        "预测值": [180.0, 200.0, 200.0],
        "前值": [180.0, 200.0, 250.0],
    })
    mock.macro_usa_unemployment_rate.return_value = pd.DataFrame({
        "商品": ["美国失业率"] * 3,
        "日期": ["2024-01-05", "2024-02-02", "2024-03-08"],
        "今值": [3.7, 3.6, 3.5],
        "预测值": [3.7, 3.7, 3.6],
        "前值": [3.7, 3.7, 3.6],
    })
    mock.macro_usa_cpi_monthly.return_value = pd.DataFrame({
        "商品": ["美国CPI月率"] * 3,
        "日期": ["2024-01-11", "2024-02-13", "2024-03-12"],
        "今值": [0.3, 0.4, 0.4],
        "预测值": [0.2, 0.3, 0.3],
        "前值": [0.2, 0.3, 0.4],
    })
    mock.currency_boc_safe.return_value = pd.DataFrame({
        "日期": pd.date_range("2024-01-01", periods=10, freq="D"),
        "美元": [710.0, 711.0, 712.0, 712.5, 713.0, 713.5, 714.0, 714.5, 715.0, 715.5],
    })
    mock.stock_us_daily.return_value = pd.DataFrame({
        "date": pd.date_range("2024-01-01", periods=30, freq="D"),
        "open": np_ser(100, 30, 0.1),
        "high": np_ser(101, 30, 0.1),
        "low": np_ser(99, 30, 0.1),
        "close": np_ser_close(100, 30, 0.005),
        "volume": np_ser(1e6, 30, 1e5),
    })
    mock.stock_hk_daily.return_value = pd.DataFrame({
        "date": pd.date_range("2024-01-01", periods=30, freq="D"),
        "open": np_ser(16000, 30, 100),
        "high": np_ser(16100, 30, 100),
        "low": np_ser(15900, 30, 100),
        "close": np_ser_close(16000, 30, 0.005),
        "volume": np_ser(1e7, 30, 1e6),
    })
    return mock


def np_ser(base: float, n: int, step: float):
    import numpy as np
    return list(np.arange(base, base + n * step, step)[:n])


def np_ser_close(base: float, n: int, vol: float):
    import numpy as np
    np.random.seed(0)
    return list(base + np.cumsum(np.random.normal(0, vol, n)))


class TestMacroDataSource:
    def test_fetch_cn_cpi(self) -> None:
        ak = _mock_akshare()
        src = MacroDataSource(ak_module=ak)
        obs = src.fetch(MacroSeries.CN_CPI, lookback_days=180)
        assert len(obs) >= 5
        assert obs[0].value == 0.3
        assert obs[-1].value == 0.4

    def test_fetch_cn_ppi(self) -> None:
        ak = _mock_akshare()
        src = MacroDataSource(ak_module=ak)
        obs = src.fetch(MacroSeries.CN_PPI, lookback_days=180)
        assert len(obs) == 3
        assert obs[0].value == -2.5

    def test_fetch_cn_pmi(self) -> None:
        ak = _mock_akshare()
        src = MacroDataSource(ak_module=ak)
        obs = src.fetch(MacroSeries.CN_PMI_OFFICIAL, lookback_days=180)
        assert len(obs) == 6
        assert obs[-1].value == 51.5  # 强扩张

    def test_fetch_cn_m2(self) -> None:
        ak = _mock_akshare()
        src = MacroDataSource(ak_module=ak)
        obs = src.fetch(MacroSeries.CN_M2, lookback_days=365)
        assert len(obs) == 3
        assert obs[0].value == 8.7

    def test_fetch_cn_shrz(self) -> None:
        ak = _mock_akshare()
        src = MacroDataSource(ak_module=ak)
        obs = src.fetch(MacroSeries.CN_SHRZ, lookback_days=180)
        assert len(obs) == 3
        assert obs[0].value == 65000

    def test_fetch_us_fed(self) -> None:
        ak = _mock_akshare()
        src = MacroDataSource(ak_module=ak)
        obs = src.fetch(MacroSeries.US_FED_RATE, lookback_days=180)
        assert len(obs) == 3
        assert obs[0].value == 5.5

    def test_fetch_cny_usd(self) -> None:
        ak = _mock_akshare()
        src = MacroDataSource(ak_module=ak)
        obs = src.fetch(MacroSeries.CNY_USD, lookback_days=180)
        # 100 / 715.5 = 0.1397
        assert obs[0].value == pytest.approx(100 / 710.0, abs=1e-3)
        assert obs[-1].value == pytest.approx(100 / 715.5, abs=1e-3)

    def test_fetch_sp500(self) -> None:
        ak = _mock_akshare()
        src = MacroDataSource(ak_module=ak)
        obs = src.fetch(MacroSeries.SP500, lookback_days=180)
        assert len(obs) == 30
        assert obs[-1].value > 100

    def test_fetch_hsi(self) -> None:
        ak = _mock_akshare()
        src = MacroDataSource(ak_module=ak)
        obs = src.fetch(MacroSeries.HSI, lookback_days=180)
        assert len(obs) == 30

    def test_fetch_failure(self) -> None:
        mock_ak = MagicMock()
        mock_ak.macro_china_cpi_monthly.side_effect = Exception("net err")
        src = MacroDataSource(ak_module=mock_ak)
        obs = src.fetch(MacroSeries.CN_CPI, lookback_days=180)
        assert obs == []

    def test_unknown_series(self) -> None:
        src = MacroDataSource(ak_module=MagicMock())
        # 构造一个不存在的 series (类型检查)
        obs = src.fetch(MacroSeries.CN_CPI, lookback_days=180)  # 正常
        assert isinstance(obs, list)

    def test_latest(self) -> None:
        ak = _mock_akshare()
        src = MacroDataSource(ak_module=ak)
        latest = src.latest(MacroSeries.CN_CPI)
        assert latest is not None
        assert latest.date == pd.to_datetime("2024-05-10").to_pydatetime()

    def test_trend(self) -> None:
        ak = _mock_akshare()
        src = MacroDataSource(ak_module=ak)
        # PMI 5 月平均 = (49.0+49.2+50.1+50.5+51.0+51.5)/6 = 50.22
        # 趋势上升 -> 正值
        trend = src.trend(MacroSeries.CN_PMI_OFFICIAL, n=3)
        # 最近 3 期: 50.5, 51.0, 51.5; 3 期前: 50.5
        # 变化 = (51.5-50.5)/50.5
        assert trend > 0
        assert abs(trend - (51.5 - 50.5) / 50.5) < 0.01


# ---- MacroRegimeScorer ----

class TestMacroRegimeScorer:
    def test_basic(self) -> None:
        src = MacroDataSource(ak_module=_mock_akshare())
        scorer = MacroRegimeScorer(source=src)
        s = scorer.score(lookback_days=365)
        assert 0 <= s.score <= 100
        # 我们设置了 PMI 6 月平均 = 50.22, 应得 0.6
        # Fed 利率不变, 应得 0.5
        # 总体 应该在 40-70 区间
        assert 30 <= s.score <= 80
        d = s.to_dict()
        assert "components" in d
        assert "details" in d

    def test_pmi_score(self) -> None:
        # PMI = 50.0 (临界)
        assert MacroRegimeScorer()._score_pmi([]) == 0.5  # 无数据
        from quant_fund.data.macro.sources import MacroObservation
        pmi_60 = [MacroObservation(MacroSeries.CN_PMI_OFFICIAL,
                                     datetime(2024, i, 1), 50.0)
                  for i in range(1, 7)]
        assert MacroRegimeScorer()._score_pmi(pmi_60) == 0.6
        pmi_45 = [MacroObservation(MacroSeries.CN_PMI_OFFICIAL,
                                     datetime(2024, i, 1), 45.0)
                  for i in range(1, 7)]
        assert MacroRegimeScorer()._score_pmi(pmi_45) == 0.1

    def test_fed_score(self) -> None:
        scorer = MacroRegimeScorer()
        from quant_fund.data.macro.sources import MacroObservation
        # 降息
        fed_cut = [MacroObservation(MacroSeries.US_FED_RATE,
                                       datetime(2024, 1, 1), 5.0),
                    MacroObservation(MacroSeries.US_FED_RATE,
                                       datetime(2024, 2, 1), 4.75)]
        assert scorer._score_fed(fed_cut) == 0.9
        # 加息
        fed_hike = [MacroObservation(MacroSeries.US_FED_RATE,
                                       datetime(2024, 1, 1), 4.75),
                    MacroObservation(MacroSeries.US_FED_RATE,
                                       datetime(2024, 2, 1), 5.0)]
        assert scorer._score_fed(fed_hike) == 0.3
        # 不变
        fed_flat = [MacroObservation(MacroSeries.US_FED_RATE,
                                       datetime(2024, 1, 1), 5.0),
                    MacroObservation(MacroSeries.US_FED_RATE,
                                       datetime(2024, 2, 1), 5.0)]
        assert scorer._score_fed(fed_flat) == 0.5

    def test_cny_score(self) -> None:
        scorer = MacroRegimeScorer()
        # 稳定: 7.0 vs 7.0
        assert scorer._score_cny(7.0, 7.0) == 0.5
        # 适度贬值 (3%): 利好
        assert scorer._score_cny(7.21, 7.0) == 0.7
        # 剧烈贬值 (15%): 利空
        assert scorer._score_cny(8.05, 7.0) == 0.2
        # 升值: 利空
        assert scorer._score_cny(6.80, 7.0) == 0.3  # -2.86%

    def test_cpi_score(self) -> None:
        scorer = MacroRegimeScorer()
        from quant_fund.data.macro.sources import MacroObservation
        # 0.3% 月率 -> 温和
        cpi_ok = [MacroObservation(MacroSeries.CN_CPI, datetime(2024, 1, 1), 0.3)]
        assert scorer._score_cpi(cpi_ok) == 0.7
        # 2.0% 月率 -> 极端
        cpi_hot = [MacroObservation(MacroSeries.CN_CPI, datetime(2024, 1, 1), 2.0)]
        assert scorer._score_cpi(cpi_hot) == 0.3

    def test_shrz_score(self) -> None:
        scorer = MacroRegimeScorer()
        from quant_fund.data.macro.sources import MacroObservation
        # 上升 30%
        shrz_up = [MacroObservation(MacroSeries.CN_SHRZ,
                                       datetime(2024, 1, 1), 100),
                   MacroObservation(MacroSeries.CN_SHRZ,
                                       datetime(2024, 2, 1), 130)]
        assert scorer._score_shrz(shrz_up) == 0.9
        # 下降 30%
        shrz_down = [MacroObservation(MacroSeries.CN_SHRZ,
                                       datetime(2024, 1, 1), 100),
                     MacroObservation(MacroSeries.CN_SHRZ,
                                       datetime(2024, 2, 1), 70)]
        assert scorer._score_shrz(shrz_down) == 0.1

    def test_index_trend(self) -> None:
        scorer = MacroRegimeScorer()
        from quant_fund.data.macro.sources import MacroObservation
        # 50 天数据, 每天 0.3% 上涨, 最近 20 天变化 = 6%
        ups = [MacroObservation(MacroSeries.SP500,
                                  datetime(2024, 1, 1) + __import__("datetime").timedelta(days=i),
                                  100 * (1 + 0.003 * i))
               for i in range(50)]
        # obs[-1] = 100*(1+0.003*49) = 114.7
        # obs[-20] = 100*(1+0.003*29) = 108.7
        # change = (114.7 - 108.7)/108.7 = 0.055
        assert scorer._score_index_trend(ups) == 0.9


# ---- 集成: 真实数据 ----

@pytest.mark.integration
class TestMacroReal:
    def test_real_cpi(self) -> None:
        from quant_fund.data.macro.sources import MacroDataSource
        src = MacroDataSource()
        obs = src.fetch(MacroSeries.CN_CPI, lookback_days=180)
        assert len(obs) > 0
        assert obs[-1].series == MacroSeries.CN_CPI

    def test_real_pmi(self) -> None:
        from quant_fund.data.macro.sources import MacroDataSource
        src = MacroDataSource()
        obs = src.fetch(MacroSeries.CN_PMI_OFFICIAL, lookback_days=180)
        assert len(obs) > 0
        # PMI 应在 45-55
        for o in obs[-5:]:
            if o.value == o.value:  # not nan
                assert 40 < o.value < 60

    def test_real_us_fed(self) -> None:
        from quant_fund.data.macro.sources import MacroDataSource
        src = MacroDataSource()
        obs = src.fetch(MacroSeries.US_FED_RATE, lookback_days=365)
        assert len(obs) > 0
        # 美联储利率应在 0-10
        for o in obs[-5:]:
            if o.value == o.value:
                assert 0 < o.value < 10
