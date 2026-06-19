# 15 · 安全工程（Safety Engineering）

> 架构级安全：权限、护栏、审计、沙箱的多层防御体系。

---

## 一、设计动机

### 1.1 安全的不可妥协性

**根本原则**：安全是其他一切的前提。

- 一次重大安全事故可摧毁系统
- 用户对安全的信任一旦丧失，难以重建
- 法律和伦理的硬性要求

### 1.2 AI系统特有的安全挑战

**挑战1：不可预测性**
- LLM输出不可完全预测
- 可能产生意外后果

**挑战2：能力放大**
- AI可执行大量操作
- 错误的影响放大

**挑战3：目标偏差**
- AI可能误读目标
- 产生不良后果

**挑战4：滥用风险**
- AI能力可被滥用
- 双重用途问题

**挑战5：内容风险**
- 生成有害内容
- 隐私泄露

### 1.3 安全设计原则

1. **架构级安全**：安全不能是补丁
2. **纵深防御**：多层防护
3. **最小权限**：最小授权
4. **默认拒绝**：默认不允许
5. **零信任**：不信任任何组件
6. **可审计**：全操作可追溯
7. **可恢复**：失败可恢复
8. **透明**：安全状态透明

---

## 二、安全模型

### 2.1 安全层次

```
┌─────────────────────┐
│  Layer 5 · 审计层     │  全操作审计
├─────────────────────┤
│  Layer 4 · 监控层     │  实时监控
├─────────────────────┤
│  Layer 3 · 运行时层   │  运行时检查
├─────────────────────┤
│  Layer 2 · 权限层     │  权限控制
├─────────────────────┤
│  Layer 1 · 架构层     │  架构约束
└─────────────────────┘
```

### 2.2 核心抽象

```typescript
interface SecurityContext {
  // 主体
  principal: Principal;
  
  // 客体
  resource: Resource;
  
  // 动作
  action: Action;
  
  // 环境
  environment: Environment;
  
  // 决策
  decision: SecurityDecision;
}

interface Principal {
  type: 'user' | 'agent' | 'service';
  id: string;
  roles: string[];
  attributes: Record<string, any>;
}

interface Resource {
  type: string;
  id: string;
  classification: SecurityLevel;
  owner: string;
  attributes: Record<string, any>;
}

interface Action {
  name: string;
  parameters: Record<string, any>;
  riskLevel: RiskLevel;
}

interface SecurityDecision {
  allowed: boolean;
  reason: string;
  conditions?: Condition[];
  expiresAt?: Date;
}
```

---

## 三、权限系统

### 3.1 权限模型

**A. RBAC（Role-Based Access Control）**
- 基于角色
- 角色绑定权限
- 简单直观

**B. ABAC（Attribute-Based Access Control）**
- 基于属性
- 细粒度
- 灵活但复杂

**C. ReBAC（Relationship-Based Access Control）**
- 基于关系
- 适合社交场景
- Graph-based

### 3.2 本系统的权限模型

**采用RBAC+ABAC混合模型**：
- RBAC定义基础角色
- ABAC处理细粒度

```typescript
interface Role {
  id: string;
  name: string;
  description: string;
  permissions: Permission[];
  parentRoles?: string[];      // 继承
  constraints?: Constraint[];
}

interface Permission {
  resource: string;             // 资源模式
  actions: string[];            // 允许的动作
  conditions?: Condition[];     // 条件
  effect: 'allow' | 'deny';
}
```

### 3.3 主体（Principal）

**A. 用户（User）**
- 自然人
- 完整权限

**B. 智能体（Agent）**
- AI智能体
- 有限权限
- 受监督

**C. 服务（Service）**
- 系统服务
- 固定权限
- 受限范围

### 3.4 资源分类

**A. 用户数据**
- 用户文件、记忆
- 高敏感
- 严格权限

**B. 系统资源**
- 系统配置、知识库
- 中敏感
- 受限权限

**C. 外部资源**
- 工具、API
- 低敏感
- 工具权限

### 3.5 权限评估流程

```
权限检查请求
   │
   ▼
┌─────────────────┐
│ 1. 主体识别      │  主体是谁？
└────────┬────────┘
         ▼
┌─────────────────┐
│ 2. 角色获取      │  有什么角色？
└────────┬────────┘
         ▼
┌─────────────────┐
│ 3. 权限匹配      │  是否有权限？
└────────┬────────┘
         ▼
┌─────────────────┐
│ 4. 条件评估      │  条件是否满足？
└────────┬────────┘
         ▼
┌─────────────────┐
│ 5. 风险评估      │  风险等级？
└────────┬────────┘
         ▼
┌─────────────────┐
│ 6. 决策          │  允许/拒绝/确认
└────────┬────────┘
         ▼
决策结果
```

---

## 四、护栏（Guardrails）

### 4.1 护栏类型

**A. 输入护栏**
- 验证用户输入
- 检测恶意输入
- 清洗敏感信息

**B. 输出护栏**
- 过滤有害输出
- 检测敏感信息
- 验证输出合规

**C. 行为护栏**
- 限制操作类型
- 限制资源访问
- 限制执行范围

**D. 内容护栏**
- 检测不当内容
- 阻止有害生成
- 保护特定群体

### 4.2 输入护栏

```typescript
interface InputGuardrail {
  // 注入检测
  injectionCheck: InjectionChecker;
  
  // 内容过滤
  contentFilter: ContentFilter;
  
  // PII检测
  piiDetector: PIIDetector;
  
  // 长度限制
  lengthLimit: LimitConfig;
  
  // 验证
  validate(input: string): GuardrailResult;
}

interface GuardrailResult {
  passed: boolean;
  riskLevel: RiskLevel;
  violations: Violation[];
  sanitized?: string;
  action: 'allow' | 'sanitize' | 'reject' | 'confirm';
}
```

### 4.3 输出护栏

```typescript
interface OutputGuardrail {
  // 有害内容检测
  harmfulContentDetector: HarmfulContentDetector;
  
  // 隐私保护
  privacyProtector: PrivacyProtector;
  
  // 合规检查
  complianceChecker: ComplianceChecker;
  
  // 验证
  validate(output: string): GuardrailResult;
}
```

### 4.4 行为护栏

```typescript
interface BehaviorGuardrail {
  // 危险操作拦截
  dangerousActionBlocker: ActionBlocker;
  
  // 资源限制
  resourceLimiter: ResourceLimiter;
  
  // 范围限制
  scopeLimiter: ScopeLimiter;
  
  // 决策
  decide(action: Action, context: Context): GuardrailResult;
}
```

### 4.5 危险操作识别

**危险操作类型**：
- **删除类**：删除文件、删除数据
- **修改类**：修改配置、修改系统
- **发送类**：发送邮件、发送消息
- **支付类**：支付、转账
- **公开类**：公开发布
- **不可逆类**：无法撤销的操作

**保护措施**：
- 二次确认
- 撤销机制
- 超时保护
- 限制频率
- 审计日志

---

## 五、审计（Audit）

### 5.1 审计原则

- **全覆盖**：所有操作都审计
- **不可篡改**：审计日志不可修改
- **可追溯**：可追溯到操作者
- **可分析**：可分析查询
- **可保留**：长期保留

### 5.2 审计日志

```typescript
interface AuditLog {
  id: string;
  timestamp: Date;
  
  // 操作
  action: string;
  operationType: string;
  
  // 主体
  principalId: string;
  principalType: string;
  
  // 客体
  resourceId: string;
  resourceType: string;
  
  // 结果
  result: 'success' | 'failure' | 'partial';
  error?: string;
  
  // 上下文
  context: {
    sessionId: string;
    taskId?: string;
    agentId?: string;
    ipAddress?: string;
    userAgent?: string;
  };
  
  // 安全相关
  securityDecision?: SecurityDecision;
  riskLevel: RiskLevel;
  
  // 数据
  before?: any;
  after?: any;
  
  // 不可篡改
  hash: string;
  signature: string;
}
```

### 5.3 审计内容

**A. 访问审计**
- 谁访问了什么
- 何时访问
- 访问结果

**B. 操作审计**
- 谁执行了什么操作
- 操作参数
- 操作结果

**C. 变更审计**
- 什么被修改了
- 修改前后
- 修改原因

**D. 安全审计**
- 安全事件
- 异常行为
- 合规检查

### 5.4 审计存储

- 不可篡改存储（如区块链、追加写）
- 长期保留
- 高可用
- 高性能查询

---

## 六、沙箱（Sandbox）

### 6.1 沙箱的必要性

**为什么需要沙箱**：
- 隔离执行环境
- 限制资源访问
- 防止污染
- 失败不传播

### 6.2 沙箱类型

**A. 进程沙箱**
- 独立进程
- 资源限制
- 简单隔离

**B. 容器沙箱**
- Docker等容器
- 强隔离
- 适合复杂任务

**C. 虚拟机沙箱**
- 完整VM
- 最强隔离
- 性能开销大

**D. 语言级沙箱**
- 语言沙箱（如JS沙箱）
- 轻量
- 安全性较弱

### 6.3 沙箱实现

```typescript
interface Sandbox {
  // 执行环境
  environment: Environment;
  
  // 资源限制
  resourceLimits: ResourceLimits;
  
  // 网络限制
  networkPolicy: NetworkPolicy;
  
  // 文件系统限制
  fileSystemPolicy: FileSystemPolicy;
  
  // 执行
  execute(code: string, params: any): Promise<ExecutionResult>;
  
  // 终止
  terminate(): Promise<void>;
}

interface ResourceLimits {
  cpu: number;
  memory: number;
  disk: number;
  network: number;
  processes: number;
  executionTime: number;
}
```

### 6.4 沙箱策略

**A. 完全隔离**
- 不访问外部
- 适合高风险

**B. 受限访问**
- 白名单访问
- 适合一般任务

**C. 镜像环境**
- 预装好环境
- 适合复杂任务

### 6.5 多级沙箱

根据风险选择沙箱级别：
- **低风险任务**：轻量沙箱
- **中风险任务**：标准沙箱
- **高风险任务**：严格沙箱
- **极高风险任务**：完全隔离

---

## 七、运行时安全

### 7.1 实时监控

**A. 异常行为检测**
- 偏离正常模式
- 异常调用频率
- 异常资源使用
- 异常输出模式

**B. 实时告警**
- 高风险操作
- 异常行为
- 资源耗尽
- 安全事件

**C. 自动响应**
- 自动熔断
- 自动降级
- 自动隔离

### 7.2 提示词注入防护

**威胁**：
- 用户输入中包含恶意指令
- 试图绕过系统提示词
- 提取敏感信息
- 让AI执行危险操作

**防护**：
```typescript
interface PromptInjectionDefense {
  // 输入检测
  detectInjection(input: string): InjectionRisk;
  
  // 角色强化
  reinforceRole(systemPrompt: string): string;
  
  // 输出验证
  validateOutput(output: string, intent: Intent): boolean;
  
  // 多层防御
  layered: LayeredDefense[];
}
```

**多层防御**：
1. **输入层**：检测和清洗
2. **提示层**：强化角色
3. **推理层**：约束推理
4. **输出层**：验证输出
5. **行为层**：监控行为

### 7.3 数据保护

**A. 数据加密**
- 传输加密（TLS）
- 存储加密（AES）
- 端到端加密（敏感数据）

**B. 数据脱敏**
- PII识别
- 自动脱敏
- 按需展示

**C. 数据隔离**
- 用户级隔离
- 任务级隔离
- 环境隔离

### 7.4 隐私保护

**A. 数据最小化**
- 只收集必要数据
- 及时删除不必要数据

**B. 用户控制**
- 用户可查看自己的数据
- 用户可删除自己的数据
- 用户可导出自己的数据

**C. 合规性**
- GDPR
- CCPA
- 中国个人信息保护法

---

## 八、安全智能体（Safety Guard）

### 8.1 安全智能体的角色

**作为系统的安全卫士**：
- 监控所有操作
- 检测安全风险
- 阻止危险行为
- 报告安全事件

### 8.2 安全智能体的能力

**A. 风险评估**
- 评估操作风险
- 评估输出风险
- 评估用户意图

**B. 异常检测**
- 检测异常行为
- 检测异常输出
- 检测滥用模式

**C. 决策支持**
- 提供安全建议
- 警告用户
- 升级处理

**D. 应急响应**
- 紧急停止
- 隔离保护
- 恢复支持

### 8.3 安全智能体的实现

```typescript
interface SafetyGuardAgent {
  // 实时监控
  monitor(operation: Operation): Promise<MonitorResult>;
  
  // 风险评估
  assessRisk(operation: Operation): Promise<RiskAssessment>;
  
  // 决策
  decide(operation: Operation): Promise<SafetyDecision>;
  
  // 干预
  intervene(operation: Operation): Promise<InterventionResult>;
  
  // 报告
  report(event: SecurityEvent): Promise<void>;
}
```

---

## 九、应急响应

### 9.1 应急预案

**预案类型**：
- 数据泄露
- 系统入侵
- 服务中断
- 重大错误
- 合规事件

**预案内容**：
- 响应流程
- 责任分配
- 沟通计划
- 恢复步骤

### 9.2 应急响应流程

```
事件检测
   │
   ▼
事件评估
   │
   ▼
响应启动
   │
   ├──→ 控制：阻止扩散
   ├──→ 调查：分析原因
   ├──→ 沟通：通知相关方
   └──→ 恢复：恢复服务
   │
   ▼
事后分析
   │
   ▼
改进措施
```

### 9.3 灾备

- **备份**：定期备份
- **容灾**：异地容灾
- **演练**：定期演练

---

## 十、安全的可观测性

### 10.1 安全指标

```typescript
interface SecurityMetrics {
  // 事件指标
  totalEvents: number;
  blockedEvents: number;
  confirmedThreats: number;
  
  // 风险指标
  avgRiskScore: number;
  highRiskOperations: number;
  
  // 合规指标
  complianceViolations: number;
  auditFindings: number;
  
  // 响应指标
  avgResponseTime: number;
  incidentsResolved: number;
}
```

### 10.2 安全仪表板

- 实时安全状态
- 风险趋势
- 异常告警
- 合规报告

### 10.3 安全报告

- 日报：当日安全状态
- 周报：周度趋势
- 月报：月度总结
- 年报：年度审计

---

## 十一、安全与可用性的平衡

### 11.1 平衡原则

- 安全不应过度影响可用性
- 应在风险与便利间平衡
- 用户体验优先

### 11.2 渐进式安全

- 低风险任务：低门槛
- 中风险任务：中等门槛
- 高风险任务：高门槛
- 不应一刀切

### 11.3 用户引导

- 清晰的安全提示
- 友好的确认流程
- 教育性反馈

---

## 十二、安全开发实践

### 12.1 安全开发生命周期

```
需求 → 设计 → 编码 → 测试 → 部署 → 运维
 ↓      ↓      ↓      ↓      ↓      ↓
威胁   安全   安全   安全   安全   安全
建模   设计   编码   测试   审计   监控
```

### 12.2 安全编码

- 输入验证
- 输出编码
- 错误处理
- 加密使用
- 密钥管理

### 12.3 安全测试

- 静态分析
- 动态分析
- 渗透测试
- 模糊测试
- 红蓝对抗

### 12.4 第三方依赖安全

- 依赖审计
- 漏洞扫描
- 版本管理
- 应急更新

---

## 十三、特殊安全场景

### 13.1 多租户安全

- 租户隔离
- 数据隔离
- 资源隔离
- 配额管理

### 13.2 多区域合规

- 数据本地化
- 跨境传输
- 区域合规
- 法规差异

### 13.3 高敏感场景

- 医疗
- 金融
- 法律
- 政府

这些场景需要更严格的安全措施。

---

## 十四、总结

安全工程是AI助手系统的"免疫系统"，通过架构级的多层防御，确保系统在各种威胁下都能安全运行。

**关键特征**：
1. **架构级**：安全在架构层面
2. **纵深防御**：多层防护
3. **最小权限**：最小授权
4. **默认拒绝**：默认不允许
5. **可审计**：全操作可追溯
6. **可恢复**：失败可恢复

**核心价值**：
- 保护用户数据
- 保护系统资源
- 防止滥用
- 建立信任
- 合规支持

---

> 下一篇：[16_cost_efficiency.md](./16_cost_efficiency.md) · 成本与效率详细设计
