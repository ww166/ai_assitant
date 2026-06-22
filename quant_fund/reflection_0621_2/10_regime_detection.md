# 10 · Regime 检测: 牛/熊/震荡的自动判定 (今日应用)

> **本文目的**: 记录 2026-06-22 今日手动判断 Regime 的过程, 自动化方案设计.
> reflection_0621_2/02 §B.6 提到业绩预增 "必须配合 Regime 检测", 但项目内没有实现.
> 今日 (6-22) 我手动判断了 Regime = 牛 (创业板 20 日 +10.69%), 方案部分依赖这个判断.

---

## 一. 今日 (2026-06-22) 手动 Regime 判断

### 1.1 数据

| 指数 | 最新 | 20 日涨跌 | 判定 |
|------|-----:|---------:|------|
| 沪深 300 | 5059.66 | +4.43% | 牛 |
| 上证指数 | 4163.10 | +1.22% | 震荡 |
| 深证成指 | 16372.50 | +4.97% | 牛 |
| 创业板指 | 4359.39 | **+10.69%** | **强牛** |

### 1.2 判定逻辑 (本次)

- 主用: 沪深 300 20 日涨幅
  - > +5% = 牛市
  - -5% ~ +5% = 震荡
  - < -5% = 熊市
- 今日沪深 300 +4.43% → 边界 (略低于 5%)
- 但创业板 +10.69% 极强
- 综合判定: **牛市** (但不极端强牛)

### 1.3 手动判定的问题

- 阈值是 hardcode 的 (5%, -5%)
- 5% 是不是合理? 没有数据支撑
- 不同指数 (沪深 300 / 创业板) 信号冲突时, 怎么加权?
- 手动判定 = 主观

---

## 二. Regime 自动检测设计

### 2.1 多指标融合

```python
def detect_regime(price_data, current_date):
    """
    Regime = {BULL, BEAR, SIDEWAYS, VOLATILE}
    融合多个指标.
    """
    signals = []
    
    # 1) 20 日涨幅 (趋势)
    ret_20 = price_data.close.pct_change(20).iloc[-1]
    if ret_20 > 0.05: signals.append(('trend', 'BULL'))
    elif ret_20 < -0.05: signals.append(('trend', 'BEAR'))
    else: signals.append(('trend', 'SIDEWAYS'))
    
    # 2) 60 日均线 vs 当前价
    ma60 = price_data.close.rolling(60).mean().iloc[-1]
    if price_data.close.iloc[-1] > ma60: signals.append(('ma60', 'BULL'))
    else: signals.append(('ma60', 'BEAR'))
    
    # 3) 20 日波动率
    vol_20 = price_data.close.pct_change().rolling(20).std().iloc[-1]
    annual_vol = vol_20 * (252 ** 0.5)
    if annual_vol > 0.30: signals.append(('vol', 'VOLATILE'))
    else: signals.append(('vol', 'NORMAL'))
    
    # 4) RSI 14
    delta = price_data.close.diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs.iloc[-1]))
    if rsi > 70: signals.append(('rsi', 'OVERBOUGHT'))
    elif rsi < 30: signals.append(('rsi', 'OVERSOLD'))
    
    # 5) 涨停数 / 跌停数比
    limit_up_count = ...
    limit_down_count = ...
    if limit_up_count / limit_down_count > 3: signals.append(('lz', 'BULL'))
    
    # 综合 (简单投票)
    bull_count = sum(1 for s in signals if s[1] in ['BULL'])
    bear_count = sum(1 for s in signals if s[1] in ['BEAR'])
    volatile_count = sum(1 for s in signals if s[1] in ['VOLATILE', 'OVERBOUGHT'])
    
    if bull_count >= 3: return 'BULL'
    if bear_count >= 3: return 'BEAR'
    if volatile_count >= 1: return 'VOLATILE'
    return 'SIDEWAYS'
```

### 2.2 工程实现位置

- 新文件: `quant_fund/regime/detector.py` (项目里已有 `regime/detector.py`, 但要补全)
- 接口: `regime = detector.detect(current_date)`
- 集成: `orchestrator/daily.py` 每天跑一次
- 用法: 策略根据 regime 自动启停

### 2.3 阈值校准 (待定)

当前硬编码的 5% / -5% 阈值, 需要**长周期回测校准**:
- 拉沪深 300 2010-2025 (15 年)
- 算每日的 20 日涨幅
- 标记历史"牛/熊/震荡" (用滚动 1 年涨幅)
- 找最优阈值

### 2.4 工期估计

- 基础实现: 1 周 (有现成接口)
- 阈值校准: 2 周 (需要长周期回测)
- 集成: 1 周
- 总计: 1 月

---

## 三. Regime 自适应的策略选择

### 3.1 不同 Regime 的策略组合

```python
def select_strategies_by_regime(regime):
    if regime == 'BULL':
        return {
            'active': ['宽基ETF (510300)', '行业ETF (半导体/科创)', '业绩预增 (牛市)'],
            'reduced': ['货币ETF'],
            'disabled': ['双低 (牛市转债溢价低, alpha 差)'],
        }
    elif regime == 'SIDEWAYS':
        return {
            'active': ['龙虎榜T+1 (主板可买)', '可转债双低', '宽基ETF'],
            'reduced': ['业绩预增 (无 alpha)'],
            'disabled': ['行业ETF (题材不延续)'],
        }
    elif regime == 'BEAR':
        return {
            'active': ['货币ETF', '红利ETF (510880)'],
            'reduced': ['宽基ETF'],
            'disabled': ['龙虎榜 (游资也亏)', '业绩预增 (负 alpha)', '双低 (债底失效)'],
        }
    elif regime == 'VOLATILE':
        return {
            'active': ['货币ETF'],
            'reduced': ['所有股票策略'],
            'disabled': [],
        }
```

### 3.2 今日 (2026-06-22) 的应用

| 策略 | 应该启用? | 实际启用? | 备注 |
|------|---------|---------|------|
| 宽基 ETF (510300) | ✅ 牛 | ✅ 20% | ✓ |
| 行业 ETF (半导体) | ✅ 牛 | ❌ (今日太高) | 改不追高 |
| 业绩预增 | ❌ 6月空窗 | ❌ | ✓ |
| 龙虎榜 T+1 | ⚠ 牛市涨停多, 可买少 | ✅ 6% | 实际只 2 只可买 |
| 可转债双低 | ⚠ 牛市 alpha 差 | ✅ 44% | ⚠ 牛市用双低 alpha 差 |
| 货币 ETF | ✅ 始终 | ✅ 30% | ✓ |

**今日方案的问题**:
- 双低 44% 仓位在牛市中, 预期 alpha 较低
- 但作为防御 / 流动性, 仍可保留
- 真正的"牛市配置"应该是: 宽基 + 行业 + 现金
- 今日方案偏保守 (因为业绩预增 + 龙虎榜可买都少)

### 3.3 改进方案

如果严格按 Regime 调整:
- 宽基 ETF: 30% (510300 沪深 300)
- 行业 ETF: 20% (513310 半导体 或 159995 芯片) - 牛市
- 龙虎榜 T+1: 6% (今日 2 只)
- 双低: 20% (减半, 防御)
- 现金: 24%
- 总 100%

这个组合更符合牛市 Regime.

---

## 四. Regime 的"惯性"问题

### 4.1 假信号

- 牛市初期: 大涨后回踩, 可能误判为震荡
- 牛市末期: 短期回调, 可能误判为熊市
- 解决方案: 用 60 日涨幅 而非 20 日 (滞后但稳定)

### 4.2 极端事件

- 2020-03 新冠: 1 周 -10%, 但很快反弹
- 2022-04 俄乌: 1 周 -7%
- 这些事件中, Regime 判定会快速切换, 策略频繁启停
- 解决方案: 加 "Regime 切换冷却期" (切换后 5 个交易日不再切)

### 4.3 实战问题

- Regime 切换 = 仓位调整 = 交易成本
- 频繁切换 = 磨损 alpha
- 建议: Regime 变化时, 5 个交易日内分批调整 (而非一次性)

---

## 五. 项目内现状 (量化基金 v0.5)

### 5.1 已有

- `quant_fund/regime/detector.py` - 有 `MarketRegime` 枚举和 `RegimeDetector` 类
- `quant_fund/strategies/multi_strategy.py` - 有 `RegimeAwareMultiStrategy`, 支持 regime-aware 权重

### 5.2 缺失

- 具体的多指标融合逻辑
- 阈值校准 (5% / -5% 是 hardcode 的)
- Regime 切换的实操流程 (5 天分批)
- 不同 Regime 对应的策略选择 (3.1 节的映射)

### 5.3 工期

- 完成 2.1 节基本实现: 1 周
- 2.3 节阈值校准: 2 周
- 集成 + 测试: 1 周
- 总计: 1 月

---

## 六. 推论

### 6.1 reflection_0621_2 的盲点

- 02 §B.6 提到"必须配合 Regime", 但没给具体怎么检测
- 04 §3.5 提到"Regime 检测模块" 是 P1, 没具体设计
- 05 §7.1 给了"沪深 300 20 日 < -10% = 熊市" 的硬规则, 但 5% 阈值没数据支撑
- **今日暴露**: 手动判断 Regime 是不可靠的, 必须自动化

### 6.2 立即可做 (本周)

- 在 `quant_fund/regime/detector.py` 中加 `detect()` 函数
- 用今日数据测试: 应该输出 "BULL" (沪深 300 +4.43%, 创业板 +10.69%)
- 集成到 `orchestrator/daily.py`

### 6.3 中期 (Month 1-2)

- 拉 2018-2024 沪深 300 全期, 校准阈值
- 实现 3.1 节的策略选择映射
- 实盘 paper trade 验证

---

## 七. 一句话总结

**Regime 检测必须自动化, 用 5+ 指标融合 (20日涨幅/MA60/波动率/RSI/涨跌停比). 今日 (6-22) 自动判定应为 BULL. 阈值 5%/-5% 是 hardcode, 需要 2018-2024 长周期校准. 工期 1 月.**
