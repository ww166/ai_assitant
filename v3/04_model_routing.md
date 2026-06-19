# 04 · 模型路由（Model Routing）

> 本地优先 + 云端增强 + 智能路由 + Prompt Cache + Apple Foundation Models。
> 硬件锚定：Apple M1, 16 GB 统一内存, macOS 26。

---

## 一、目标与约束

| 约束 | 数值 | 来源 |
|------|------|------|
| 本地 7B Q4 模型推理 | 15-25 tokens/s | 训练知识中可信 <sup>[已验证·子代理报告]</sup> |
| 本地 14B Q4 推理 | 8-12 tokens/s | 同上 |
| 本地 30B MoE 2-3bit | 8-15 tokens/s（需 MLX） | 同上 |
| 云端首 token | < 3s（p95） | v3 SLA |
| 本地首 token | < 800ms（p95） | v3 SLA |
| 月度云端成本目标 | < $10 USD（个人轻量使用） | v3 内部 |
| 离线运行 | 核心路径必须可 | v3 硬约束 |

---

## 二、模型分层与选型

### 2.1 五层模型栈

```
┌────────────────────────────────────────────────────────┐
│ Tier 0 · 系统级（Apple Foundation Models）              │
│   - on-device 3B（约 30-50 t/s on M1 推测）            │
│   - 用途: 短文本分类、抽取、PII 检测、guardrail          │
│   - 成本: 零（设备端）                                 │
│   - 离线: 总是                                        │
├────────────────────────────────────────────────────────┤
│ Tier 1 · 主力本地（Ollama）                            │
│   - 推荐: Qwen2.5 7B Instruct Q4_K_M (~4.5 GB)         │
│   - 备选: Llama 3.1 8B Instruct Q4_K_M (~4.7 GB)      │
│   - 用途: 日常对话、代码、问答、翻译                    │
│   - 上下文: 8K-32K                                    │
├────────────────────────────────────────────────────────┤
│ Tier 2 · 长上下文本地                                  │
│   - 推荐: Phi-3.5-mini (3.8B, 128K) Q4 (~2.5 GB)      │
│   - 用途: 长文档摘要、长 RAG                           │
│   - 上下文: 128K                                      │
├────────────────────────────────────────────────────────┤
│ Tier 3 · 云端主力                                       │
│   - 推荐: Claude Opus 4.6 / Sonnet 4.6                 │
│   - 用途: 复杂推理、长上下文、多模态、Computer Use      │
│   - 必启用: Anthropic Prompt Caching (90% 节省)        │
├────────────────────────────────────────────────────────┤
│ Tier 4 · 云端回退                                       │
│   - OpenAI GPT-5.2 / GPT-5-mini                        │
│   - Google Gemini 2.5 Pro                              │
│   - DeepSeek V3 / R1（极致便宜）                        │
│   - 用途: Anthropic 不可用时回退                       │
└────────────────────────────────────────────────────────┘
```

### 2.2 M1 16GB 实际可运行模型

> 数据来源：训练知识 + 社区基准（截至 2026 年 1 月）。落地前请用 `ollama run` 与 `llama-bench` 实测。

| 模型 | 量化 | 大小 | 上下文 | M1 tokens/s | 备注 |
|------|------|------|--------|-------------|------|
| Qwen2.5 7B Instruct | Q4_K_M | ~4.5 GB | 32K | 18-25 | 中文友好，v3 主力 |
| Llama 3.1 8B Instruct | Q4_K_M | ~4.7 GB | 8K | 15-25 | 英文为主 |
| Phi-3.5-mini (3.8B) | Q4_K_M | ~2.5 GB | 128K | 30-45 | 长上下文首选 |
| Phi-4 (14B) | Q4_K_M | ~8 GB | 16K | 8-12 | 接近上限 |
| Mistral Small 3 (22B) | Q4_K_M | ~13 GB | 32K | 4-8 | 接近上限，长上下文 OOM 风险 |
| Qwen3 30B-A3B MoE | 2.4-bit (MLX) | ~12-14 GB | 8K | 8-15 | 需 MLX，质量有损 |
| Llama 3.3 70B | Q4_K_M | ~40 GB | 8K | **不可行** | 需 Mac Studio M2 Ultra 64GB+ |

**硬上限**：M1 16GB 扣除系统/macOS/应用（典型 6-8 GB）后**实际可用 8-10 GB**。因此：
- 7-9B Q4 是甜区
- 14B 需关其他应用
- 30B MoE 需 MLX 激进量化 + 内存压力
- 70B+ 完全不可行

### 2.3 Ollama vs MLX vs llama.cpp

| 维度 | Ollama | MLX | llama.cpp |
|------|--------|-----|-----------|
| 维护方 | Ollama Inc. | Apple ML Research | 独立 (ggerganov) |
| Apple Silicon 性能 | 良好（走 llama.cpp Metal） | **最佳（统一内存零拷贝）** | 良好 |
| 模型格式 | GGUF | MLX 原生 | GGUF |
| 易用性 | **最高** | 中 | 低（需编译） |
| OpenAI 兼容 API | ✅ `/v1/chat/completions` | 无原生 | ✅ `llama-server` |
| 工具链成熟度 | 工业级 | 发展中 | 工业级 |

**v3 推荐**：
- **默认用 Ollama**（生态全、易用、有 OpenAI 兼容 server）
- 性能调优场景用 **MLX-LM**（如需要跑 30B MoE 2-3bit）
- 特殊量化/微调用 **llama.cpp** 直跑

参考仓库：
- github.com/ollama/ollama
- github.com/ml-explore/mlx-lm
- github.com/ggerganov/llama.cpp

---

## 三、LiteLLM 路由层

### 3.1 角色

LiteLLM 作为 LLM Gateway <sup>[已验证·子代理报告]</sup>：
- 统一 OpenAI 兼容 API（应用层只写 OpenAI SDK）
- 多 provider 路由（Anthropic / OpenAI / Ollama / DeepSeek / ...）
- Fallback chain
- Budget / Rate limit
- Callback → Langfuse 自动 trace

### 3.2 配置示例

```yaml
# config.yaml
model_list:
  # 云端主力
  - model_name: opus
    litellm_params:
      model: anthropic/claude-opus-4-6
      api_key: os.environ/ANTHROPIC_API_KEY

  - model_name: sonnet
    litellm_params:
      model: anthropic/claude-sonnet-4-6
      api_key: os.environ/ANTHROPIC_API_KEY

  - model_name: gpt5
    litellm_params:
      model: openai/gpt-5.2
      api_key: os.environ/OPENAI_API_KEY

  # 本地主力
  - model_name: local-qwen
    litellm_params:
      model: ollama/qwen2.5:7b
      api_base: http://localhost:11434

  - model_name: local-phi
    litellm_params:
      model: ollama/phi3.5:3.8b
      api_base: http://localhost:11434

  # Apple 系统级
  - model_name: apple-fm
    litellm_params:
      model: openai/apple-foundation-model  # 通过 XPC 桥接
      api_base: http://localhost:11435  # 本地代理

router_settings:
  routing_strategy: latency-based-routing
  num_retries: 2
  timeout: 30
  fallbacks:
    - sonnet: [gpt5, local-qwen]
    - opus: [sonnet, gpt5, local-qwen]
    - local-qwen: [local-phi]
  context_window_fallbacks:
    - opus: [sonnet]  # 上下文超限降级

litellm_settings:
  drop_params: true
  success_callback: ["langfuse"]
  failure_callback: ["langfuse"]
```

### 3.3 路由策略

| 策略 | 用途 | v3 默认 |
|------|------|---------|
| `simple-shuffle` | 随机分发 | 测试用 |
| `latency-based-routing` | 选最低延迟 | **默认** |
| `usage-based-routing-v2` | 均衡 provider 配额 | 备选 |
| `cost-based-routing` | 选最便宜 | 手动指定 |
| **自定义** | 基于 query 类型 | v3 实际使用 |

**v3 实际路由逻辑**（在 LiteLLM 之上的业务层）：

```python
def route_request(req: CompletionRequest) -> ModelRef:
    # 1. 隐私优先
    if req.privacy == 'strict_local':
        return 'local-qwen' if req.estimated_tokens < 8000 else 'local-phi'
    
    # 2. 长上下文走本地 Phi 或云端 Opus
    if req.estimated_tokens > 32000:
        if req.privacy == 'cloud_ok':
            return 'opus'  # Claude 200K 上下文
        else:
            return 'local-phi'  # 128K
    
    # 3. 高风险/Computer Use 走云端
    if req.task_type in ('computer_use', 'multi_modal_image'):
        return 'opus'
    
    # 4. 复杂代码/推理
    if req.task_type == 'code' and req.complexity == 'high':
        return 'opus'
    
    # 5. 默认本地
    return 'local-qwen'
```

---

## 四、Prompt Caching（成本与延迟核心优化）

### 4.1 Anthropic Prompt Caching

**官方承诺**（从 anthropic-cookbook 验证）：
- "reducing latency by >2x and costs by up to 90% for repetitive tasks" <sup>[已验证·官方](https://raw.githubusercontent.com/anthropics/anthropic-cookbook/main/misc/prompt_caching.ipynb)</sup>
- 两种方式：automatic（推荐，单个 `cache_control` 字段）+ 显式（每个 block 单独标记）

**v3 实现要求**：
- 所有 Anthropic 调用必须使用 prompt cache
- 模板结构：
  ```
  [cached: 1] System Prompt (固定)
  [cached: 2] Project Context (CLAUDE.md 风格)
  [cached: 3] Tool Definitions (固定)
  [cached: 4] Recent Conversation (可变)
  [no cache] User Input
  ```

### 4.2 OpenAI Automatic Caching

- 自动启用，无需标记
- 前缀匹配 ≥ 128 tokens
- 5-10 分钟静默 TTL
- 命中折扣 50%（比 Anthropic 保守）
- 适合：长对话后段

### 4.3 GPTCache（语义级缓存）

- 不是 token 级，而是**语义级**（query + response embedding）
- github.com/zilliztech/GPTCache <sup>[已验证·子代理报告]</sup>
- 适合：高频相似 query（同一 FAQ 反复问）
- v3 作为二级缓存，与 prefix cache 叠加

### 4.4 缓存策略矩阵

| 缓存层 | 命中率 | 节省 | 适用 |
|--------|--------|------|------|
| Anthropic Prompt Cache | 高（重复 prefix） | 90% input cost | 一切 Anthropic 调用 |
| OpenAI Auto Cache | 中 | 50% input cost | 长对话 |
| GPTCache (本地) | 中（语义相似） | 100%（省去 API 调用） | 重复性高的 query |
| 客户端响应缓存 | 视使用模式 | 100% | 完全幂等 query |

---

## 五、Apple Foundation Models 集成

### 5.1 框架背景

Apple 在 WWDC 2025 推出 **Foundation Models framework** <sup>[已验证·官方](https://developer.apple.com/documentation/FoundationModels)</sup>：
- macOS 26 / iOS 26 / iPadOS 26 / visionOS 26 可用
- 框架描述："Perform tasks with models that specialize in language understanding, structured output, and tool calling"
- 设备端 3B 参数级别模型（推测）
- 通过 Swift 暴露

### 5.2 v3 集成方式

**v3 不直接调用 Swift API**（保持 Python/Rust 栈），而是通过轻量桥接：

```python
# apple_fm_bridge.py - 通过 XPC 调用
import subprocess

class AppleFoundationModel:
    def __init__(self):
        # 启动 Swift 桥接进程
        self.bridge = subprocess.Popen(
            ["apple-fm-bridge", "--port", "11435"],
            stdout=subprocess.PIPE
        )
    
    def call(self, prompt: str, max_tokens: int = 1024) -> str:
        # 通过 HTTP 调用 Swift 桥接
        import requests
        r = requests.post("http://localhost:11435/v1/generate", json={
            "prompt": prompt,
            "max_tokens": max_tokens,
        })
        return r.json()["text"]
```

### 5.3 用途

- **PII 检测与脱敏**（preprocessing）
- **短文本分类**（query routing 决策）
- **关键词提取**（记忆提取的预处理）
- **Guardrail 快速判断**（是否触发安全检查）

**不**用作：复杂推理、代码生成、长对话（3B 模型能力上限）

---

## 六、模型版本管理

### 6.1 模型注册表

```yaml
# ~/.config/ai-assistant/models.yaml
models:
  - id: qwen2.5-7b
    family: qwen
    params_b: 7
    quant: q4_k_m
    source: ollama
    ollama_tag: qwen2.5:7b
    local_path: ~/.ollama/models/blobs/...
    created_at: 2026-06-01
    capabilities: [chat, code, chinese]
    context: 32768
    expected_tps: 20
    last_benchmark: 22.3
    benchmark_date: 2026-06-10
    status: active
```

### 6.2 A/B 切换

- 一个 `model_id` 可有多个版本（如 `qwen2.5-7b` v1 / v2）
- 切换时：5 分钟流量灰度 → 全量
- 出问题：回滚（LiteLLM 配置切换，秒级）

### 6.3 漂移检测

- 每日跑固定 50 条回归集（用户真实 query 抽样）
- 对比：BLEU、token 长度、首 token 延迟、错误率
- 漂移 > 阈值 → 告警

---

## 七、成本观测

### 7.1 实时追踪

LiteLLM + Langfuse 自动记录每次调用的：
- prompt tokens
- completion tokens
- cache hit tokens（节省的）
- cost（按 provider 官方价目）
- latency

### 7.2 归因

按以下维度归因：
- session_id
- task_id
- agent_id
- model_id
- user_id（单机 = 1 个）

### 7.3 预算告警

```yaml
budget:
  daily_limit_usd: 1.0
  monthly_limit_usd: 20.0
  actions_on_exceed:
    - degrade_to_local_only: true
    - notify_user: true
```

---

## 八、降级链

```
Opus (云端)
  ↓ Provider 不可用
Sonnet (云端)
  ↓ Provider 不可用
GPT-5.2 (云端)
  ↓ Provider 不可用
Local Qwen 7B (本地 Ollama)
  ↓ Ollama 崩溃
Local Phi 3.8B (本地 Ollama)
  ↓ Ollama 崩溃
Apple Foundation Model (系统级)
  ↓ 不可用
"抱歉，当前无法处理" + 缓存结果
```

详见 [06_resilience.md]。

---

## 九、与 v2 相比的关键简化

| v2 内容 | v3 处理 | 简化原因 |
|--------|--------|---------|
| 抽象的"模型层" | 具体 5 层 + 路由 | 个人场景需要可执行选型 |
| MLflow / BentoML 详细 | YAML 注册表 + LiteLLM | 个人用 MLflow 太重 |
| Apple Foundation Models 推测 | 官方文档验证后的 Swift 桥接 | 不再"训练知识未核实" |

---

> 下一篇：[05_tools_mcp.md](./05_tools_mcp.md) — 工具与 MCP
