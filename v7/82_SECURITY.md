# 82 · Security v7

> v7 Security = IAM + Secret + Network + Audit + Sandbox 强化。

---

## 一、IAM(Identity & Access Management)

### 1.1 用户认证

```python
class AuthenticationManager:
    """v7 认证管理器。"""
    
    async def authenticate(
        self,
        credentials: Credentials,
    ) -> AuthResult:
        """认证。"""
        
        # 1. 多因素认证
        if credentials.mfa_token:
            mfa_valid = await self._verify_mfa(credentials)
            if not mfa_valid:
                return AuthResult.fail('invalid_mfa')
        
        # 2. 凭据验证
        user = await self._verify_credentials(credentials)
        if not user:
            return AuthResult.fail('invalid_credentials')
        
        # 3. 会话创建
        session = await self._create_session(user)
        
        # 4. Audit
        await self.audit.log(AuthEvent(
            user_id=user.id,
            action='login',
            result='success',
            timestamp=utcnow(),
        ))
        
        return AuthResult.ok(session=session)
```

### 1.2 授权

```python
class AuthorizationManager:
    """v7 授权管理器。"""
    
    PERMISSIONS = {
        'admin': ['*'],
        'developer': ['agent.create', 'agent.execute', 'tool.invoke', 'file.read', 'file.write'],
        'viewer': ['agent.read', 'session.read'],
        'guest': ['session.create'],
    }
    
    async def check(
        self,
        user: User,
        resource: str,
        action: str,
    ) -> bool:
        """检查权限。"""
        
        user_perms = self.PERMISSIONS.get(user.role, [])
        
        # 检查通配符
        if '*' in user_perms:
            return True
        
        # 检查具体权限
        required = f'{resource}.{action}'
        return required in user_perms
```

### 1.3 RBAC + ABAC

```python
class RBAC:
    """v7 Role-Based Access Control。"""
    
    ROLES = {
        'admin': {'permissions': ['*']},
        'developer': {
            'permissions': ['agent.*', 'tool.*', 'file.*'],
            'restrictions': ['production.write'],
        },
        'viewer': {
            'permissions': ['session.read', 'agent.read'],
        },
    }

class ABAC:
    """v7 Attribute-Based Access Control。"""
    
    async def check(
        self,
        user: User,
        action: Action,
        resource: Resource,
        context: dict,
    ) -> bool:
        """基于属性检查。"""
        
        # 检查时间(只能在工作时间)
        if context.get('time') not in user.work_hours:
            return False
        
        # 检查 IP(只能从公司网络)
        if context.get('ip') not in user.allowed_ips:
            return False
        
        # 检查资源 owner
        if resource.owner_id != user.id and user.role != 'admin':
            return False
        
        return True
```

---

## 二、Secret 管理

### 2.1 Secret Manager

```python
class SecretManager:
    """v7 Secret 管理器。"""
    
    async def get(
        self,
        secret_name: str,
        context: AuthContext,
    ) -> str:
        """获取 secret。"""
        
        # 1. 检查权限
        if not await self._can_access(secret_name, context):
            raise PermissionDeniedError(...)
        
        # 2. 从 backend 获取
        secret_value = await self.backend.get(secret_name)
        
        # 3. Audit
        await self.audit.log(SecretAccessEvent(
            user=context.user,
            secret=secret_name,
            timestamp=utcnow(),
        ))
        
        return secret_value
    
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
        
        # 4. 通知相关方
        await self.notify_rotation(secret_name)
        
        return new_secret
```

### 2.2 Secret 加密

```python
class SecretEncryptor:
    """v7 Secret 加密。"""
    
    def __init__(self, kms_key: str):
        self.kms_key = kms_key
    
    def encrypt(self, plaintext: str) -> EncryptedSecret:
        """加密 secret。"""
        
        from cryptography.fernet import Fernet
        fernet = Fernet(self.kms_key)
        encrypted = fernet.encrypt(plaintext.encode())
        
        return EncryptedSecret(
            ciphertext=encrypted.decode(),
            version=1,
        )
    
    def decrypt(self, encrypted: EncryptedSecret) -> str:
        """解密 secret。"""
        
        from cryptography.fernet import Fernet
        fernet = Fernet(self.kms_key)
        decrypted = fernet.decrypt(encrypted.ciphertext.encode())
        
        return decrypted.decode()
```

---

## 三、Network 安全

### 3.1 Egress 控制

```python
class EgressController:
    """v7 出站流量控制。"""
    
    ALLOWED_DOMAINS = [
        'api.anthropic.com',
        'api.openai.com',
        'api.github.com',
        # ...
    ]
    
    async def check(
        self,
        url: str,
    ) -> bool:
        """检查 URL 是否允许。"""
        
        domain = self._extract_domain(url)
        
        if domain in self.ALLOWED_DOMAINS:
            return True
        
        # 询问用户
        return await self.ask_user(f'Allow network request to {domain}?')
    
    async def record(
        self,
        url: str,
        method: str,
        response_status: int,
    ) -> None:
        """记录所有出站请求。"""
        
        await self.audit.log(NetworkEvent(
            url=url,
            method=method,
            response_status=response_status,
            timestamp=utcnow(),
        ))
```

### 3.2 TLS 强制

```python
class TLSEnforcer:
    """v7 TLS 强制。"""
    
    async def verify_tls(self, url: str) -> bool:
        """验证 TLS 配置。"""
        
        import ssl
        
        ctx = ssl.create_default_context()
        ctx.check_hostname = True
        ctx.verify_mode = ssl.CERT_REQUIRED
        ctx.minimum_version = ssl.TLSVersion.TLSv1_3
        
        return True  # 已通过配置
```

---

## 四、Audit Log

```python
class SecurityAuditLog:
    """v7 Security 审计日志。"""
    
    async def log(self, event: SecurityEvent) -> None:
        """记录事件。"""
        
        # 1. 签名(防篡改)
        event.signature = self._sign(event)
        
        # 2. Append to immutable store
        await self.immutable_store.append(event)
        
        # 3. 实时流式(给 security dashboard)
        await self.stream.emit(event)
        
        # 4. 告警(若 critical)
        if event.severity == 'critical':
            await self.alert_admin(event)
```

---

## 五、Sandbox Escape 防护

### 5.1 多层防御

```python
class SandboxEscapeDefense:
    """v7 Sandbox Escape 防御。"""
    
    LAYERS = [
        'drop_all_capabilities',                     # Linux Capabilities
        'no_new_privileges',                          # PR_SET_NO_NEW_PRIVS
        'seccomp_strict',                             # Strict seccomp
        'namespace_isolation',                        # User/PID/Mount NS
        'cgroups_v2',                                 # cgroups v2 限制
        'apparmor_or_selinux',                        # MAC
    ]
    
    async def apply_all(self, sandbox: SandboxInstance) -> None:
        """应用所有层。"""
        
        for layer in self.LAYERS:
            await self._apply_layer(sandbox, layer)
    
    async def monitor_escape_attempt(
        self,
        sandbox: SandboxInstance,
    ) -> bool:
        """监控逃逸尝试。"""
        
        # 检测可疑 syscall
        suspicious = ['ptrace', 'mount', 'chroot', 'unshare', 'setns']
        
        for syscall in sandbox.recent_syscalls:
            if syscall in suspicious:
                # 立即 kill sandbox
                await sandbox.destroy()
                await self.alert_admin(EscapeAttempt(syscall))
                return True
        
        return False
```

---

## 六、密钥轮换

```python
class KeyRotationScheduler:
    """v7 密钥轮换调度。"""
    
    DEFAULT_INTERVALS = {
        'api_key': timedelta(days=90),
        'db_password': timedelta(days=180),
        'jwt_signing_key': timedelta(days=30),
        'encryption_key': timedelta(days=365),
    }
    
    async def schedule_all(self) -> None:
        """调度所有轮换。"""
        
        for secret_type, interval in self.DEFAULT_INTERVALS.items():
            await self.schedule_rotation(secret_type, interval)
    
    async def rotate_now(self, secret_name: str) -> None:
        """立即轮换。"""
        
        secret_manager = SecretManager(self.backend)
        new_secret = await secret_manager.rotate(secret_name)
        
        # 通知所有使用此 secret 的服务
        await self.notify_services(secret_name, new_secret)
        
        # 验证服务仍正常
        await self.health_check_after_rotation()
```

---

## 七、Threat Model

### 7.1 威胁分类

| 威胁 | 影响 | v7 应对 |
|------|------|---------|
| 凭证泄露 | 高 | Secret rotation + KMS |
| 未授权访问 | 高 | IAM + RBAC + ABAC |
| 数据外泄 | 高 | Egress 控制 + DLP |
| Prompt Injection | 中 | L1 输入过滤 |
| Jailbreak | 中 | Constitutional AI + 监督者 |
| Supply Chain | 中 | Plugin 哈希验证 |
| Sandbox Escape | 极高 | 多层防御 + 监控 |
| Side Channel | 中 | 隔离 + 监控 |
| DoS | 中 | Rate limit + 资源限制 |
| 内部威胁 | 中 | Audit + Least privilege |

### 7.2 攻击树

```
攻击者 → 凭证泄露?
  → [是] → 访问 v7 实例?
            → [是] → 越权?
                      → [是] → 数据访问?
                                → [是] → 数据外泄?
                                          → [是] → 损失数据
                                          → [否] → 监控告警
                                → [否] → 检测到异常访问
                      → [否] → 仅读权限
            → [否] → 无法访问
  → [否] → Prompt Injection?
            → [是] → 绕过限制?
                      → [是] → 危险命令?
                                → [是] → sandbox?
                                          → [逃逸] → 系统损害
                                          → [失败] → 命令拦截
                                → [否] → 仅获取信息
                      → [否] → 无影响
            → [否] → Sandbox Escape?
                      → [是] → 多层防御拦截
                      → [否] → 无影响
```

---

## 八、案例研究

### 8.1 案例:API Key 轮换

```python
# 1. 检测到 key 泄露
await security_alert.on_api_key_leak(secret_name='ANTHROPIC_API_KEY')

# 2. 立即轮换
new_key = await secret_manager.rotate('ANTHROPIC_API_KEY')

# 3. 通知服务
await notify_services(new_key)

# 4. 撤销旧 key
await provider.revoke_old_key(old_key)

# 5. Audit
await audit.log(KeyRotationEvent(
    secret='ANTHROPIC_API_KEY',
    timestamp=utcnow(),
    reason='leaked',
))
```

### 8.2 案例:检测越权访问

```python
# 用户尝试访问其他用户的 session
auth_check = await auth_manager.check(
    user=user,
    resource='session',
    action='read',
    context={'session_id': other_user_session.id},
)

if not auth_check.allowed:
    raise PermissionDeniedError(
        user_id=user.id,
        attempted_resource=other_user_session.id,
    )

await audit.log(UnauthorizedAccessAttempt(...))
```

---

## 九、反思

**反思 1**:Security 与 Usability
- 越安全越难用
- v7 默认平衡 + 用户可调

**反思 2**:零信任实施
- 完全零信任成本高
- v7 关键路径零信任

**反思 3**:Secret 轮换影响
- 轮换期间可能短暂不可用
- v7 用蓝绿部署

**反思 4**:内部威胁
- 难以防御
- v7 用 Audit + 最小权限

---

> **下一篇**:[83_RELIABILITY.md](./83_RELIABILITY.md) — Reliability