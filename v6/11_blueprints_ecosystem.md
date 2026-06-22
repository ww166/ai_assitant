# 11 · Blueprint 与生态扩展(Blueprints & Ecosystem)

> Blueprint 是 v6 借鉴 Flue [CMP-4/§1.4](../v5/compired_0619_4.md) 的**最关键创新** —— `v6 add` 返回 markdown 给用户的 AI coding agent,让它**编辑用户项目**,而不是 `pip install`。
> 这是 **agent-native package manager** 的雏形。

---

## 一、为什么需要 Blueprint(传统包管理的不足)

### 1.1 传统 npm/pip 模式的脆弱性

```
用户:"v6 我想接 Modal sandbox"
传统:pip install v6-sandbox-modal
        + 改 config.yaml
        + 改 .env
        + 改 agents/*.py
        + 用户读 README,容易出错
```

### 1.2 Blueprint 模式

```
用户(对自己的 Claude Code):"v6 add sandbox modal"
v6 CLI:返回 markdown 实现指南给 Claude Code
Claude Code:在用户项目中编辑:
  - 生成 src/sandboxes/modal.py(具体代码)
  - 更新 config.yaml(配置)
  - 提示用户填 .env 中的 MODAL_TOKEN(secret)
  - 改 agents/*.py(若需要)
```

**核心洞察**:用户已经有 AI coding agent(Claude Code / Cursor / Windsurf)了。v6 不需要自己写 npm-style adapter,**让用户的 AI 写**。

---

## 二、Blueprint 数据格式(与 Flue 完全兼容)

### 2.1 文件命名

```
blueprints/
  sandbox.md                # 通用 sandbox kind 指南
  sandbox--modal.md         # modal 具体指南
  sandbox--cloudflare.md
  channel.md
  channel--slack.md
  channel--discord.md
  persistence.md
  persistence--postgres.md
  persistence--redis.md
  tooling.md
  tooling--opentelemetry.md
  tooling--sentry.md
  tooling--braintrust.md
```

### 2.2 Frontmatter(JSON,不是 YAML)

```markdown
---
{ "kind": "sandbox", "version": 1, "website": "https://modal.com" }
---

# Modal Sandbox Adapter

This blueprint guides creating a Modal sandbox adapter for v6.

## Step 1: Create the adapter file

Create `src/sandboxes/modal.py`:

```python
from v6.sandbox import SandboxAdapter, SandboxSpec, SandboxInstance, ExecResult

class ModalSandboxAdapter(SandboxAdapter):
    name = "modal"
    ...
```

## Step 2: Register it

Update `config.yaml`:

```yaml
sandbox:
  adapter: modal
  modal:
    api_key: env:MODAL_TOKEN
```

## Step 3: Add the secret

Add to `.env`(secret only):

```
MODAL_TOKEN=your_token_here
```

## Step 4: Update agents that use sandbox

If your agents reference local() or docker() sandbox, update:

```python
from src.sandboxes.modal import ModalSandboxAdapter
# replaces:
# sandbox=local()
sandbox=ModalSandboxAdapter()
```
```

---

## 三、4 个 Blueprint Kind(与 Flue 兼容)

### 3.1 kind: `sandbox`

来自 [05_sandbox_runtime.md](./05_sandbox_runtime.md)。Blueprint 生成 `src/sandboxes/<name>.py`。

**起步 blueprint**(Phase 1-3):
- `sandbox.md`(通用)
- `sandbox--local.md`
- `sandbox--docker.md`
- `sandbox--cloudflare.md`
- `sandbox--modal.md`
- `sandbox--daytona.md`
- `sandbox--ssh.md`
- `sandbox--e2b.md`

### 3.2 kind: `channel`

Blueprint 生成 `src/channels/<name>.py`。

**起步 blueprint**(Phase 3-4):
- `channel.md`(通用)
- `channel--cli.md`(默认)
- `channel--http.md`(默认)
- `channel--websocket.md`(默认)
- `channel--slack.md`
- `channel--discord.md`
- `channel--telegram.md`
- `channel--email.md`
- `channel--whatsapp.md`
- `channel--teams.md`
- `channel--feishu.md`
- `channel--dingtalk.md`
- `channel--webhook.md`

### 3.3 kind: `persistence`(对应 Flue `database`)

Blueprint 生成 PersistenceAdapter 实现。

**起步 blueprint**(Phase 1-3):
- `persistence.md`(通用)
- `persistence--sqlite.md`(默认)
- `persistence--postgres.md`
- `persistence--mysql.md`
- `persistence--redis.md`
- `persistence--mongodb.md`
- `persistence--libsql.md`
- `persistence--supabase.md`
- `persistence--turso.md`

### 3.4 kind: `tooling`

Blueprint 生成第三方 dev tool 集成。

**起步 blueprint**(Phase 3-4):
- `tooling.md`(通用)
- `tooling--opentelemetry.md`(默认)
- `tooling--sentry.md`
- `tooling--braintrust.md`
- `tooling--datadog.md`
- `tooling--honeycomb.md`
- `tooling--langfuse.md`
- `tooling--pytest-evals.md`

---

## 四、Blueprint 之外:还需要 4 种"扩展"

**只**做 Blueprint 不够。借鉴 Hermes Footprint Ladder(6 阶),v6 总共有 6 种扩展机制:

```
扩展机制(从最小 footprint 到最大):

阶 1. Extend existing code      (0 surface, repo PR)
阶 2. CLI 命令 + skill           (0 model-tool footprint)
阶 3. Service-gated tool         (前置配置才出现)
阶 4. Plugin                     (用户态发现)  ← 详见 [06/§4]
阶 5. MCP server(catalog)        ← 详见 [06/§7]
阶 6. New core tool              (最后手段)

平行机制:Blueprint(本章)      ← 用户的 coding agent 写代码
平行机制:Skill(SKILL.md)        ← 用户的提示文件
```

**Blueprint vs 阶 4(Plugin)区分**:
- **Plugin**:Python 包,运行时加载,改 v6 行为
- **Blueprint**:Markdown 指南,**让 AI 生成代码到用户项目**,不改 v6 行为

---

## 五、Blueprint Registry & CLI

### 5.1 远端 registry

```
https://v6framework.com/blueprints/<slug>.md
```

(类似 Flue 的 `flueframework.com/cli/blueprints/<slug>.md`)

### 5.2 CLI 命令

```bash
v6 add sandbox modal              # 拉取 sandbox--modal.md,输出到 stdout
v6 add sandbox modal --print      # 同上,显式
v6 add sandbox modal --save ./blueprints/sandbox--modal.md
v6 update sandbox modal           # 重新拉,提示用户更新
v6 list                           # 列出所有 v6 已用的 blueprint
v6 list available                 # 列出 registry 所有可用
```

### 5.3 兼容 Flue Blueprint

v6 支持的 blueprint 列表故意与 Flue 重叠。**用户可以**:
- 用 Flue blueprint 文件给 v6(只需替换 import 名)
- 把 v6 blueprint 反过来用给 Flue(同上)

这让 v6 立即获得 Flue 整个 blueprint 生态。

### 5.4 Index 生成

```python
# v6/scripts/generate_blueprint_index.py
def generate():
    """扫描 blueprints/ 目录,生成索引(slug → URL 映射)。
    与 Flue scripts/generate-blueprint-index.ts 同思路。
    """
    ...
```

---

## 六、Ecosystem Catalog

借 Flue `apps/ecosystem-catalog.ts`([CMP-4/§1.6](../v5/compired_0619_4.md))。

### 6.1 设计

`https://v6framework.com/ecosystem`:
- 浏览所有可用 blueprint(by kind)
- 浏览社区贡献的 skill / plugin / MCP server
- 评分 / 下载数 / 兼容性
- 与 agentskills.io / Flue / Hermes 互通

### 6.2 贡献 Blueprint

```bash
v6 contribute blueprint sandbox--mybackend
# 生成贡献模板,引导用户 PR 到 v6 repo / v6framework.com
```

### 6.3 自管 registry

企业可自建 registry:

```yaml
# config.yaml
blueprints:
  registries:
    - https://v6framework.com/blueprints       # 默认
    - https://internal.corp/v6-blueprints      # 企业自建
```

---

## 七、Blueprint Authoring 规范

### 7.1 Blueprint 不是 npm 包

**核心约束**(借 Flue):
> "A blueprint is a Markdown guide for an AI coding agent, not an npm package or runtime abstraction. The CLI fetches and prints the guide; the coding agent edits the user's project."

### 7.2 必须包含的章节

```markdown
---
{ "kind": "...", "version": 1, "website": "..." }
---

# <Name>

## Step 1: Create the adapter file
(具体代码)

## Step 2: Register it
(config.yaml 改动)

## Step 3: Add secrets
(.env 改动 — secret only)

## Step 4: Update agents
(可选 — 用户 agents/*.py 改动)

## Step 5: Verify
(测试命令 / 验证步骤)

## Troubleshooting
(常见错误)
```

### 7.3 Blueprint 的版本兼容

```json
{ "kind": "sandbox", "version": 1, "compat": { "v6": ">=6.0,<7.0" } }
```

不兼容时,CLI 报错 + 指向旧版本 blueprint。

---

## 八、与 Hermes 6 级 Footprint Ladder 的对位

来自 [00_v6_manifest.md](./00_v6_manifest.md) 哲学 6 + [06_tools_skills.md](./06_tools_skills.md) §1:

```
v6 加新能力决策树:

需求 → 已有功能微变体?
  ↓ 是 → 阶 1: Extend existing
  ↓ 否

需求 → 表达为 shell + skill?
  ↓ 是 → 阶 2: CLI 命令 + skill
  ↓ 否

需求 → 集成第三方 service(sandbox/channel/database/tooling)?
  ↓ 是 → **Blueprint**(本章)        ← 关键 v6 决策
  ↓ 否

需求 → 需 structured params,前置配置 gate?
  ↓ 是 → 阶 3: Service-gated tool
  ↓ 否

需求 → 第三方 / niche / 用户特定?
  ↓ 是 → 阶 4: Plugin
  ↓ 否

需求 → 真要做工具,可作为 MCP server?
  ↓ 是 → 阶 5: MCP server(catalog)
  ↓ 否

需求 → 必须、广泛、不可达?
  ↓ 是 → 阶 6: 新 core tool(最后)
```

**关键**:**Blueprint 在阶 1.5 位置** —— 在 CLI+skill 之上但低于 service-gated tool。它替代了"扩展集成"的传统 plugin/SDK 模式。

---

## 九、与 agentskills.io 的关系

来自 [04_context_memory.md](./04_context_memory.md) §6.1:
- **Skill**:SKILL.md 用户提示文件,兼容 agentskills.io(用户写提示给 LLM)
- **Blueprint**:Markdown 实现指南,**用户的 coding agent 写代码**(代码生成)

两者**互补**:
- Skill 影响 LLM 在 v6 内部的行为
- Blueprint 影响 v6 代码本身(扩展实现)

---

## 十、安全考量

### 10.1 Blueprint 是可执行内容?

不,Blueprint 是 Markdown,被 **用户的 AI coding agent 执行**(读懂 + 改代码)。v6 CLI 只是 `print(content)`,不执行任何代码。

### 10.2 但用户的 AI 可能误改 core

风险:用户的 Claude Code 错误地理解 blueprint,改了 `v6/` 内核文件。

**缓解**:
- Blueprint 在每章节明确"不要改 v6/ 内核文件"
- v6 提供 `v6 verify` 命令验证 blueprint 应用是否合规

### 10.3 Blueprint 远端拉取的安全

- HTTPS 强制
- Subresource Integrity(SRI)哈希校验(可选)
- 企业可锁定到自管 registry

---

## 十一、本章决策辩论汇总

| 决策 | 备选 | v6 选择 | 理由 |
|------|------|---------|------|
| Blueprint 模式 | 不做 / 做 / 与 Flue 完全兼容 | **与 Flue 完全兼容** | 立即获 Flue 生态 |
| Kind 数量 | 2 / 4 / 6+ | **4**(与 Flue 对齐) | 简单 + 兼容 |
| Frontmatter 格式 | YAML / JSON | **JSON**(借 Flue) | 类型安全 |
| Registry 数量 | 单 / 多 | **多**(默认 + 自管) | 企业友好 |
| Blueprint 是包 | 是 / 否 | **否**(纯 markdown) | 借 Flue 核心创新 |
| 起步 blueprint 数 | 5 / 15 / 30 | **~15**(Phase 1-3) | 覆盖核心 + 逐步扩展 |

---

> 下一篇:[12_security_reliability.md](./12_security_reliability.md) — 安全 + 可靠性
