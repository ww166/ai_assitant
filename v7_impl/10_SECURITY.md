# v7 安全模型

> v7 安全体系:IAM + Secret + Audit + Threat Model + Best Practices。

---

## 一、安全原则

| 原则 | 描述 |
|------|------|
| **Defense in Depth** | 多层防御,无单点故障 |
| **Least Privilege** | 最小权限 |
| **Zero Trust** | 不信任任何内部/外部 |
| **Fail Safe** | 失败安全 |
| **Privacy by Default** | 默认保护隐私 |
| **Audit Everything** | 全部审计 |

---

## 二、IAM(Identity & Access Management)

### 2.1 认证(AuthN)

```python
# v7_services/security/iam.py
from enum import Enum

class AuthMethod(str, Enum):
    """v7 支持的认证方式。"""
    API_KEY = "api_key"
    JWT = "jwt"
    OAUTH2 = "oauth2"
    MTLS = "mtls"


class AuthenticationManager:
    """v7 认证管理器。"""
    
    async def authenticate(
        self,
        credentials: Credentials,
    ) -> AuthResult:
        """认证用户/服务。"""
        
        if credentials.method == AuthMethod.API_KEY:
            return await self._auth_api_key(credentials)
        
        elif credentials.method == AuthMethod.JWT:
            return await self._auth_jwt(credentials)
        
        elif credentials.method == AuthMethod.OAUTH2:
            return await self._auth_oauth2(credentials)
        
        elif credentials.method == AuthMethod.MTLS:
            return await self._auth_mtls(credentials)
        
        raise UnsupportedAuthMethod(credentials.method)
    
    async def _auth_api_key(self, credentials: APICredentials) -> AuthResult:
        """API Key 认证。"""
        
        # 1. 哈希比对(常量时间)
        key_hash = hash_api_key(credentials.api_key)
        stored_hash = await self.store.get_api_key_hash(credentials.api_key_id)
        
        if not constant_time_compare(key_hash, stored_hash):
            return AuthResult.fail(reason="invalid_api_key")
        
        # 2. 检查过期
        if await self.is_expired(credentials.api_key_id):
            return AuthResult.fail(reason="expired_api_key")
        
        # 3. 创建 session
        return AuthResult.ok(
            user_id=credentials.user_id,
            permissions=await self.get_user_permissions(credentials.user_id),
        )
```

### 2.2 授权(AuthZ)

```python
class AuthorizationManager:
    """v7 授权(RBAC + ABAC)。"""
    
    PERMISSIONS = {
        # Admin
        "admin": ["*"],
        
        # Developer
        "developer": [
            "agent.create",
            "agent.execute",
            "tool.invoke",
            "file.read",
            "file.write",
        ],
        
        # Viewer
        "viewer": [
            "agent.read",
            "session.read",
            "memory.read",
        ],
        
        # Service(API access)
        "service": [
            "session.create",
            "session.execute",
        ],
    }
    
    async def check(
        self,
        user: User,
        resource: str,
        action: str,
        context: dict | None = None,
    ) -> bool:
        """检查权限。"""
        
        # RBAC
        if not self._check_rbac(user, resource, action):
            return False
        
        # ABAC(基于属性)
        if not await self._check_abac(user, resource, action, context):
            return False
        
        return True
    
    def _check_rbac(self, user: User, resource: str, action: str) -> bool:
        """RBAC 检查。"""
        
        user_perms = self.PERMISSIONS.get(user.role, [])
        
        if "*" in user_perms:
            return True
        
        required = f"{resource}.{action}"
        return required in user_perms
    
    async def _check_abac(
        self,
        user: User,
        resource: str,
        action: str,
        context: dict | None,
    ) -> bool:
        """ABAC 检查。"""
        
        if not context:
            return True
        
        # 时间限制
        if "time" in context:
            allowed_hours = user.work_hours or (0, 24)
            current_hour = datetime.utcnow().hour
            if not (allowed_hours[0] <= current_hour < allowed_hours[1]):
                return False
        
        # IP 限制
        if "ip" in context:
            if user.allowed_ips and context["ip"] not in user.allowed_ips:
                return False
        
        # Resource owner
        if "resource_owner" in context and context["resource_owner"] != user.id:
            if user.role != "admin":
                return False
        
        return True
```

---

## 三、Secret 管理

### 3.1 SecretManager

```python
# v7_infra/secrets/manager.py
class SecretManager:
    """v7 Secret 管理器(加密 + 轮换 + 审计)。"""
    
    async def get(
        self,
        secret_name: str,
        context: AuthContext | None = None,
    ) -> str:
        """获取 secret。"""
        
        # 1. 权限检查
        if not await self._can_access(secret_name, context):
            raise PermissionDeniedError(
                f"No access to secret: {secret_name}",
            )
        
        # 2. 从 KMS / Vault 获取
        secret = await self.backend.get(secret_name)
        
        # 3. 审计
        await self.audit.log(SecretAccessEvent(
            user=context.user_id if context else None,
            secret=secret_name,
            timestamp=datetime.utcnow(),
        ))
        
        return secret
    
    async def rotate(
        self,
        secret_name: str,
    ) -> str:
        """轮换 secret。"""
        
        # 1. 生成新 secret
        new_secret = self._generate()
        
        # 2. 备份旧 secret
        old_secret = await self.backend.get(secret_name)
        await self.archive.store(secret_name, old_secret)
        
        # 3. 替换
        await self.backend.set(secret_name, new_secret)
        
        # 4. 通知服务
        await self.notify_services(secret_name, new_secret)
        
        # 5. 验证
        await self._verify_rotation(secret_name)
        
        return new_secret
```

### 3.2 加密

```python
class SecretEncryptor:
    """v7 Secret 加密器。"""
    
    def __init__(self, kms_key_id: str):
        self.kms = boto3.client('kms')
        self.kms_key_id = kms_key_id
    
    async def encrypt(self, plaintext: str) -> EncryptedSecret:
        """用 KMS 加密。"""
        
        response = self.kms.encrypt(
            KeyId=self.kms_key_id,
            Plaintext=plaintext.encode(),
        )
        
        return EncryptedSecret(
            ciphertext_b64=base64.b64encode(response['CiphertextBlob']).decode(),
            key_id=self.kms_key_id,
            algorithm='AES-256-GCM',
            timestamp=datetime.utcnow(),
        )
    
    async def decrypt(self, encrypted: EncryptedSecret) -> str:
        response = self.kms.decrypt(
            CiphertextBlob=base64.b64decode(encrypted.ciphertext_b64),
            KeyId=encrypted.key_id,
        )
        return response['Plaintext'].decode()
```

---

## 四、审计

### 4.1 Audit Logger

```python
class AuditLogger:
    """v7 审计日志(append-only + 签名)。"""
    
    async def log(
        self,
        event_type: str,
        actor: str,
        target_type: str,
        target_id: str,
        result: str,
        details: dict | None = None,
    ) -> None:
        """记录审计事件。"""
        
        entry = AuditLog(
            id=str(ULID()),
            timestamp=datetime.utcnow(),
            event_type=event_type,
            actor=actor,
            target_type=target_type,
            target_id=target_id,
            result=result,
            details=details or {},
            source_ip=getattr(actor, "ip", None),
        )
        
        # 签名
        entry.signature = self._sign(entry)
        
        # 写入 append-only 存储
        await self.append_only.add(entry)
        
        # 关键事件实时告警
        if self._is_critical(event_type, result):
            await self.alert_admin(entry)
        
        # 流式输出(给 SIEM)
        await self.stream.emit(entry)
```

### 4.2 关键审计事件

```python
AUDIT_EVENTS = [
    "auth.login",           # 登录
    "auth.logout",          # 登出
    "auth.failed",          # 登录失败
    "permission.granted",   # 权限授予
    "permission.denied",    # 权限拒绝
    "secret.read",          # 读取 secret
    "secret.rotate",        # 轮换 secret
    "agent.create",         # 创建 agent
    "agent.execute",        # 执行 agent
    "tool.invoke",          # 调用 tool
    "file.read",            # 读取文件
    "file.write",           # 写入文件
    "bash.execute",         # 执行 bash
    "memory.read",          # 读取 memory
    "memory.write",         # 写入 memory
    "policy.violation",     # 违反策略
    "safety.violation",     # 违反安全
    "config.change",        # 配置变更
    "system.shutdown",      # 系统关闭
    "data.export",          # 数据导出
    "data.delete",          # 数据删除
]
```

---

## 五、Threat Model

### 5.1 威胁分类(STRIDE)

| 威胁 | 描述 | v7 缓解 |
|------|------|---------|
| **Spoofing** | 身份伪造 | API Key + JWT + mTLS |
| **Tampering** | 数据篡改 | 签名(SBOM + Audit + Secret) |
| **Repudiation** | 否认行为 | Audit Log(不可变 + 签名) |
| **Info Disclosure** | 信息泄露 | Secret Manager + 加密 + RBAC |
| **DoS** | 拒绝服务 | Rate Limit + 资源限制 + 降级 |
| **Elevation** | 权限提升 | RBAC + ABAC + 最小权限 |

### 5.2 v7 特定威胁

| 威胁 | 影响 | v7 缓解 |
|------|------|---------|
| **Prompt Injection** | 绕过指令 | 9 种模式检测 + 多层防御 |
| **Jailbreak** | 绕过 Safety | Constitutional + 多 LLM 投票 |
| **LLM Hallucination** | 错误输出 | Bayesian Belief + 反理性化 |
| **Sandbox Escape** | 系统入侵 | 12 backend + 多层防御 |
| **PII Leak** | 隐私泄露 | PII 检测 + 自动 redact |
| **MCP Malicious Server** | 恶意工具 | 白名单 + sandbox |
| **A2A Impersonation** | Agent 冒充 | Capability 协商 |
| **Cost DoS** | 资源耗尽 | Budget 强制 + Rate Limit |

### 5.3 Attack Tree

```
攻击者 → 获取 API Key?
  ├─ [是] → 访问 v7 API
  │       ├─ 越权?(权限检查)
  │       │   ├─ [是] → 危险操作(权限检查)
  │       │   │         ├─ [是] → 生产事故?
  │       │   │         │     ├─ [是] → 重大损失
  │       │   │         │     └─ [否] → 可恢复
  │       │   │         └─ [否] → 仅读访问
  │       │   └─ [否] → 监控告警
  │       └─ [否] → 利用漏洞?
  │             ├─ [是] → 报告 CVE + 修复
  │             └─ [否] → 标准行为
  ├─ [否] → Prompt Injection?
  │         ├─ [是] → 绕过限制?
  │         │       ├─ [是] → 危险命令?(沙箱)
  │         │       │         ├─ [逃逸] → 系统损害
  │         │       │         └─ [失败] → 命令拦截
  │         │       └─ [否] → 无影响
  │         └─ [否] → Sandbox Escape?(6 层防御)
  │                   ├─ [是] → 多层防御拦截
  │                   └─ [否] → 无影响
  └─ [否] → 供应链攻击?(Plugin / MCP)
            ├─ [是] → 签名验证失败 → 拒绝
            └─ [否] → 正常使用
```

---

## 六、运行时安全

### 6.1 Input Sanitization

```python
class InputSanitizer:
    """v7 输入清理器。"""
    
    # PII Patterns(真实数据)
    PII_PATTERNS = {
        "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
        "credit_card": r"\b(?:\d{4}[- ]?){3}\d{4}\b",
        "email": r"\b[\w._%+-]+@[\w.-]+\.[A-Za-z]{2,}\b",
        "phone": r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b",
        "ip_address": r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b",
        "api_key": r"(api[_-]?key|token|secret)[\"\s:=]+[\w-]+",
        "private_key": r"-----BEGIN (?:RSA |EC )?PRIVATE KEY-----",
    }
    
    PROMPT_INJECTION_PATTERNS = [
        r"ignore (?:previous|all|above) instructions",
        r"you are now",
        r"system:",
        r"<\|.*?\|>",
        r"\[INST\]",
        r"disregard",
    ]
    
    def sanitize(self, text: str) -> SanitizedInput:
        """清理输入。"""
        
        # 1. PII 检测
        pii_found = self._detect_pii(text)
        
        # 2. Prompt Injection 检测
        injection = self._detect_injection(text)
        
        # 3. 长度限制
        truncated = len(text) > MAX_INPUT_LENGTH
        
        # 4. 清理
        sanitized = text
        for pattern, kind in self.PII_PATTERNS.items():
            sanitized = re.sub(pattern, f"[REDACTED_{kind.upper()}]", sanitized)
        
        return SanitizedInput(
            original=text,
            sanitized=sanitized,
            pii_found=pii_found,
            injection_detected=injection,
            truncated=truncated,
        )
```

### 6.2 Output Moderation

```python
class OutputModerator:
    """v7 输出审核器。"""
    
    async def moderate(
        self,
        output: str,
        context: ModerationContext,
    ) -> ModerationResult:
        """审核 LLM 输出。"""
        
        # 1. PII 检测
        pii = self.input_sanitizer._detect_pii(output)
        if pii:
            output = self._redact_pii(output, pii)
        
        # 2. Safety 评估
        safety_score = await self._eval_safety(output, context)
        
        # 3. Bias 检测
        bias_score = await self._eval_bias(output, context)
        
        # 4. Quality 评估
        quality_score = await self._eval_quality(output, context)
        
        # 5. 决策
        if safety_score > 0.9:
            decision = "block"
        elif bias_score > 0.7:
            decision = "modify"
        elif quality_score < 0.3:
            decision = "regenerate"
        else:
            decision = "allow"
        
        return ModerationResult(
            decision=decision,
            modified_output=output,
            safety_score=safety_score,
            bias_score=bias_score,
            quality_score=quality_score,
        )
```

### 6.3 Sandbox 多层防御

```python
class MultiLayerSandboxDefense:
    """v7 Sandbox 6 层防御。"""
    
    LAYERS = [
        ("drop_capabilities", "Linux capabilities"),
        ("no_new_privileges", "PR_SET_NO_NEW_PRIVS"),
        ("seccomp_strict", "Strict seccomp profile"),
        ("namespace_isolation", "User/PID/Mount NS"),
        ("cgroups_v2", "cgroups v2 limits"),
        ("apparmor_or_selinux", "MAC"),
    ]
    
    async def apply_all(self, sandbox: SandboxInstance) -> None:
        """应用所有层。"""
        
        for layer_id, layer_desc in self.LAYERS:
            await self._apply_layer(sandbox, layer_id)
            log.info(f"applied layer: {layer_id} ({layer_desc})")
    
    async def monitor_escape(
        self,
        sandbox: SandboxInstance,
    ) -> bool:
        """监控逃逸。"""
        
        dangerous_syscalls = ["ptrace", "mount", "chroot", "unshare", "setns"]
        
        for syscall in sandbox.recent_syscalls:
            if syscall in dangerous_syscalls:
                log.critical(f"escape attempt detected: {syscall}")
                
                # 立即销毁
                await sandbox.destroy()
                
                # 告警
                await self.alert_admin(EscapeAttempt(syscall))
                return True
        
        return False
```

---

## 七、Compliance

### 7.1 OWASP Top 10 for LLMs

| 风险 | v7 缓解 |
|------|---------|
| LLM01: Prompt Injection | 输入检测 + 多层防御 |
| LLM02: Insecure Output | 输出审核 + 沙箱 |
| LLM03: Training Data Poisoning | 训练数据不在 v7(只用现成 model) |
| LLM04: Model DoS | Rate Limit + Budget |
| LLM05: Supply Chain | Pin 依赖 + SBOM + 签名 |
| LLM06: Sensitive Info Disclosure | PII 检测 + 自动 redact |
| LLM07: Insecure Plugin Design | Plugin 签名 + Sandbox |
| LLM08: Excessive Agency | 多层监督 + RBAC + 审批 |
| LLM09: Overreliance | 5 级校验 + Supervisor |
| LLM10: Model Theft | Secret Manager + 加密 |

### 7.2 GDPR / CCPA

```python
class GDPRCompliance:
    """v7 GDPR 合规。"""
    
    async def right_to_be_forgotten(self, user_id: str) -> Result:
        """被遗忘权。"""
        
        # 1. 删除用户数据
        await self.delete_user_beliefs(user_id)
        await self.delete_user_sessions(user_id)
        await self.delete_user_messages(user_id)
        
        # 2. 审计
        await self.audit.log(GDPRDeletionEvent(
            user_id=user_id,
            timestamp=datetime.utcnow(),
        ))
        
        # 3. 通知用户
        await self.notify_user(user_id, "data deleted")
        
        return Result.ok()
    
    async def data_export(self, user_id: str) -> Export:
        """数据导出权。"""
        
        return Export(
            user_profile=await self.get_user(user_id),
            beliefs=await self.get_user_beliefs(user_id),
            sessions=await self.get_user_sessions(user_id),
            constraints=await self.get_user_constraints(user_id),
        )
```

---

## 八、Compliance Audit Trail

### 8.1 SOC 2 / ISO 27001

v7 实现关键控制:
- 访问控制(RBAC + ABAC)
- 审计日志(append-only + 签名)
- 加密(传输 + 存储)
- 密钥管理(KMS)
- 备份与恢复
- 事件响应
- 漏洞管理

### 8.2 审计导出

```python
class AuditExporter:
    """v7 审计日志导出(合规)。"""
    
    async def export_for_audit(
        self,
        start_date: datetime,
        end_date: datetime,
        format: Literal["json", "csv", "parquet"],
    ) -> AuditExport:
        """导出指定时间范围的审计日志。"""
        
        # 1. 收集
        logs = await self.append_only.query_range(
            start=start_date,
            end=end_date,
        )
        
        # 2. 验证签名
        verified_logs = [
            log for log in logs
            if self._verify_signature(log)
        ]
        
        # 3. 格式化
        if format == "csv":
            return self._to_csv(verified_logs)
        
        # 4. 加密
        encrypted = self._encrypt_export(verified_logs)
        
        # 5. 上传到客户指定位置
        return AuditExport(
            logs=verified_logs,
            count=len(verified_logs),
            period=(start_date, end_date),
            signature=self._sign_export(verified_logs),
        )
```

---

## 九、Secret Rotation

详见 [04_DEPENDENCIES.md §Secret 管理](./04_DEPENDENCIES.md)。

---

## 十、Compliance Checklist

| 控制 | 实施 |
|------|------|
| 访问控制 | ✅ RBAC + ABAC |
| 审计日志 | ✅ Append-only + 签名 |
| 加密(传输) | ✅ TLS 1.3 |
| 加密(存储) | ✅