# 31 · Delegate(同步 in-turn 委托)

> v6 继承 + v7 增强的同步 Agent 委托机制。

---

## 一、Delegate 概览

### 1.1 定义

Delegate = 父 Agent 调用子 Agent,**同步等待**结果。

| 特性 | 值 |
|------|-----|
| 同步 | ✅(父 wait 子) |
| Durable | ❌(父死则子死) |
| 标识 | OperationId |
| 适用 | 短任务,父需要结果 |

### 1.2 与 CNP 关系

```
Delegate = 简化 CNP
- 无 bidding
- 无 announcement 广播
- 直接指定目标 agent
```

---

## 二、Task Tool(借 Claude Code)

### 2.1 v7 Task Tool

```python
class TaskTool:
    """v7 Task 工具(Delegate 的主要接口)。"""
    
    async def execute(
        self,
        env: ToolEnv,
        prompt: str,
        description: str,
        agent: str,
        subagent_type: str | None = None,
        isolate_worktree: bool = False,
    ) -> ToolResult:
        """调用 subagent。"""
        
        # 1. 解析目标 agent
        target_profile = await self.registry.get(agent)
        
        # 2. 创建 sub-session
        sub_session = await env.harness.create_session(
            name=f'task_{ulid()}',
            inherit_constraints=False,
        )
        
        # 3. 执行(in-turn,等待)
        with tracer.start_as_current_span(f'v7.delegate.{agent}') as span:
            span.set_attribute('delegate.parent_session', env.session.id)
            span.set_attribute('delegate.target_agent', agent)
            
            result = await sub_session.prompt(
                text=prompt,
                # v7 增强:约束传递
                constraints=env.session.active_constraints,
                # v7 增强:timeout
                timeout_ms=self._compute_timeout(subagent_type),
            )
        
        return ToolResult(
            success=result.status == OperationStatus.SUCCEEDED,
            output=result.output,
            cost_usd=result.cost_usd,
        )
```

### 2.2 Task 工具定义(对齐 Claude Code)

```python
TASK_TOOL_SCHEMA = {
    'name': 'Task',
    'description': '''Launch a new agent to handle complex, multi-step tasks autonomously.

The Task tool launches specialized agents (subagents) to handle specific types of work.
Available agent types and the tools they have access to:
- general-purpose: General agent for complex, multi-step tasks (most tools)
- statusline-setup: Use this agent to create a statusline setup
- Explore: Fast agent specialized for exploring codebases
- Plan: Software architect agent for planning implementation steps

When using the Task tool, you must specify a subagent_type parameter to select which agent type to use.

When NOT to use the Task tool:
- If the user specifies a specific agent, use that agent directly
- If the task is simple (single file edit, single tool call), do it directly
- If you intend to call multiple tools and there are no dependencies between the calls, make all of the independent calls in the same block

Usage notes:
- Launch multiple agents concurrently whenever possible (best for independent work)
- When the agent is done, it will return a single message back to you
- The agent's outputs are generally not visible to the user
- The agent returns its results via the standard message protocol
- Subagents are useful for parallelizing complex work, but should not be used to delegate simple reading/writing tasks

Example usage:
<example_agent_type>general-purpose</example_agent_type>
<example_description>Research the authentication module</example_description>
<prompt>Please analyze the auth module...</prompt>''',
    'parameters': {
        'type': 'object',
        'properties': {
            'prompt': {
                'type': 'string',
                'description': 'The task for the agent to perform',
            },
            'description': {
                'type': 'string',
                'description': 'A short description of the task',
            },
            'subagent_type': {
                'type': 'string',
                'description': 'The type of specialized agent to use',
            },
        },
        'required': ['prompt', 'description', 'subagent_type'],
    },
}
```

---

## 三、Subagent 类型

```python
class SubagentType(str, Enum):
    """v7 内置 subagent 类型。"""
    
    GENERAL_PURPOSE = 'general-purpose'
    EXPLORE = 'Explore'                              # 探索代码库
    PLAN = 'Plan'                                    # 规划
    CODE_REVIEWER = 'code-reviewer'                  # 代码审查
    DEBUGGER = 'debugger'                            # 调试
    SECURITY_AUDITOR = 'security-auditor'            # 安全审计
    TEST_WRITER = 'test-writer'                      # 测试编写
    DOC_WRITER = 'doc-writer'                        # 文档编写

SUBAGENT_PROFILES = {
    SubagentType.GENERAL_PURPOSE: AgentProfile(
        name='general-purpose',
        description='General-purpose complex task agent',
        tools=['read', 'write', 'edit', 'bash', 'grep', 'glob', 'task'],
        skills=[],
        thinking_level='medium',
        role='orchestrator',                         # 可嵌套
        max_spawn_depth=1,
    ),
    SubagentType.EXPLORE: AgentProfile(
        name='Explore',
        description='Fast agent for codebase exploration',
        tools=['read', 'grep', 'glob'],
        skills=['search', 'navigation'],
        thinking_level='low',
        role='leaf',
    ),
    SubagentType.PLAN: AgentProfile(
        name='Plan',
        description='Software architect for planning',
        tools=['read', 'grep', 'glob'],
        skills=['architecture', 'decomposition'],
        thinking_level='high',
        role='leaf',
    ),
    # ...
}
```

---

## 四、并发 Delegate

### 4.1 多 Task 并发

```python
async def parallel_delegate(
    env: ToolEnv,
    tasks: list[TaskSpec],
) -> list[TaskResult]:
    """并发多个 delegate。"""
    
    async def execute_one(task: TaskSpec) -> TaskResult:
        sub_session = await env.harness.create_session(
            name=f'parallel_{task.id}',
        )
        return await sub_session.prompt(task.prompt)
    
    # 并发执行
    results = await asyncio.gather(
        *[execute_one(t) for t in tasks],
        return_exceptions=True,
    )
    
    # 处理失败
    for i, r in enumerate(results):
        if isinstance(r, Exception):
            log.error(f'task {tasks[i].id} failed: {r}')
    
    return results
```

### 4.2 资源限制

```python
class ConcurrencyLimiter:
    """v7 Delegate 并发限制。"""
    
    def __init__(self, max_concurrent: int = 5):
        self.semaphore = asyncio.Semaphore(max_concurrent)
    
    async def execute(
        self,
        env: ToolEnv,
        task: TaskSpec,
    ) -> TaskResult:
        async with self.semaphore:
            return await self._delegate(env, task)
```

---

## 五、Delegate 的失败处理

### 5.1 失败传播

```python
async def delegate_with_failure_handling(
    env: ToolEnv,
    prompt: str,
    agent: str,
    max_retries: int = 2,
) -> TaskResult:
    """Delegate 失败重试。"""
    
    last_error = None
    
    for attempt in range(max_retries + 1):
        try:
            result = await execute_task_tool(env, prompt, agent=agent)
            
            if result.success:
                return result
            
            # 失败但非错误
            if attempt < max_retries:
                continue
            return result
        
        except V7Error as e:
            last_error = e
            category = classify_error(e)
            
            if category == ErrorCategory.TRANSIENT and attempt < max_retries:
                await asyncio.sleep(2 ** attempt)
                continue
            
            if category == ErrorCategory.INVARIANT:
                # 不重试
                raise
            
            if category == ErrorCategory.SAFETY:
                raise
    
    return TaskResult(success=False, error=last_error)
```

### 5.2 Cancellation

```python
async def cancel_delegate(
    env: ToolEnv,
    operation_id: OperationId,
) -> None:
    """取消 in-flight delegate。"""
    
    operation = await env.harness.get_operation(operation_id)
    if operation.status == OperationStatus.RUNNING:
        operation.status = OperationStatus.CANCELLING
        await operation.cancel()
        # 通知 parent
        await notify_cancellation(operation)
```

---

## 六、Delegate 监控

```python
class DelegateMonitor:
    """v7 Delegate 监控。"""
    
    async def monitor(self) -> DelegateStats:
        return DelegateStats(
            active_delegates=await self.count_active(),
            avg_duration=await self.avg_duration(),
            success_rate=await self.success_rate(),
            p99_duration=await self.p99_duration(),
            cost_total=await self.cost_total(),
            cost_per_delegate=await self.cost_avg(),
        )
```

---

## 七、Delegate 与 Supervisor

v7 Delegate 子 agent 必须挂 Supervisor(继承哲学 11):

```python
async def delegate_with_supervisor(
    env: ToolEnv,
    prompt: str,
    agent: str,
) -> TaskResult:
    sub_session = await env.harness.create_session(
        name=f'delegate_{ulid()}',
        supervisor=SupervisorConfig(
            monitoring_strategy='active',
            checks=[
                InvariantCheck(['I-8', 'I-12']),
                CostCheck(),
                ProgressCheck(),
            ],
        ),
    )
    
    return await sub_session.prompt(prompt)
```

---

## 八、案例研究

### 8.1 案例:并发探索

```python
# 主 Agent 启动 3 个 Explore subagent
tasks = [
    TaskSpec(agent='Explore', prompt='Find all authentication files'),
    TaskSpec(agent='Explore', prompt='Find all API endpoint definitions'),
    TaskSpec(agent='Explore', prompt='Find all database migration files'),
]

results = await parallel_delegate(env, tasks)
# 3 个并发,各自返回结果
```

### 8.2 案例:Plan-then-Execute

```python
# Step 1: Plan agent 制定方案
plan_result = await execute_task_tool(
    env,
    prompt='Plan implementation of OAuth2 flow',
    agent='Plan',
)
plan = Plan.model_validate_json(plan_result.output)

# Step 2: 用 plan 指导后续执行
# (plan 已通过审核,可执行)
```

---

## 九、与其他多 Agent 关系

| 范式 | 同步 | Durable | 何时用 |
|------|------|---------|--------|
| **Delegate** | ✅ | ❌ | 短任务,父需结果 |
| **Kanban** | ❌ | ✅ | 长任务,跨 session |
| **Cron** | ❌ | ✅ | 定时 |
| **CNP** | ❌ | ✅ | 任务分配 |
| **Auction** | ❌ | ✅ | 资源竞争 |
| **Consensus** | ✅/❌ | ✅ | 决策一致 |

详见 [34_CONTRACT_NET.md](./34_CONTRACT_NET.md) / [35_AUCTION.md](./35_AUCTION.md) / [36_CONSENSUS.md](./36_CONSENSUS.md)。

---

## 十、反思

**反思 1**:Delegate 简单但有限
- 不能跨 session
- 不能并行(除非显式 gather)
- v7 推荐优先用 CNP(更形式化)

**反思 2**:超时管理
- 子 agent 可能 hang
- v7 强制 timeout

**反思 3**:错误传播
- 子 agent 错误必须清晰传给父
- v7 用 V7Error

---

> **下一篇**:[32_KANBAN.md](./32_KANBAN.md) — Kanban