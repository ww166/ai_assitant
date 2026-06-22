# 35 · 拍卖式任务分配(Auction-based Task Allocation)

> **v7 核心创新**——用拍卖机制解决多 Agent 资源竞争。源自 Vickrey 1961 第二价格拍卖 + Combinatorial Auction。

---

## 一、为什么需要拍卖

### 1.1 Contract Net 的局限

CNP 适合"分配单任务",但不适合"竞争性资源分配":
- 多个任务竞争同一资源
- 资源分配 + 价格

### 1.2 拍卖适用场景

- **共享资源**:GPU / API quota / 数据库连接
- **预算约束**:成本受限
- **竞争性场景**:多个 Agent 想要同一资源

---

## 二、拍卖类型

### 2.1 4 种主要拍卖

| 类型 | 描述 | 适用 |
|------|------|------|
| **English Auction** | 价格上升,最高价得 | 艺术品 |
| **Dutch Auction** | 价格下降,第一个出价者得 | 鲜花 |
| **First-Price Sealed** | 密封投标,最高价得 | 政府采购 |
| **Vickrey (Second-Price)** | 密封投标,次高价得 | eBay |

### 2.2 v7 选择:Vickrey + Combinatorial

- Vickrey:激励兼容(诚实投标最优)
- Combinatorial:支持资源包投标

---

## 三、Vickrey 第二价格拍卖

### 3.1 规则

- 每个 bidder 提交密封投标
- 最高价赢得
- 支付第二高的价格
- 理论:诚实是最优策略(Vickrey 1961)

### 3.2 v7 实施

```python
@dataclass
class VickreyAuction:
    """v7 Vickrey 第二价格拍卖。"""
    
    id: AuctionId
    item: AuctionItem                                # 资源 / 任务
    bidders: list[AgentId]
    
    # 时间
    start_time: datetime
    bid_deadline: datetime
    reveal_deadline: datetime
    
    # 状态
    status: AuctionStatus                            # open|bidding_closed|revealing|completed|cancelled
    
    # 结果
    bids: dict[AgentId, Bid] = {}
    winner: AgentId | None = None
    winning_price: float | None = None
    
    # 元数据
    reserve_price: float | None = None              # 最低成交价

@dataclass
class Bid:
    """v7 投标。"""
    
    bidder: AgentId
    auction_id: AuctionId
    
    # 投标值
    bid_value: float                                 # 投标金额(对资源的估值)
    
    # 加密承诺(防止 sniping)
    commitment: str                                  # hash(bid_value + nonce)
    
    # 时间
    submitted_at: datetime
    
    # 元数据
    reasoning: str                                   # 为何投这个价

async def run_vickrey(auction: VickreyAuction) -> AuctionResult:
    """运行 Vickrey 拍卖。"""
    
    # 1. 收集 bids
    while utcnow() < auction.bid_deadline:
        bid = await collect_next_bid(auction)
        if bid:
            auction.bids[bid.bidder] = bid
    
    # 2. 揭示 bids(用 commitment 验证)
    revealed = []
    for bidder, bid in auction.bids.items():
        if verify_commitment(bid.commitment, bid.bid_value):
            revealed.append(bid)
    
    # 3. 选最高价
    revealed.sort(key=lambda b: b.bid_value, reverse=True)
    
    if not revealed:
        return AuctionResult(success=False, reason='no_bids')
    
    winner = revealed[0]
    
    # 4. 第二价成交
    if len(revealed) > 1:
        second_price = revealed[1].bid_value
    else:
        second_price = auction.reserve_price or winner.bid_value
    
    auction.winner = winner.bidder
    auction.winning_price = second_price
    
    return AuctionResult(
        success=True,
        winner=winner.bidder,
        price=second_price,
    )
```

### 3.3 Sniping 防护

```python
class SnipingProtection:
    """v7 Sniping 防护。"""
    
    # 如果最后 N 秒有新 bid,延长拍卖
    extension_threshold_seconds: int = 30
    extension_duration_seconds: int = 60
    
    def on_new_bid(self, auction: VickreyAuction, bid: Bid) -> None:
        """新 bid 时检查延长。"""
        
        time_remaining = (auction.bid_deadline - utcnow()).total_seconds()
        
        if time_remaining < self.extension_threshold_seconds:
            # 延长
            auction.bid_deadline += timedelta(seconds=self.extension_duration_seconds)
            notify_bidders(auction, 'deadline_extended')
```

---

## 四、Combinatorial Auction(组合拍卖)

### 4.1 问题

当 Agent 需要多个资源时,独立拍卖可能给出次优解:

```
资源 A, B, C
Agent 1: 想要 A + B(估值 100)
Agent 2: 想要 A(估值 60)
Agent 3: 想要 B(估值 50)

独立拍卖:
- A → Agent 1(60)
- B → Agent 3(50)
- 总价值:110

组合拍卖:
- A + B → Agent 1(100)
- 总价值:100(但 Agent 1 满意)
```

### 4.2 组合投标

```python
@dataclass
class CombinatorialBid:
    """v7 组合投标。"""
    
    bidder: AgentId
    auction_id: AuctionId
    
    # 资源组合
    bundle: list[ResourceId]
    
    # 估值(对整个 bundle)
    bid_value: float
    
    # XOR(互斥):一次只能中一个 bundle
    xor_group: int | None
    
    # 时间
    submitted_at: datetime
```

### 4.3 Winner Determination Problem (WDP)

组合拍卖的赢家决定是 NP-hard:

```python
async def solve_wdp(
    items: list[ResourceId],
    bids: list[CombinatorialBid],
) -> AuctionResult:
    """解决 WDP(用启发式或 ILP)。"""
    
    # 用 OR-Tools / Gurobi 求解
    from ortools.sat.python import cp_model
    
    model = cp_model.CpModel()
    
    # 变量:b_bidder 是否中标
    x = {i: model.NewBoolVar(f'bid_{i}') for i in range(len(bids))}
    
    # XOR 约束
    for group_id in set(b.xor_group for b in bids if b.xor_group is not None):
        group_bids = [i for i, b in enumerate(bids) if b.xor_group == group_id]
        model.Add(sum(x[i] for i in group_bids) <= 1)
    
    # 资源冲突约束(每个资源只能给一个 bidder)
    for item in items:
        bidders_of_item = [i for i, b in enumerate(bids) if item in b.bundle]
        model.Add(sum(x[i] for i in bidders_of_item) <= 1)
    
    # 目标:最大化总价值
    model.Maximize(sum(b.bid_value * x[i] for i, b in enumerate(bids)))
    
    # 求解
    solver = cp_model.CpSolver()
    status = solver.Solve(model)
    
    if status == cp_model.OPTIMAL:
        winners = [bids[i] for i in range(len(bids)) if solver.Value(x[i])]
        return AuctionResult(success=True, winners=winners)
```

---

## 五、v7 拍卖的差异

### 5.1 与标准拍卖的差异

| 维度 | 标准拍卖 | v7 拍卖 |
|------|---------|---------|
| 投标 | 数字 | 含 LLM 推理 |
| 时间 | 秒级 | 30-300s(LLM 慢) |
| 价值 | 价格 | 估值 + 推理 + 置信度 |
| 货币 | 钱 | 资源 / 任务 |

### 5.2 v7 扩展

```python
@dataclass
class V7Bid:
    """v7 扩展投标。"""
    
    bidder: AgentId
    auction_id: AuctionId
    
    # 估值
    bid_value: float
    
    # LLM 推理(为什么投这个价)
    reasoning: str
    confidence: float                               # 0.0-1.0
    
    # 替代方案
    alternatives: list[AlternativeBid]
    
    # 时间窗口
    availability: tuple[datetime, datetime]
    
    # 资源替代(若主资源不可用,愿意用什么替代)
    substitutes: list[ResourceId]
```

---

## 六、Double Auction(双边拍卖)

### 6.1 适用

当 supply 和 demand 都需要报价时(如 GPU 共享市场)。

### 6.2 简化实施

```python
class DoubleAuction:
    """v7 双边拍卖。"""
    
    def __init__(self):
        self.buy_bids: list[BuyBid] = []              # 买方报价
        self.sell_bids: list[SellBid] = []            # 卖方报价
    
    def add_buy_bid(self, bid: BuyBid) -> None:
        self.buy_bids.append(bid)
        self._match()
    
    def add_sell_bid(self, bid: SellBid) -> None:
        self.sell_bids.append(bid)
        self._match()
    
    def _match(self) -> None:
        """撮合买卖。"""
        # 按价格排序
        self.buy_bids.sort(key=lambda b: -b.price)
        self.sell_bids.sort(key=lambda b: b.price)
        
        # 撮合(买价 ≥ 卖价)
        for buy in self.buy_bids[:]:
            for sell in self.sell_bids[:]:
                if buy.price >= sell.price:
                    # 撮合成功
                    price = (buy.price + sell.price) / 2  # 中间价
                    trade(buy, sell, price)
                    self.buy_bids.remove(buy)
                    self.sell_bids.remove(sell)
                    break
```

---

## 七、与 CNP / Consensus 的关系

| 维度 | CNP | Auction | Consensus |
|------|-----|---------|-----------|
| 目的 | 任务分配 | 资源竞争 | 决策一致 |
| 投标 | 能力 + 方案 | 价格 | 投票 |
| 决定者 | Manager | 市场 | Majority |
| 适用 | 单任务 | 资源 | 决策 |

可组合:
- CNP + Auction:任务分配用拍卖定价
- Consensus + Auction:决策确定后用拍卖分配

---

## 八、案例研究

### 8.1 案例:GPU 共享

```python
# 场景:3 个 Agent 共享 1 个 GPU

gpu_auction = VickreyAuction(
    id='gpu_auction_001',
    item=AuctionItem(resource_id='gpu_01', quantity=1),
    bidders=[agent_a, agent_b, agent_c],
    bid_deadline=utcnow() + timedelta(minutes=5),
)

# Agent A 投标:$10(估值 $10)
# Agent B 投标:$8(估值 $8)
# Agent C 投标:$6(估值 $6)

# 结果:Agent A 获胜,支付 $8(第二价)
# → A 获得 GPU,B 和 C 等待或找替代
```

### 8.2 案例:任务包分配

```python
# 场景:5 个任务,3 个 Agent,组合投标

combinatorial_auction = CombinatorialAuction(
    items=[task_1, task_2, task_3, task_4, task_5],
    bids=[
        CombinatorialBid(bidder='a', bundle=['task_1', 'task_2'], bid_value=100),
        CombinatorialBid(bidder='b', bundle=['task_3'], bid_value=60),
        CombinatorialBid(bidder='c', bundle=['task_4', 'task_5'], bid_value=80),
    ],
)

# WDP 求解 → 最优分配
```

---

## 九、反思

**反思 1**:LLM 慢导致拍卖慢
- 5 min 投标期是底线
- 影响实时性

**反思 2**:WDP 复杂度
- 组合拍卖 WDP 是 NP-hard
- v7 用 OR-Tools(对小规模够用)

**反思 3**:Vickrey 假设
- 假设 bidder 独立 + 理性
- LLM Agent 不完全理性

**反思 4**:操纵风险
- 串通投标(shill bidding)
- v7 用历史行为 + 信誉系统

---

> **下一篇**:[40_MEMORY_ARCHITECTURE.md](./40_MEMORY_ARCHITECTURE.md) — 记忆架构