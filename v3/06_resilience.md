# 06 · 弹性工程（Resilience）

> 失败是常态。借鉴分布式系统成熟模式（重试/熔断/舱壁/降级）+ v2 的工业级设计 <sup>[已验证·v2 内部引用]</sup>。
> v3 的 Checkpoint 设计与 Claude Code 官方一致 <sup>[已验证·官方](https://code.claude.com/docs/en/checkpointing.md)</sup>。

---

## 一、失败点全景

```
┌─────────────────────────────────────────────────┐
│ L1: LLM 层                                       │
│   - provider 宕机、超时、限流、低质量               │
│ L2: 工具层                                       │
│   - tool 不可用、超时、错误结果                    │
│ L3: 数据层                                       │
│   - vector DB 不可用、SQLite 损坏、KG 查询失败     │
│ L4: 网络层                                       │
│   - 断连、DNS、TLS、高延迟                        │
│ L5: 资源层                                       │
│   - 内存耗尽（M1 16GB 频繁）、磁盘满、token 配额  │
│ L6: 推理层                                       │
│   - 推理超时、死循环、低置信度                     │
│ L7: 智能体层                                     │
│   - 卡死、崩溃、sub-agent 隔离失败                 │
│ L8: 沙箱层                                       │
│   - Docker 异常、Seatbelt profile 失效            │
└─────────────────────────────────────────────────┘
```

---

## 二、核心模式

### 2.1 重试（Retry）

**指数退避 + 抖动**（AWS 风格）：

```python
def retry_with_backoff(fn, max_attempts=3, base_ms=200, max_ms=10000):
    for attempt in range(max_attempts):
        try:
            return fn()
        except RetryableError as e:
            if attempt == max_attempts - 1:
                raise
            delay = min(max_ms, base_ms * (2 ** attempt))
            delay += random.uniform(0, base_ms)  # jitter
            time.sleep(delay / 1000)
        except NonRetryableError:
            raise
```

**可重试错误**：
- 网络超时、连接 reset
- Provider 5xx
- 限流（429 + Retry-After）
- SQLite 临时锁定

**不可重试**：
- 4xx 客户端错误（除 429）
- 认证失败
- 权限拒绝
- 业务规则违反

### 2.2 熔断器（Circuit Breaker）

```python
class CircuitBreaker:
    def __init__(self, fail_threshold=5, reset_ms=30000):
        self.fail_threshold = fail_threshold
        self.reset_ms = reset_ms
        self.fail_count = 0
        self.state = "CLOSED"  # CLOSED | OPEN | HALF_OPEN
        self.opened_at = None
    
    def call(self, fn):
        if self.state == "OPEN":
            if time.time() - self.opened_at > self.reset_ms / 1000:
                self.state = "HALF_OPEN"
            else:
                raise CircuitOpenError()
        
        try:
            result = fn()
            if self.state == "HALF_OPEN":
                self.state = "CLOSED"
                self.fail_count = 0
            return result
        except Exception as e:
            self.fail_count += 1
            if self.fail_count >= self.fail_threshold:
                self.state = "OPEN"
                self.opened_at = time.time()
            raise
```

**v3 应用**：
- 每个外部 LLM provider 一份熔断器
- 每个 tool 一份（如 WebFetch、Browser）
- 每个 MCP server 一份

### 2.3 舱壁（Bulkhead）

```python
# 资源池隔离
class ResourcePool:
    def __init__(self, name, max_concurrent=5, queue_size=100):
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.queue = asyncio.Queue(maxsize=queue_size)
    
    async def acquire(self):
        try:
            await asyncio.wait_for(
                self.semaphore.acquire(), 
                timeout=30
            )
        except asyncio.TimeoutError:
            raise BulkheadFull("pool exhausted")
    
    def release(self):
        self.semaphore.release()
```

**v3 舱壁划分**：
- `llm_cloud`（云端调用，5 并发）
- `llm_local`（本地 Ollama，2 并发）
- `tool_io`（文件/Shell，10 并发）
- `tool_browser`（浏览器，1 并发）
- `tool_computer`（Computer Use，1 并发）

### 2.4 超时管理

```python
# 三层超时
class TimeoutStack:
    def __init__(self):
        self.global_total = 600_000    # 10 分钟整个任务
        self.llm_call = 60_000        # 1 分钟 LLM 调用
        self.tool_io = 30_000         # 30s 工具 I/O
        self.tool_browser = 120_000   # 2 分钟 browser
        self.tool_computer = 180_000  # 3 分钟 computer use
```

**自适应超时**（基于历史 P95）：

```python
def adaptive_timeout(tool_name, percentile=0.95):
    history = get_latency_history(tool_name, window="1h")
    if len(history) < 30:
        return default_timeout(tool_name)
    return percentile(history, 95) * 1.5  # 留 50% 余量
```

### 2.5 限流（Rate Limit）

**v3 场景**：
- Anthropic API 有 TPM 限制（按 tier）
- 本地 Ollama 单模型只能 1 个并发

**实现**：
```python
class RateLimiter:
    def __init__(self, rps, burst):
        self.tokens = burst
        self.refill_rate = rps
        self.last_refill = time.time()
    
    def acquire(self):
        now = time.time()
        self.tokens = min(self.burst, self.tokens + (now - self.last_refill) * self.refill_rate)
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False
```

### 2.6 背压（Backpressure）

**v3 策略**：
- 队列上限：100 个 pending turn
- 队列满 → 拒绝新 turn + 提示用户
- UI 流式响应：消费者慢 → 暂停生产（丢弃中间 token，只保留最新）

---

## 三、降级策略矩阵

| 失败 | 一级降级 | 二级降级 | 三级（兜底） |
|------|---------|---------|------------|
| Anthropic 不可用 | OpenAI GPT-5.2 | DeepSeek V3 | 本地 Qwen |
| OpenAI 不可用 | DeepSeek V3 | 本地 Qwen | 本地 Phi |
| Ollama 7B 崩 | Ollama Phi | Apple FM | "请稍后" |
| 工具超时 | 重试 | 跳过该步 | 标记任务不完整 |
| 工具拒绝（permission） | 改用 read-only 替代 | 询问用户 | 跳过 |
| 向量库不可用 | 关键词（BM25） | 纯 LLM 回答 | "无相关信息" |
| 网络断 | 离线模式（仅本地） | 重试 + 退避 | 缓存结果 |
| 内存耗尽 | 卸载大模型 | 切换小模型 | Apple FM |
| 推理超时 | 返回部分结果 | 简化 task | 明确告知不完整 |
| 智能体死循环 | 强制中断（25 iter） | 状态重置 | 用户接管 |
| Computer Use 失败 | 改用 Browser API | 改用 Shell | 人工接管 |
| 沙箱崩溃 | 重启容器 | 切换到 host + Seatbelt | 拒绝执行 |

---

## 四、降级链（Degradation Chain）

```python
async def execute_with_fallback(primary_fn, fallbacks: list[Fallback]):
    """
    Primary → Fallback[0] → Fallback[1] → ... → Human
    """
    for i, level in enumerate([primary_fn] + fallbacks):
        try:
            result = await level.execute()
            if result.quality_score >= 0.5:  # 质量阈值
                return result
        except Exception as e:
            log(f"Fallback level {i} failed: {e}")
            record_metric(f"fallback.level_{i}.failed", 1)
            continue
    
    # 所有降级失败
    return FallbackResult(
        status="all_failed",
        message="All fallback levels exhausted",
        suggested_action="human_intervention"
    )
```

---

## 五、人工兜底（Human-in-the-Loop）

### 5.1 渐进式升级

| 级别 | 触发条件 | 行为 |
|------|---------|------|
| L1 自动 | 失败但有兜底 | 记录 + 继续 |
| L2 询问 | 工具需 ask 权限 | pause + 问用户 |
| L3 接管 | LLM 多次失败或用户主动 | pause + 保存状态 + 等待 |
| L4 紧急 | 危险操作 + 高不确定性 | 强制 confirm + 截图回传 |

### 5.2 Human Confirmation 协议

```python
async def ask_user(question: str, options: list[str], timeout_ms: int = 60000):
    # 1. 通过 TUI / Notification / Web UI 通知
    # 2. 等用户选择
    # 3. 超时 → 默认 deny
    response = await notify_user(
        question=question,
        options=options + ["Cancel"],
        timeout_ms=timeout_ms,
    )
    if response is None:
        return "deny"  # 默认 deny（fail-safe）
    return response
```

**fail-safe 原则**：超时默认拒绝，避免"等就同意"导致危险操作发生。

---

## 六、可观测整合

每个降级事件都产生 OTel span：

```python
with tracer.start_as_current_span("degradation", attributes={
    "degradation.level": level,
    "degradation.cause": str(cause),
    "degradation.user_impacted": user_impacted,
}):
    result = await execute_with_fallback(...)
```

接入 [07_observability] 告警：连续 5 分钟降级事件 > 10 → 通知用户。

---

## 七、优雅关闭（Graceful Shutdown）

```python
class GracefulShutdown:
    """SIGTERM/SIGINT 处理"""
    
    async def handle_signal(self, sig):
        # 1. 停止接收新请求
        self.accepting_new = False
        log("Shutdown: no new requests")
        
        # 2. 等待当前任务完成（最多 30s）
        try:
            await asyncio.wait_for(self.current_tasks, timeout=30)
        except asyncio.TimeoutError:
            log("Shutdown: tasks timeout, force cancelling")
            for task in self.current_tasks:
                task.cancel()
        
        # 3. 保存 checkpoint
        for session in self.active_sessions:
            session.checkpoint()
        
        # 4. 关闭连接
        await self.close_connections()
        
        # 5. 释放资源
        await self.release_resources()
```

应用：用户 Ctrl-C、launchd 卸载、系统关机。

---

## 八、与 v2 相比的关键简化

| v2 内容 | v3 处理 | 简化原因 |
|--------|--------|---------|
| 21 章节（FMEA + 6 模式 + 兜底） | 6 模式 + 矩阵 + 链 | 模式不变，去重复叙述 |
| 4 级人工介入 | 4 级（保留） | 已合理 |
| 异常分类码 30+ | 12 个核心分类 | 实用主义 |
| 单独"异常上下文采集" | 整合到 OTel | 避免双套机制 |

---

> 下一篇：[07_observability.md](./07_observability.md) — 可观测性
