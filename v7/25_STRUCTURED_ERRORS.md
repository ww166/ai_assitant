# 25 · 结构化错误 v7(Structured Errors)

> v7 不变量 I-7 完整实施。

---

## 一、错误基类

```python
class V7Error(Exception):
    """v7 错误基类。所有 v7 错误必须继承此类。"""
    
    # 机器可读 code
    code: str = 'V7_ERROR'
    
    # 严重度
    severity: Literal['info', 'warning', 'error', 'critical'] = 'error'
    
    # 是否可重试
    retryable: bool = False
    
    # structured details
    details: dict = field(default_factory=dict)
    
    # 开发者指导(可选)
    dev: str | None = None
    
    # 文档链接
    docs_url: str | None = None
    
    # 时间
    timestamp: datetime = field(default_factory=utcnow)
    
    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        severity: str | None = None,
        retryable: bool | None = None,
        details: dict | None = None,
        dev: str | None = None,
        docs_url: str | None = None,
    ):
        super().__init__(message)
        if code: self.code = code
        if severity: self.severity = severity
        if retryable is not None: self.retryable = retryable
        if details: self.details = details
        if dev: self.dev = dev
        if docs_url: self.docs_url = docs_url
    
    def to_dict(self) -> dict:
        """序列化(只 code + details,不 message)。"""
        return {
            'code': self.code,
            'severity': self.severity,
            'retryable': self.retryable,
            'details': self.details,
            'dev': self.dev,
            'docs_url': self.docs_url,
            'timestamp': self.timestamp.isoformat(),
            'message': str(self),  # 仅 logging,不是 API
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'V7Error':
        """反序列化。"""
        return cls(
            message=data.get('message', ''),
            code=data.get('code'),
            severity=data.get('severity'),
            retryable=data.get('retryable'),
            details=data.get('details'),
            dev=data.get('dev'),
            docs_url=data.get('docs_url'),
        )
```

---

## 二、错误分类

### 2.1 顶级分类

```python
# === Goal / Task 相关 ===
class GoalAlreadyAchievedError(V7Error):
    code = 'GOAL_ALREADY_ACHIEVED'

class GoalValidationError(V7Error):
    code = 'GOAL_VALIDATION_FAILED'

class TaskNotFoundError(V7Error):
    code = 'TASK_NOT_FOUND'

# === Budget 相关 ===
class BudgetExhaustedError(V7Error):
    code = 'BUDGET_EXHAUSTED'

class IterationBudgetExhaustedError(V7Error):
    code = 'BUDGET_ITERATION_EXHAUSTED'
    retryable = False

class CostBudgetExhaustedError(V7Error):
    code = 'BUDGET_COST_EXHAUSTED'
    retryable = False

class TokenBudgetExhaustedError(V7Error):
    code = 'BUDGET_TOKEN_EXHAUSTED'
    retryable = False

# === Invariant 相关(v7 新增) ===
class InvariantViolationError(V7Error):
    code = 'INVARIANT_VIOLATION'
    severity = 'critical'
    retryable = False

class RequirementConsistencyError(InvariantViolationError):
    code = 'I8_REQUIREMENT_INCONSISTENT'

class TaskLivenessError(InvariantViolationError):
    code = 'I9_TASK_STALLED'

class DeadlockDetectedError(InvariantViolationError):
    code = 'I10_DEADLOCK_DETECTED'

class RaceConditionError(InvariantViolationError):
    code = 'I11_RACE_CONDITION'

class ConstraintPropagationError(InvariantViolationError):
    code = 'I12_PROPAGATION_FAILED'

# === Cache 相关 ===
class CacheInvariantViolation(InvariantViolationError):
    code = 'I4_CACHE_VIOLATION'

class ContextOverflowError(V7Error):
    code = 'CONTEXT_OVERFLOW'
    retryable = True                     # Compaction 后可重试

# === LLM 相关 ===
class LLMError(V7Error):
    code = 'LLM_ERROR'
    retryable = True

class LLMRateLimitError(LLMError):
    code = 'LLM_RATE_LIMIT'
    retryable = True

class LLMTimeoutError(LLMError):
    code = 'LLM_TIMEOUT'
    retryable = True

class LLMContextOverflowError(LLMError):
    code = 'LLM_CONTEXT_OVERFLOW'
    retryable = False                    # 必须 compaction

class LLMHallucinationError(V7Error):
    code = 'LLM_HALLUCINATION_DETECTED'
    retryable = False

# === Resource 相关 ===
class SandboxUnreachableError(V7Error):
    code = 'SANDBOX_UNREACHABLE'
    retryable = True

class ResourceNotFoundError(V7Error):
    code = 'RESOURCE_NOT_FOUND'

class ResourceLockedError(V7Error):
    code = 'RESOURCE_LOCKED'
    retryable = True

# === Permission 相关 ===
class PermissionDeniedError(V7Error):
    code = 'PERMISSION_DENIED'
    severity = 'error'
    retryable = False

class PolicyViolationError(V7Error):
    code = 'POLICY_VIOLATION'
    retryable = False

# === Schema 相关 ===
class SchemaValidationError(V7Error):
    code = 'SCHEMA_VALIDATION'
    retryable = False

# === Multi-Agent 相关(v7 新增) ===
class ConsensusFailedError(V7Error):
    code = 'CONSENSUS_FAILED'
    retryable = False

class CNPNoBidError(V7Error):
    code = 'CNP_NO_BID'

class ContractBreachError(V7Error):
    code = 'CONTRACT_BREACH'

# === Supervisor 相关(v7 新增) ===
class SupervisorInterventionError(V7Error):
    code = 'SUPERVISOR_INTERVENTION'

# === Safety 相关 ===
class SafetyViolationError(V7Error):
    code = 'SAFETY_VIOLATION'
    severity = 'critical'
    retryable = False

class PromptInjectionDetectedError(V7Error):
    code = 'PROMPT_INJECTION'
    severity = 'critical'
    retryable = False
```

### 2.2 完整错误列表

```
总计: 50+ 个 V7Error 子类,覆盖:
- Goal/Task(5)
- Budget(4)
- Invariant(8)
- Cache(2)
- LLM(5)
- Resource(3)
- Permission(2)
- Schema(1)
- Multi-Agent(3)
- Supervisor(1)
- Safety(2)
- 加上通用 V7Error
```

---

## 三、错误分类器

```python
class ErrorCategory(str, Enum):
    """v7 错误类别。"""
    
    TRANSIENT = 'transient'              # 网络抖动,可 retry
    PERMANENT = 'permanent'              # 不可 retry
    RATE_LIMIT = 'rate_limit'            # 限流,backoff retry
    BUDGET = 'budget'                    # 预算,escalate
    INVARIANT = 'invariant'              # panic + log
    USER = 'user'                        # 用户错误,return
    SAFETY = 'safety'                    # 安全,立即停止

def classify_error(error: V7Error) -> ErrorCategory:
    """分类 v7 错误。"""
    
    if isinstance(error, (CacheInvariantViolation, InvariantViolationError)):
        return ErrorCategory.INVARIANT
    
    if isinstance(error, (IterationBudgetExhaustedError, CostBudgetExhaustedError, TokenBudgetExhaustedError)):
        return ErrorCategory.BUDGET
    
    if isinstance(error, LLMRateLimitError):
        return ErrorCategory.RATE_LIMIT
    
    if isinstance(error, (LLMError, LLMTimeoutError, SandboxUnreachableError, ResourceLockedError, ContextOverflowError)):
        return ErrorCategory.TRANSIENT
    
    if isinstance(error, SafetyViolationError):
        return ErrorCategory.SAFETY
    
    if isinstance(error, SchemaValidationError):
        return ErrorCategory.USER
    
    if isinstance(error, PermissionDeniedError):
        return ErrorCategory.PERMANENT
    
    if error.retryable:
        return ErrorCategory.TRANSIENT
    
    return ErrorCategory.PERMANENT
```

---

## 四、错误恢复策略

```python
class ErrorRecovery:
    """v7 错误恢复引擎。"""
    
    async def recover(
        self,
        error: V7Error,
        context: ErrorContext,
    ) -> RecoveryResult:
        """自动恢复。"""
        
        category = classify_error(error)
        
        if category == ErrorCategory.TRANSIENT:
            # 重试 with backoff
            if context.attempt_count < error.max_retries:
                await asyncio.sleep(self._backoff(context.attempt_count))
                return RecoveryResult.retry()
            return RecoveryResult.escalate()
        
        elif category == ErrorCategory.RATE_LIMIT:
            # 长 backoff
            await asyncio.sleep(60)
            if context.attempt_count < 3:
                return RecoveryResult.retry()
            return RecoveryResult.fallback()
        
        elif category == ErrorCategory.BUDGET:
            # 升级到用户
            return RecoveryResult.escalate(reason='budget_exhausted')
        
        elif category == ErrorCategory.INVARIANT:
            # 记录 + 不重试
            log.critical(f'invariant violation: {error}')
            return RecoveryResult.abort()
        
        elif category == ErrorCategory.SAFETY:
            # 立即停止
            return RecoveryResult.emergency_stop()
        
        elif category == ErrorCategory.PERMANENT:
            return RecoveryResult.abort()
        
        elif category == ErrorCategory.USER:
            return RecoveryResult.return_to_user(error)
        
        return RecoveryResult.no_recovery()
    
    def _backoff(self, attempt: int) -> float:
        """指数 backoff + jitter。"""
        base = 2 ** attempt
        jitter = random.uniform(0, 0.1 * base)
        return min(base + jitter, 60)
```

---

## 五、错误日志与告警

```python
class ErrorLogger:
    """v7 错误日志 + 告警。"""
    
    async def log(self, error: V7Error, context: ErrorContext) -> None:
        """记录错误。"""
        
        # 1. 结构化日志
        log_entry = {
            'code': error.code,
            'severity': error.severity,
            'retryable': error.retryable,
            'details': error.details,
            'context': context.to_dict(),
            'timestamp': error.timestamp.isoformat(),
        }
        
        if error.severity == 'critical':
            await self.critical_log(log_entry)
        elif error.severity == 'error':
            await self.error_log(log_entry)
        
        # 2. OTel Span error
        with tracer.start_as_current_span('v7.error', attributes={
            'error.code': error.code,
            'error.severity': error.severity,
        }) as span:
            span.record_exception(error)
        
        # 3. 告警(若是 critical)
        if error.severity == 'critical':
            await self.alert(error, context)
```

---

## 六、错误测试纪律

### 6.1 测试规范

```python
# ✅ 正确:断言 class + structured details
def test_iteration_budget_exhausted():
    with pytest.raises(IterationBudgetExhaustedError) as exc:
        kernel_loop(state_with_zero_iter_budget, ...)
    
    assert exc.value.code == 'BUDGET_ITERATION_EXHAUSTED'
    assert exc.value.retryable is False
    assert exc.value.details['budget_remaining'] == 0
    assert exc.value.details['iter_used'] == 100

# ❌ 错误:字符串匹配
def test_iteration_budget_bad():
    with pytest.raises(Exception) as exc:
        kernel_loop(state_with_zero_iter_budget, ...)
    assert "iteration" in str(exc.value)        # 禁止!
```

### 6.2 错误工厂

```python
# 提供工厂函数,简化构造
def make_error(code: str, **details) -> V7Error:
    """工厂函数。"""
    
    ERROR_MAP = {
        'GOAL_ALREADY_ACHIEVED': GoalAlreadyAchievedError,
        'BUDGET_ITERATION_EXHAUSTED': IterationBudgetExhaustedError,
        # ...
    }
    
    cls = ERROR_MAP.get(code)
    if cls is None:
        raise ValueError(f'unknown error code: {code}')
    
    return cls(message=code, details=details)
```

---

## 七、错误传播

### 7.1 错误链

```python
class ChainedV7Error(V7Error):
    """v7 错误链。"""
    
    def __init__(
        self,
        message: str,
        *,
        cause: V7Error | None = None,
        **kwargs,
    ):
        super().__init__(message, **kwargs)
        self.cause = cause
        if cause:
            self.details['cause_code'] = cause.code
            self.details['cause_details'] = cause.details
```

### 7.2 跨服务错误

```python
async def handle_error_in_mcp(error: V7Error) -> dict:
    """MCP 调用中的错误处理。"""
    
    return {
        'isError': True,
        'content': [
            {
                'type': 'text',
                'text': error.code,                  # MCP 错误用 code
            },
        ],
    }

async def handle_error_in_a2a(error: V7Error) -> dict:
    """A2A 调用中的错误处理(JSON-RPC 2.0)。"""
    
    return jsonrpc_error(
        code=map_v7_error_to_jsonrpc(error),       # 标准 JSON-RPC code
        message=error.code,
        data=error.to_dict(),
    )

def map_v7_error_to_jsonrpc(error: V7Error) -> int:
    """v7 error → JSON-RPC code。"""
    
    if isinstance(error, PermissionDeniedError):
        return -32003                             # 自定义:权限
    if isinstance(error, ResourceNotFoundError):
        return -32004                             # 自定义:资源
    if isinstance(error, InvariantViolationError):
        return -32603                             # internal error
    return -32603                                # 默认 internal error
```

---

## 八、错误 Dashboard

```python
class ErrorDashboard:
    """v7 错误 Dashboard 数据。"""
    
    async def get_metrics(self) -> ErrorMetrics:
        return ErrorMetrics(
            total_errors_24h=await self.count_since(now - timedelta(hours=24)),
            by_code=await self.group_by_code(),
            by_severity=await self.group_by_severity(),
            retry_rate=await self.compute_retry_rate(),
            mean_time_to_recovery=await self.compute_mttr(),
            top_errors=await self.top_errors(limit=10),
        )
```

---

## 九、案例研究

### 9.1 案例:LLM 失败

```python
try:
    result = await llm.generate(prompt)
except LLMRateLimitError as e:
    # retryable
    await asyncio.sleep(60)
    result = await llm.generate(prompt)
except LLMTimeoutError as e:
    # retryable
    if e.details['attempt'] < 3:
        result = await llm.generate(prompt)
except LLMContextOverflowError as e:
    # not retryable directly,需要 compaction
    await compact(session)
    result = await llm.generate(prompt)         # 可能仍失败
except LLMHallucinationError as e:
    # not retryable
    await supervisor.intervene()
    result = None
```

### 9.2 案例:死锁

```python
try:
    state = await kernel_loop(state)
except DeadlockDetectedError as e:
    # recovery 自动启动
    await recovery.handle(e)
    # 重新尝试
    state = await kernel_loop(state)
```

---

## 十、与其他不变量集成

| 不变量 | 与错误关系 |
|--------|-----------|
| I-7 Structured Errors | 主体(本文) |
| I-2 Observation | 错误也是 observation |
| I-3 Replayable | 错误可重放 |
| I-6 OTel | error span |

---

## 十一、反思

**反思 1**:错误数量
- 50+ 错误覆盖主流场景
- 项目可扩展

**反思 2**:可重试性
- retryable 字段关键
- 区分 TRANSIENT vs PERMANENT

**反思 3**:测试纪律
- 测试 class + details,不是 message
- 需要团队纪律

**反思 4**:错误可观察性
- OTel 错误 span
- Dashboard 实时监控

---

> **下一篇**:[31_DELEGATION.md](./31_DELEGATION.md) — Delegate