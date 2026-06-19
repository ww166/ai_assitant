# 21 · 安全工程（Safety Engineering）

> 质量/安全/效率层2：架构级安全——权限、护栏、审计、沙箱。

---

## 一、定位

V2_21保留V1_15的内容，作为安全工程的核心文档。

---

## 二、安全模型

### 2.1 安全层次

```
架构层 → 权限层 → 运行时层 → 监控层 → 审计层
```

### 2.2 权限系统

```typescript
interface Permission {
  resource: string;
  actions: string[];
  conditions?: Condition[];
  effect: 'allow' | 'deny';
}
```

### 2.3 权限模型

- RBAC（基于角色）
- ABAC（基于属性）
- 混合模型

---

## 三、护栏（Guardrails）

### 3.1 护栏类型

- **输入护栏**：检测恶意输入、注入攻击
- **输出护栏**：过滤有害输出
- **行为护栏**：限制操作类型
- **内容护栏**：检测不当内容

### 3.2 危险操作

```typescript
type DangerousOperation = 
  | 'delete'          // 删除
  | 'send'            // 发送（邮件、消息）
  | 'pay'             // 支付
  | 'publish'         // 公开
  | 'irreversible';   // 不可逆

interface DangerousOpProtection {
  confirmation: boolean;
  rollback: boolean;
  timeout: boolean;
  rateLimit: boolean;
  audit: boolean;
}
```

---

## 四、沙箱（Sandbox）

### 4.1 沙箱类型

- 进程沙箱
- 容器沙箱（Docker）
- 虚拟机沙箱
- 语言沙箱

### 4.2 沙箱配置

```typescript
interface SandboxConfig {
  isolation: 'process' | 'container' | 'vm';
  resources: ResourceLimits;
  network: NetworkPolicy;
  filesystem: FileSystemPolicy;
  timeout: number;
}
```

---

## 五、审计

```typescript
interface AuditLog {
  timestamp: Date;
  principal: string;
  action: string;
  resource: string;
  result: 'success' | 'failure';
  context: Context;
  hash: string;        // 不可篡改
}
```

---

## 六、运行时安全

- 实时监控
- 异常检测
- 自动响应
- 提示词注入防护

---

## 七、与其他能力的关系

V2_21与V2_26（自我监督）协同：
- V2_21：架构级安全（设计时）
- V2_26：运行时监督（运行时）

---

## 八、与V1的关系

V2_21保留V1_15的核心内容。

---

## 八、兜底降级引用 ⭐ V2_32

V2_21安全工程的弹性能力依赖V2_32：

```typescript
interface SafetyResilience {
  // 危险操作失败兜底
  dangerousOperationFailure: {
    abortImmediately: 'V2_32.AbortImmediately';
    rollback: 'V2_32.RollbackToBefore';
    safeState: 'V2_32.SafeDefaultState';
  };
  
  // 安全检测失败兜底
  securityDetectionFailure: {
    failClosed: 'V2_32.FailClosed';
    conservativeMode: 'V2_32.ConservativeMode';
    requireHumanReview: 'V2_32.HumanReview';
  };
  
  // 审计失败兜底
  auditFailureFallback: {
    localLog: 'V2_32.LocalAuditLog';
    retryWithBackoff: 'V2_32.RetryWithBackoff';
    alertOnFailure: 'V2_32.AlertOnFailure';
  };
  
  // 关键安全原则
  safetyPrinciples: {
    failSafe: '失败时进入安全状态';
    failClosed: '检测失败时拒绝';
    defaultDeny: '默认拒绝';
  };
}
```

**关键引用**：V2_32 第十二章"默认兜底值-安全默认值"

> 下一篇：[22_cost_efficiency.md](./22_cost_efficiency.md) - 成本与效率
> 兜底降级：[32_fallback_degradation_engineering.md](./32_fallback_degradation_engineering.md)

---

## 九、密钥管理与网络安全 ⭐ V2.43新增

V2_21增加**密钥管理**和**网络安全**的工业级实践：

### 9.1 密钥管理（HashiCorp Vault）

```typescript
interface SecretsManagement {
  secretEngines: {
    kv: '键值存储';
    transit: '加密即服务';
    pki: '证书管理';
  };
  
  lifecycle: {
    rotation: '自动轮转';
    revocation: '即时撤销';
    audit: '完整审计';
  };
  
  dynamicCredentials: {
    generation: '运行时生成';
    ttl: number;
  };
}
```

### 9.2 网络安全（Istio/Linkerd/Cilium）

```typescript
interface NetworkSecurity {
  mtls: {
    enabled: boolean;
    mode: 'STRICT' | 'PERMISSIVE';
    certRotation: boolean;
  };
  
  zeroTrust: {
    verifyExplicitly: boolean;
    leastPrivilege: boolean;
    assumeBreach: boolean;
  };
}
```

### 9.3 API网关（Kong/APISIX/Envoy/Traefik）

```typescript
interface APIGateway {
  routing: ('path' | 'host' | 'header')[];
  plugins: ('auth' | 'rateLimit' | 'cors' | 'logging')[];
  authentication: ('apiKey' | 'oauth2' | 'jwt' | 'mtls')[];
}
```

### 9.4 合规审计（Vanta/Drata/EU AI Act）

```typescript
interface ComplianceAudit {
  frameworks: ('SOC2' | 'ISO27001' | 'GDPR' | 'EU_AI_ACT')[];
  dataSubjectRights: ('access' | 'rectification' | 'erasure' | 'portability')[];
  aiRiskClassification: ('unacceptable' | 'high' | 'limited' | 'minimal')[];
}
```

详细设计见V2_43补充工程化。

> 下一篇：[22_cost_efficiency.md](./22_cost_efficiency.md) - 成本与效率
> 兜底降级：[32_fallback_degradation_engineering.md](./32_fallback_degradation_engineering.md)
> 补充工程化：[43_supplementary_engineering.md](./43_supplementary_engineering.md)
