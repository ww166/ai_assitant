# 111 · Fallback 策略 v7

> v7 Fallback = 多级降级 + 优雅失败 + 用户体验保障。

---

## 一、Fallback 框架

### 1.1 Fallback 链

```python
class FallbackChain(BaseModel):
    """v7 Fallback 链。"""
    
    # 主策略
    primary: FallbackStrategy
    
    # Fallback 列表(按优先级)
    fallbacks: list[FallbackStrategy]
    
    # 选择逻辑
    selection: Literal['sequential', 'parallel', 'priority']
    
    # 状态
    last_used: str | None

class FallbackStrategy(BaseModel):
    """v7 Fallback 策略。"""
    
    name: str
    description: str
    
    # 触发条件
    trigger_conditions: list[str]
    
    # 实现
    implementation: Callable
    
    # 适用场景
    applicable_for: list[str]
```

### 1.2 多级 Fallback

```
L0: 正常(主策略)
 ↓ (失败)
L1: Fallback 1(快速降级)
 ↓ (失败)
L2: Fallback 2(深度降级)
 ↓ (失败)
L3: 失败兜底(返回错误 + 通知用户)
```

---

## 二、LLM Fallback

### 2.1 Model Fallback 链

```python
class LLMFallbackChain:
    """v7 LLM Fallback 链。"""
    
    def __init__(self):
        self.models = [
            ModelConfig(name='claude-opus-4', priority=1, cost=15.0),
            ModelConfig(name='claude-sonnet-4.6', priority=2, cost=3.0),
            ModelConfig(name='claude-haiku-4.5', priority=3, cost=0.8),
            ModelConfig(name='gpt-4o', priority=4, cost=5.0),
        ]
    
    async def generate(
        self,
        prompt: str,
        required_quality: float = 0.7,
    ) -> LLMResult:
        """带 fallback 的生成。"""
        
        for model in self.models:
            if model.quality < required_quality:
                continue
            
            try:
                result = await self._try_model(model, prompt)
                
                if self._validate_quality(result, required_quality):
                    return result
                    
            except (LLMTimeoutError, LLMRateLimitError) as e:
                log.warning(f'{model.name} failed: {e}, trying next')
                continue
        
        # 全部失败
        raise AllModelsFailedError(...)
    
    async def _try_model(self, model: ModelConfig, prompt: str) -> LLMResult:
        """尝试单个 model。"""
        ...
```

### 2.2 Provider Fallback

```python
class ProviderFallback:
    """v7 Provider Fallback(同一 model 不同 provider)。"""
    
    async def generate(
        self,
        model: str,
        prompt: str,
    ) -> LLMResult:
        """尝试多个 provider。"""
        
        providers = [
            AnthropicProvider(),
            BedrockProvider(model=model),
            VertexProvider(model=model),
        ]
        
        for provider in providers:
            try:
                return await provider.generate(prompt)
            except ProviderError as e:
                log.warning(f'{provider.name} failed: {e}')
                continue
        
        raise AllProvidersFailedError()
```

---

## 三、Tool Fallback

### 3.1 Tool 替代

```python
class ToolFallback:
    """v7 Tool Fallback。"""
    
    async def execute(
        self,
        primary_tool: str,
        args: dict,
        alternatives: list[str] = None,
    ) -> ToolResult:
        """带 fallback 的 tool 执行。"""
        
        # 1. 尝试主 tool
        try:
            return await self._execute_tool(primary_tool, args)
        except ToolError as e:
            log.warning(f'Primary tool {primary_tool} failed: {e}')
        
        # 2. 尝试 fallback tools
        for alt_tool in alternatives or []:
            try:
                return await self._execute_tool(alt_tool, args)
            except ToolError:
                continue
        
        # 3. 全部失败 → 优雅降级
        return await self._graceful_degradation(primary_tool, args)
    
    async def _graceful_degradation(
        self,
        tool: str,
        args: dict,
    ) -> ToolResult:
        """优雅降级。"""
        
        # 例:Read 失败 → 用 Grep 搜索
        if tool == 'Read':
            return await self._fallback_to_grep(args)
        
        # 例:Bash 失败 → 返回错误 + 建议
        return ToolResult(
            success=False,
            output=None,
            error=f'Tool {tool} failed, please try alternative approach',
            suggestion=self._suggest_alternative(tool),
        )
```

---

## 四、Service Fallback

### 4.1 Cache Fallback

```python
class CacheFallback:
    """v7 Cache Fallback。"""
    
    async def get(
        self,
        key: str,
    ) -> Any | None:
        """多层 cache fallback。"""
        
        # 1. L1 cache(in-memory)
        value = await self.l1_cache.get(key)
        if value:
            return value
        
        # 2. L2 cache(Redis)
        value = await self.l2_cache.get(key)
        if value:
            await self.l1_cache.set(key, value)         # 提升
            return value
        
        # 3. L3 cache(Disk)
        value = await self.l3_cache.get(key)
        if value:
            await self.l2_cache.set(key, value)
            await self.l1_cache.set(key, value)
            return value
        
        # 4. 重新计算
        value = await self._compute(key)
        await self._populate_all_caches(key, value)
        return value
```

### 4.2 Database Fallback

```python
class DatabaseFallback:
    """v7 Database Fallback。"""
    
    async def query(
        self,
        sql: str,
    ) -> QueryResult:
        """数据库查询 fallback。"""
        
        # 1. 主数据库
        try:
            return await self.primary_db.query(sql)
        except DatabaseError as e:
            log.warning(f'Primary DB failed: {e}, trying replica')
        
        # 2. Replica
        try:
            return await self.replica_db.query(sql)
        except DatabaseError:
            log.warning('Replica DB failed, trying cache')
        
        # 3. Cache(如 Redis)
        cached = await self.cache.get(f'query:{sql}')
        if cached:
            return cached
        
        # 4. 降级:返回空 + 通知
        await self.notify_admin(DBUnavailableAlert())
        return QueryResult(data=[], degraded=True)
```

---

## 五、优雅失败

### 5.1 Graceful Failure

```python
class GracefulFailureHandler:
    """v7 优雅失败处理器。"""
    
    async def handle(
        self,
        error: V7Error,
        context: ErrorContext,
    ) -> FailureResponse:
        """处理失败。"""
        
        # 1. 评估失败严重度
        severity = self._assess_severity(error, context)
        
        # 2. 选响应策略
        if severity == 'critical':
            # 立即停止 + 通知用户
            return await self._stop_and_notify(error, context)
        
        elif severity == 'high':
            # 暂停 + 询问用户
            return await self._pause_and_ask(error, context)
        
        elif severity == 'medium':
            # 重试 + 降级
            return await self._retry_and_degrade(error, context)
        
        else:  # low
            # 继续 + 记录
            return await self._continue_and_log(error, context)
    
    async def _stop_and_notify(
        self,
        error: V7Error,
        context: ErrorContext,
    ) -> FailureResponse:
        """停止 + 通知。"""
        
        message = self._format_user_friendly(error, context)
        
        # 通知所有 channels
        for channel in context.channels:
            await channel.send(message)
        
        # 停止 task
        context.task.abort(reason=str(error))
        
        return FailureResponse(
            action='stopped',
            user_message=message,
            error=error,
        )
    
    async def _pause_and_ask(
        self,
        error: V7Error,
        context: ErrorContext,
    ) -> FailureResponse:
        """暂停 + 询问用户。"""
        
        question = f"""
        I encountered an issue: {error.message}
        
        How would you like to proceed?
        - [Retry] Try again
        - [Skip] Skip this step
        - [Abort] Stop the task
        - [Continue] Continue with degraded mode
        """
        
        user_response = await ask_user(question)
        
        return FailureResponse(
            action=user_response.action,
            user_message=question,
            error=error,
        )
```

### 5.2 用户友好错误信息

```python
def format_user_friendly(error: V7Error) -> str:
    """v7 用户友好错误。"""
    
    # 翻译技术错误为人话
    friendly_messages = {
        IterationBudgetExhaustedError: 'I tried 100 times but couldn\'t complete the task. Maybe I need a different approach.',
        CostBudgetExhaustedError: 'I\'ve spent ${cost} on this task. Should I continue?',
        LLMRateLimitError: 'The AI provider is rate-limited. I\'ll switch to a different provider.',
        LLMTimeoutError: 'The AI took too long to respond. I\'ll retry.',
        PermissionDeniedError: 'I don\'t have permission to do that. Please grant access.',
        DeadlockDetectedError: 'I detected a deadlock. I\'ll switch to a different agent to avoid this.',
    }
    
    cls = type(error)
    if cls in friendly_messages:
        return friendly_messages[cls]
    
    # 默认
    return f'Something went wrong: {error.message}. Let me know how to proceed.'
```

---

## 六、案例研究

### 6.1 案例:LLM 失败 fallback

```
1. 尝试 Claude Opus → timeout
2. 尝试 Claude Sonnet → rate limited
3. 尝试 Claude Haiku → 成功(质量略低)
4. 返回结果,标注 "degraded mode"
```

### 6.2 案例:Tool 失败 fallback

```
1. 尝试 Read tool → file not found
2. 尝试 Grep tool → 搜索内容
3. 返回 Grep 结果(降级方案)
```

---

## 七、与其他组件集成

| 组件 | Fallback 集成 |
|------|--------------|
| Reliability | auto-degradation |
| Recovery | 重启 + 恢复 |
| Safety | 紧急停止 |

---

## 八、反思

**反思 1**:Fallback 深度
- 太深 = 难以调试
- v7 默认 3 级

**反思 2**:用户感知
- Fallback 应透明
- v7 标注 "degraded mode"

**反思 3**:Fallback 成本
- Fallback 可能更贵
- v7 监控 fallback 率

**反思 4**:Fallback 测试
- 必须测试 fallback 路径
- v7 chaos testing

---

> **下一篇**:[112_RECOVERY.md](./112_RECOVERY.md) — Recovery