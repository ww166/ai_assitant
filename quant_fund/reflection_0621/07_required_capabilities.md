# 07 · 需修正/修复/推翻/添加的能力清单

> **本文目的**: 基于 01-06 的分析, 列出系统**必须**改进的具体能力,
> 给出**为什么 / 怎么做 / 验收标准**, 形成可执行的清单。

---

## 总体结构

按"修正/修复/推翻/添加" 四类组织:

| 类别 | 含义 | 当前比例 |
|------|------|----------|
| **修正** | 现有能力有 bug 或不准确 | 5% |
| **修复** | 现有架构有缺口/漏洞 | 30% |
| **推翻** | 现有方案根本不对, 需要重做 | 5% |
| **添加** | 需要全新能力 | 60% |

---

## 一、P0 (立即做, 1-2 月)

### 1.1 修正: 回测引擎的微观结构层

**为什么**:
- 当前回测假设"100% 成交" "昨收开盘" "无涨跌停约束"
- A 股实际有涨跌停拒单, 集合竞价跳空, T+1
- 实际 Sharpe 可能比回测低 30-50%

**怎么做**:

1. **涨跌停拒单模型**:
```python
def can_fill(order, bar, side):
    """Check if order can be filled at this bar."""
    if side == BUY and bar.high == limit_price(bar, direction="up"):
        return False  # 涨停, 买单不能成交
    if side == SELL and bar.low == limit_price(bar, direction="down"):
        return False  # 跌停, 卖单不能成交
    return True

def simulate_fill(order, bar, side, target_qty):
    """Simulate realistic fill considering limit lock."""
    if not can_fill(order, bar, side):
        return None
    # Volume check
    if order.quantity > bar.volume * 0.01:  # 超过 1% 日量
        # 部分成交
        fill_qty = min(order.quantity, bar.volume * 0.005)
        # 滑点
        slippage = impact_slippage(fill_qty, bar.volume)
    else:
        fill_qty = order.quantity
        slippage = 5  # 5 bps
    return Fill(...)
```

2. **集合竞价撮合**:
```python
def simulate_open_auction(bars_today, prev_bars):
    """Simulate 9:25 集合竞价, generate open price."""
    # 收集所有 buy/sell orders
    # 按"最大成交量"原则计算开盘价
    ...
```

3. **T+1 严格**:
```python
def can_sell(position, today_date):
    if position.last_buy_date == today_date:
        return False
    return True
```

4. **停牌处理**:
```python
def is_suspended(symbol, date):
    """Check if symbol is suspended on date."""
    return suspension_calendar.is_suspended(symbol, date)
```

5. **冲击成本模型**:
```python
def impact_slippage(order_qty, daily_volume, beta=0.6):
    """Market impact: square-root model."""
    if daily_volume == 0:
        return 100  # 无量
    participation = order_qty / daily_volume
    return 5 + beta * math.sqrt(participation) * 100  # bps
```

**验收**:
- [ ] 涨跌停拒单率与实际相符
- [ ] 滑点模型对大单/小单差异化
- [ ] 集合竞价产生合理开盘价
- [ ] T+1 严格执行
- [ ] 停牌日不成交
- [ ] 5 个策略重跑后 Sharpe 下降但仍 > 0
- [ ] 新增"微观保真度" 测试

### 1.2 修复: 数据源缺口

**为什么**:
- 实时/分钟/Tick 都没有
- 龙虎榜/涨停板/北向资金等 A 股特有数据缺
- 实盘前必须补

**怎么做**:

1. **实时报价 (Level 1)**:
   - 通过券商 API (开户后获取)
   - 频率: 3 秒一次
   - 字段: 价格/量/盘口

2. **分钟线**:
   - 1M/5M/15M/30M/60M
   - 通过 akshare 获取历史
   - 通过券商 API 实时

3. **龙虎榜**:
   - 每日 T+1
   - 通过 akshare
   - 历史可回溯

4. **涨停板实时**:
   - 盘中实时监控
   - 通过 akshare 或券商 API

5. **北向资金**:
   - 实时净流入
   - 通过港交所/同花顺/东方财富

6. **公告/事件**:
   - 巨潮资讯网/上交所/深交所
   - 实时爬虫
   - 关键词过滤

7. **融资融券**:
   - 沪深交易所每日
   - 通过 akshare

8. **基金重仓**:
   - 季报披露 (1/4/7/10 月)
   - 通过 akshare/同花顺

**验收**:
- [ ] 实时报价延迟 < 5 秒
- [ ] 分钟线完整
- [ ] 龙虎榜可查询 2010 至今
- [ ] 涨停板实时事件流
- [ ] 北向资金实时
- [ ] 公告 T+0 推送
- [ ] 融资融券日度
- [ ] 基金重仓季度更新

### 1.3 修复: 合规与监管

**为什么**:
- 实盘前必须满足程序化交易报告
- 异常交易可被监管
- 不合规的 alpha 赚不到钱

**怎么做**:

1. **撤单率监控**:
```python
class ComplianceMonitor:
    def check_cancel_rate(self, account):
        cancel_rate = self.fills.cancelled / self.fills.submitted
        if cancel_rate > 0.99 and self.fills.submitted > 1000:
            return ComplianceAlert("HIGH_CANCEL_RATE", severity="WARNING")
        return None
```

2. **申报频率限制**:
```python
def check_submit_rate(account, window_seconds=1):
    if account.submit_count_in_window > 300:
        raise ComplianceError("高频交易申报")
```

3. **异常交易自检**:
```python
def check_self_trading(orders):
    """检查自己账户之间的对倒."""
    for i, o1 in enumerate(orders):
        for o2 in orders[i+1:]:
            if o1.symbol == o2.symbol and o1.side != o2.side:
                if abs(o1.timestamp - o2.timestamp) < timedelta(seconds=1):
                    return Alert("SELF_TRADING")
```

4. **价格偏离检查**:
```python
def check_price_deviation(order, market_price, threshold=0.02):
    deviation = abs(order.price - market_price) / market_price
    if deviation > threshold:
        return Alert("PRICE_DEVIATION")
```

5. **程序化报告生成**:
```python
def generate_compliance_report(account, period):
    """生成程序化交易报告 (提交给交易所)."""
    return {
        "account": account,
        "period": period,
        "strategy": "...",
        "n_orders": ...,
        "n_fills": ...,
        "cancel_rate": ...,
        "submit_rate": ...,
        "max_position": ...,
    }
```

**验收**:
- [ ] 撤单率 < 99% 强制
- [ ] 申报速率 < 300/s
- [ ] 自买自卖检测
- [ ] 价格偏离告警
- [ ] 程序化报告自动生成
- [ ] 异常时自动暂停交易

### 1.4 添加: A 股特有策略

**为什么**:
- 现有 5 个策略都是教科书, 没体现 A 股特色
- 散户/游资 是我们这个量级的主要对手
- 必须有"我们赚他们钱" 的策略

**怎么做**:

1. **涨停板策略**:
   - 强势涨停次日高开策略
   - 涨停封单量过滤
   - 题材强度评分

2. **龙虎榜跟随**:
   - 知名游资净买入 → 次日跟随
   - 多席位协同信号
   - 游资胜率统计

3. **公告事件驱动**:
   - 业绩超预期 / 重大合同 / 资产重组
   - 实时公告解析
   - 关键词触发

4. **题材/概念轮动**:
   - 行业景气度
   - 概念热度 (搜索指数/雪球讨论)
   - 板块轮动

5. **北向资金跟随**:
   - 连续净流入 → 加仓
   - 个股北向持股上升

6. **回购/增持跟随**:
   - 大额回购 → 加分
   - 高管增持 → 强信号

7. **融资融券情绪**:
   - 融资余额变化
   - 融券余额变化
   - 杠杆情绪判断

**验收**:
- [ ] 涨停板策略 Sharpe > 0
- [ ] 龙虎榜策略 Sharpe > 0
- [ ] 事件策略 Sharpe > 0
- [ ] 题材策略 Sharpe > 0
- [ ] 北向策略 Sharpe > 0
- [ ] 5 个新策略回测通过

### 1.5 添加: 风险预算与多策略组合

**为什么**:
- 单策略不可靠
- 多策略组合才能稳定
- 风险预算 = 控制总敞口

**怎么做**:

1. **多策略组合**:
```python
class PortfolioAllocator:
    def allocate(self, strategies, risk_budget):
        """Allocate risk budget across strategies."""
        # 等风险预算
        # 或 risk parity
        # 或 mean-variance
        ...
```

2. **风险平价**:
```python
def risk_parity_weights(strategies, target_risk):
    """每个策略贡献相同风险."""
    # 根据历史波动率倒数加权
    ...
```

3. **动态再平衡**:
```python
def rebalance(portfolio, frequency="weekly"):
    """按频率重新平衡各策略权重."""
    ...
```

4. **市场状态检测**:
```python
def detect_regime(market_data):
    """检测市场状态: 牛/熊/震荡/危机."""
    # 趋势强度
    # 波动率
    # 宽度
    # 流动性
    ...
```

5. **Regime 自适应**:
```python
def adaptive_strategy_weights(regime, strategies):
    """根据市场状态调整策略权重."""
    if regime == "CRASH":
        return {"defensive": 1.0, "trend": 0, "mean_reversion": 0, ...}
    elif regime == "BULL":
        return {"trend": 0.5, "momentum": 0.3, "factor": 0.2, ...}
    ...
```

**验收**:
- [ ] 多策略组合回测 Sharpe > 0
- [ ] 风险预算严格控制
- [ ] 动态再平衡按时执行
- [ ] Regime 检测准确率 > 70%
- [ ] 自适应策略在熊市亏损 < 单一策略

---

## 二、P1 (近期做, 3-4 月)

### 2.1 添加: 实时监控与告警

**为什么**:
- 7x24 实盘运行必须有问题快速告警
- 异常时人工介入

**怎么做**:

1. **实时 PnL 监控**:
   - 当前总权益
   - 当日 PnL
   - 当周/当月 PnL
   - 持仓 PnL 实时

2. **告警系统**:
   - 严重度分级 (INFO/WARNING/CRITICAL)
   - 通知渠道: 控制台/邮件/微信/Telegram/钉钉
   - 自动重试/升级

3. **健康检查**:
   - 数据源: 心跳 30s
   - 策略: 心跳 60s
   - 持仓: 心跳 10s
   - Broker: 心跳 30s

4. **自动恢复**:
   - 进程死了 → systemd 拉起
   - 数据拉取失败 → 重试 + 切换数据源
   - 策略出错 → 暂停 + 告警

5. **灾备**:
   - 配置文件: Git 备份
   - 数据: 异地备份
   - 代码: GitHub

**验收**:
- [ ] PnL 实时更新
- [ ] 告警 5 分钟内触达
- [ ] 健康检查每分钟一次
- [ ] 进程死了 1 分钟内恢复
- [ ] 灾备演练通过

### 2.2 修复: 策略参数寻优

**为什么**:
- 当前参数都是默认, 没做寻优
- 容易过拟合
- 实盘参数需要稳健

**怎么做**:

1. **Walk-Forward 优化**:
```python
def walk_forward_optimize(strategy, data, train_period=2y, test_period=6m):
    """Walk-forward: train on past, test on future."""
    for window in rolling_windows(data, train_period, test_period):
        best_params = optimize(strategy, window.train)
        test_result = run(strategy, best_params, window.test)
        yield best_params, test_result
```

2. **交叉验证**:
```python
def purged_kfold(data, n_splits=5, embargo_pct=0.01):
    """Time-series CV with embargo."""
    ...
```

3. **过拟合检测**:
   - 参数敏感度测试
   - 样本外表现
   - 多次随机种子验证

4. **鲁棒参数选择**:
   - 平均参数 vs 最优参数
   - 参数稳定性分析
   - 参数区间选择

**验收**:
- [ ] Walk-forward 回测实现
- [ ] 过拟合检测机制
- [ ] 参数稳定性报告
- [ ] 样本外测试通过

### 2.3 添加: 宏观数据接入

**为什么**:
- A 股受全球因素影响
- 美元/美股/北向/商品 是重要的择时信号

**怎么做**:

1. **美元指数 (DXY)**: 实时, 来自 Investing.com
2. **美股 (标普/纳指)**: 实时, 来自新浪/东方财富
3. **人民币汇率**: 实时
4. **北向资金**: 实时, 来自港交所
5. **黄金/原油/铜**: 实时
6. **VIX**: 实时
7. **中国 PMI/CPI/PPI**: 月度
8. **美国 CPI/PMI/非农**: 月度
9. **事件日历**: 维护

**验收**:
- [ ] 9 个宏观数据源接入
- [ ] 实时更新
- [ ] 事件日历自动维护
- [ ] 宏观择时信号测试

### 2.4 添加: 套利工具

**为什么**:
- 套利是稳定 alpha
- 与方向性策略互补
- A 股有多种套利机会

**怎么做**:

1. **ETF 套利**:
   - 折溢价监控
   - 申赎套利
   - 瞬时套利 (T+0)

2. **可转债套利**:
   - 转股溢价率
   - 强赎博弈
   - 下修博弈

3. **股指期货期现套利**:
   - 升贴水监控
   - 现货 + 期货 组合
   - 吃贴水

4. **跨期套利**:
   - 近月 vs 远月
   - 价差回归

**验收**:
- [ ] ETF 套利年化 > 5%
- [ ] 可转债套利 Sharpe > 1
- [ ] 股指期现套利 Sharpe > 1
- [ ] 跨期套利 Sharpe > 1

### 2.5 添加: 人工干预机制

**为什么**:
- 系统再智能, 也需要人能随时接管
- 紧急停机 / 暂停 / 改策略 / 改参数
- 详见 10_human_override_design.md

**怎么做**:
- CLI 工具
- Web UI
- Telegram Bot
- 配置文件热更新
- 详见 10

**验收**:
- [ ] 紧急停机 < 5 秒
- [ ] 暂停/恢复 < 5 秒
- [ ] 参数热更新 < 1 分钟
- [ ] 改策略 < 1 分钟
- [ ] 4 个接入点全部支持

---

## 三、P2 (中期做, 5-8 月)

### 3.1 添加: 跨市场配置

**为什么**:
- A 股单一市场风险大
- 跨市场可以分散
- 5 年目标管理 $50M+, 必须多市场

**怎么做**:

1. **沪深港通**: 北向资金, 标的池
2. **港股配置**: 港股通
3. **美股配置**: 老虎/富途/IB
4. **债券**: 国债 ETF
5. **商品**: 黄金/原油 ETF
6. **现金管理**: 货币基金

**验收**:
- [ ] 港股交易接口
- [ ] 美股交易接口
- [ ] 大类资产配置
- [ ] 风险预算跨市场

### 3.2 添加: 高级衍生品

**为什么**:
- 对冲风险
- 增强收益
- 高级策略

**怎么做**:

1. **股指期货对冲**:
   - 现货 beta 计算
   - 动态对冲
   - 基差风险

2. **期权策略**:
   - Covered call
   - Protective put
   - Collar (领子)
   - 跨式/宽跨式

3. **场外衍生品**:
   - 收益互换 (TRS)
   - 雪球结构

**验收**:
- [ ] 股指期货对冲实现
- [ ] 期权策略回测
- [ ] 雪球结构接入

### 3.3 添加: AI/ML 增强

**为什么**:
- AI 可以发现非线性规律
- 替代部分人工分析
- 增强信号

**怎么做**:

1. **新闻情绪分析** (NLP):
   - 公告/新闻实时分析
   - 情绪打分
   - 重大事件预警

2. **股价预测** (深度学习):
   - LSTM/Transformer
   - 多因子输入
   - 短期预测

3. **异常检测** (Autoencoder):
   - 持仓/市场异常
   - 监管风险预警
   - 系统健康监控

4. **强化学习** (策略):
   - 端到端策略
   - 模拟环境训练
   - 严格风控

**验收**:
- [ ] NLP 情绪信号 > 0 信息比
- [ ] 股价预测 F1 > 0.55
- [ ] 异常检测召回率 > 90%
- [ ] RL 策略 Sharpe > 0.5

### 3.4 添加: 私募合规

**为什么**:
- Year 2 起接外部资金
- 私募备案/合规必要
- 客户信任

**怎么做**:

1. **私募基金管理人备案** (中基协)
2. **私募产品备案**
3. **信息披露** (月报/季报/年报)
4. **客户适当性**
5. **反洗钱 (AML)**
6. **投资者教育**

**验收**:
- [ ] 备案完成
- [ ] 信息披露自动化
- [ ] 客户管理系统
- [ ] 适当性管理
- [ ] AML 检查

---

## 四、P3 (远期做, 9-18 月)

### 4.1 添加: 另类数据

**卫星图像/物流/支付**:
- 卫星图像 → 工业活动
- 物流数据 → 消费
- 支付数据 → 消费

### 4.2 添加: 全球市场

**美股/港股/欧股/日股/新兴市场**:
- 多市场策略
- 全球宏观

### 4.3 添加: 智能运维

**AIOps**:
- 自动异常检测
- 自动根因分析
- 自动恢复

### 4.4 添加: 团队管理

**多研究员协作**:
- 共享数据
- 共享策略
- 共享风控
- 共享盈亏

---

## 五、推翻 (少量重做)

### 5.1 推翻: 信号系统

**原因**:
- 当前 7 个技术指标都是教科书
- 没有 A 股特色
- 因子单一

**重做**:
- 因子库: 价值/质量/成长/动量/波动率/规模/股息/资金流/情绪
- 多类因子融合
- A 股特有因子: 涨停/龙虎榜/北向/增减持

### 5.2 推翻: 单策略框架

**原因**:
- 当前每个策略独立运行
- 实际应该组合运行
- 应该有"投资组合" 概念

**重做**:
- 策略 + 组合两层架构
- 策略输出信号
- 组合层做权重分配

### 5.3 推翻: 数据存储

**原因**:
- 当前纯 Parquet
- 查询慢
- 不能 JOIN
- 未来需要多市场多频率

**重做**:
- DuckDB 嵌入式分析数据库 (本地查询)
- ClickHouse 分布式 (生产)
- 时序数据库 (InfluxDB/TimescaleDB) (高频)

---

## 六、总结

### 6.1 关键指标

| 指标 | 现状 | 目标 |
|------|------|------|
| 测试覆盖率 | 77% | 85%+ |
| 数据源 | 2 个 (akshare/baostock) | 10+ |
| 策略数 | 5 | 15+ |
| 实时数据 | 无 | 全市场 Level 1 |
| 监控告警 | 弱 | 完整 |
| 合规 | 0 | 程序化报告 + 异常监控 |
| 实盘能力 | 无 | 可立即上 |
| 文档 | 5 篇 | 完整 + 自动生成 |

### 6.2 时间表

| 阶段 | 时间 | 关键交付 |
|------|------|----------|
| v0.2 | M1-2 | 回测修复 + 数据 + 合规 + A 股策略 |
| v0.3 | M3-4 | 监控告警 + 寻优 + 宏观 + 套利 + 人工干预 |
| v0.4 | M5-6 | 跨市场 + 衍生品 + AI + 私募合规 |
| v1.0 | M6-12 | 实盘 + 程序化报告 + 风控 + 灾备 |
| v2.0 | Y2+ | 全球 + AI/ML + 智能运维 |

### 6.3 资源需求

**人**:
- Year 1: 1 人 + AI
- Year 2: 1-2 人
- Year 3: 2-3 人
- Year 4-5: 5-8 人

**钱**:
- Year 1: $5-20K (软件 + 数据)
- Year 2: $20-50K
- Year 3: $50-200K
- Year 4-5: $200-1000K

**时间**:
- 实现 + 测试: 6-12 月
- 稳定运行: 12-24 月
- 规模化: 24-36 月

### 6.4 风险

| 风险 | 概率 | 影响 | 缓解 |
|------|------|------|------|
| 监管收紧 | 高 | 高 | 提前合规, 多策略, 低频 |
| 量化拥挤 | 高 | 中 | 找差异化策略, 反向 |
| 黑天鹅 | 中 | 高 | 风控, 分散, 流动性 |
| 技术故障 | 中 | 高 | 灾备, 监控, 重试 |
| 团队不稳定 | 中 | 高 | 文档, 知识库 |
| 数据失效 | 中 | 中 | 多源, 校验 |

**结论**: 这个清单**必须** 在 6-12 个月内完成 P0+P1, 否则我们的系统
**没有实盘价值**。这是生存问题, 不是优化问题。

