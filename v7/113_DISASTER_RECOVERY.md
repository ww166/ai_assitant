# 113 · Disaster Recovery v7

> v7 Disaster Recovery = 备份策略 + RPO/RTO + 多区域 + 灾难演练。

---

## 一、RPO / RTO

### 1.1 定义

- **RPO**(Recovery Point Objective):最大可容忍数据丢失时间
  - 例:RPO = 1 小时 → 最坏丢失 1 小时数据
- **RTO**(Recovery Time Objective):最大可容忍服务中断时间
  - 例:RTO = 4 小时 → 最坏 4 小时不可用

### 1.2 v7 默认

```python
V7_DEFAULT_RPO = timedelta(hours=1)               # 1 小时数据丢失容忍
V7_DEFAULT_RTO = timedelta(hours=4)               # 4 小时恢复时间
```

---

## 二、备份策略

### 2.1 备份类型

```python
class BackupType(str, Enum):
    """v7 备份类型。"""
    
    FULL = 'full'                                  # 全量
    INCREMENTAL = 'incremental'                    # 增量
    DIFFERENTIAL = 'differential'                  # 差异
    SNAPSHOT = 'snapshot'                          # 快照
    WAL = 'wal'                                    # Write-Ahead Log
```

### 2.2 备份 Schedule

```python
class BackupScheduler:
    """v7 备份调度器。"""
    
    DEFAULT_SCHEDULE = {
        'full_backup': {
            'frequency': 'weekly',
            'day': 'sunday',
            'time': '02:00',
            'retention_days': 90,
        },
        'incremental_backup': {
            'frequency': 'daily',
            'time': '02:00',
            'retention_days': 7,
        },
        'wal_archive': {
            'frequency': 'continuous',
            'retention_hours': 24,
        },
        'config_backup': {
            'frequency': 'on_change',
            'retention_count': 50,
        },
    }
```

### 2.3 备份实施

```python
class BackupEngine:
    """v7 备份引擎。"""
    
    async def full_backup(self) -> BackupResult:
        """全量备份。"""
        
        backup_id = BackupId(ulid())
        
        # 1. 数据库
        db_dump = await self._dump_database()
        
        # 2. 文件系统
        fs_dump = await self._dump_filesystem()
        
        # 3. 配置
        config_dump = await self._dump_config()
        
        # 4. Skills / Beliefs
        knowledge_dump = await self._dump_knowledge()
        
        # 5. 压缩 + 加密
        archive = self._compress_and_encrypt({
            'database': db_dump,
            'filesystem': fs_dump,
            'config': config_dump,
            'knowledge': knowledge_dump,
            'timestamp': utcnow().isoformat(),
        })
        
        # 6. 上传到异地存储
        await self.upload_to_offsite(backup_id, archive)
        
        # 7. 索引
        await self.index_backup(backup_id, metadata={
            'size_bytes': len(archive),
            'type': 'full',
            'contains': ['database', 'filesystem', 'config', 'knowledge'],
        })
        
        return BackupResult(
            backup_id=backup_id,
            size_bytes=len(archive),
            timestamp=utcnow(),
        )
    
    async def incremental_backup(self) -> BackupResult:
        """增量备份。"""
        
        # 找到上次全量/增量备份
        last_backup = await self.get_last_backup()
        
        # 自 last_backup 后的所有变更
        changes = await self.get_changes_since(last_backup.id)
        
        archive = self._compress_and_encrypt({
            'base_backup_id': last_backup.id,
            'changes': changes,
            'timestamp': utcnow().isoformat(),
        })
        
        await self.upload_to_offsite(BackupId(ulid()), archive)
        
        return BackupResult(...)
```

---

## 三、异地存储(Offsite Storage)

### 3.1 多区域

```python
OFFSITE_REGIONS = [
    'us-east-1',
    'us-west-2',
    'eu-west-1',
    'ap-southeast-1',
]

class OffsiteStorage:
    """v7 异地存储。"""
    
    async def upload_to_multiple(
        self,
        backup_id: BackupId,
        archive: bytes,
    ) -> UploadResult:
        """上传到多个区域。"""
        
        results = []
        
        for region in OFFSITE_REGIONS:
            try:
                result = await self._upload_to_region(region, backup_id, archive)
                results.append(result)
            except Exception as e:
                log.error(f'Upload to {region} failed: {e}')
        
        return UploadResult(
            backup_id=backup_id,
            successful_regions=[r.region for r in results if r.success],
            failed_regions=[r.region for r in results if not r.success],
        )
```

### 3.2 加密

```python
class BackupEncryptor:
    """v7 备份加密。"""
    
    async def encrypt(self, data: bytes) -> bytes:
        """加密备份。"""
        
        # 用 KMS 加密数据密钥
        data_key = await self.kms.generate_data_key()
        
        # 用 data_key 加密数据
        encrypted_data = self._aes_encrypt(data, data_key.plaintext)
        
        # 用 KMS 加密 data_key
        encrypted_key = await self.kms.encrypt(data_key.plaintext)
        
        # 组合
        return EncryptedBackup(
            data=encrypted_data,
            encrypted_key=encrypted_key,
            algorithm='AES-256-GCM',
        )
```

---

## 四、恢复

### 4.1 恢复流程

```python
class DisasterRecoveryManager:
    """v7 Disaster Recovery Manager。"""
    
    async def recover(
        self,
        target_time: datetime | None = None,         # 恢复到何时
        backup_id: BackupId | None = None,           # 或指定 backup
    ) -> RecoveryResult:
        """执行恢复。"""
        
        # 1. 选择备份
        if backup_id is None:
            backup_id = await self._select_backup(target_time)
        
        backup = await self.download_backup(backup_id)
        
        # 2. 解密 + 解压
        decrypted = await self.decryptor.decrypt(backup.data)
        restored = self._decompress(decrypted)
        
        # 3. 验证备份
        if not await self._verify_backup(restored):
            raise CorruptedBackupError(...)
        
        # 4. 准备恢复环境
        await self._prepare_target_environment()
        
        # 5. 恢复
        await self._restore_database(restored['database'])
        await self._restore_filesystem(restored['filesystem'])
        await self._restore_config(restored['config'])
        await self._restore_knowledge(restored['knowledge'])
        
        # 6. 验证恢复
        await self._verify_restored_system()
        
        # 7. 启动服务
        await self._start_services()
        
        return RecoveryResult(
            success=True,
            backup_id=backup_id,
            recovery_time=utcnow() - self.recovery_start_time,
        )
```

### 4.2 部分恢复

```python
async def restore_specific_components(
    self,
    components: list[str],                          # ['database', 'config', ...]
    backup_id: BackupId,
) -> PartialRecoveryResult:
    """只恢复指定组件。"""
    
    backup = await self.download_backup(backup_id)
    decrypted = await self.decryptor.decrypt(backup.data)
    restored = self._decompress(decrypted)
    
    results = {}
    
    for component in components:
        if component not in restored:
            results[component] = RestoreResult(success=False, reason='not in backup')
            continue
        
        try:
            await getattr(self, f'_restore_{component}')(restored[component])
            results[component] = RestoreResult(success=True)
        except Exception as e:
            results[component] = RestoreResult(success=False, error=str(e))
    
    return PartialRecoveryResult(components=results)
```

---

## 五、灾难场景与响应

### 5.1 灾难分类

```python
DISASTER_SCENARIOS = {
    'single_server_failure': {
        'description': '单个 server 崩溃',
        'rto': timedelta(minutes=15),
        'rpo': timedelta(seconds=0),                # 无数据丢失
        'recovery': 'auto_failover_to_replica',
    },
    'datacenter_failure': {
        'description': '整个 datacenter 不可用',
        'rto': timedelta(hours=2),
        'rpo': timedelta(minutes=15),                # 最后 WAL
        'recovery': 'failover_to_backup_region',
    },
    'data_corruption': {
        'description': '数据库损坏',
        'rto': timedelta(hours=1),
        'rpo': timedelta(hours=1),                   # 最后 hourly backup
        'recovery': 'restore_from_backup',
    },
    'ransomware': {
        'description': '数据被勒索软件加密',
        'rto': timedelta(hours=8),
        'rpo': timedelta(hours=24),                  # 最后 daily backup
        'recovery': 'restore_from_offsite_backup',
    },
    'disaster_full_loss': {
        'description': '完全灾难(地震等)',
        'rto': timedelta(hours=24),
        'rpo': timedelta(hours=24),                  # 最后 daily backup
        'recovery': 'restore_from_offsite_to_new_datacenter',
    },
}
```

### 5.2 Runbook

```yaml
# runbooks/datacenter_failure.md
name: Datacenter Failure
trigger: Datacenter unreachable for > 5 minutes
severity: critical

steps:
  1. Verify datacenter is actually down (not network issue)
  2. Notify all users of degraded service
  3. Initiate failover to backup region
  4. Verify services running in backup
  5. Restore data from latest backup (if needed)
  6. Verify all functionality
  7. Communicate status to users
  8. Investigate root cause of failure
  9. Plan primary datacenter restoration
  10. Execute reverse failover when ready
```

---

## 六、演练(Drill)

### 6.1 定期演练

```python
class DRDrillScheduler:
    """v7 DR Drill 调度。"""
    
    DRILL_FREQUENCY = {
        'tabletop_exercise': 'monthly',             # 桌面演练
        'component_test': 'quarterly',              # 组件测试
        'full_dr_test': 'semi_annually',            # 全 DR 测试
    }
    
    async def schedule_drills(self) -> None:
        """调度演练。"""
        
        for drill_type, frequency in self.DRILL_FREQUENCY.items():
            await self.schedule(
                drill=drill_type,
                frequency=frequency,
            )
```

### 6.2 Tabletop Exercise

```python
async def tabletop_exercise(scenario: DisasterScenario) -> DrillResult:
    """桌面演练。"""
    
    # 1. 召集团队
    team = ['oncall', 'sre', 'engineering-lead', 'product-manager']
    
    # 2. 介绍场景
    presentation = f"""
    SCENARIO: {scenario.description}
    
    Impact:
    - {scenario.impact}
    
    RTO: {scenario.rto}
    RPO: {scenario.rpo}
    
    Tasks:
    1. Who declares the disaster?
    2. What's the first action?
    3. How do we communicate to users?
    4. How do we recover?
    5. How do we verify?
    6. How do we document?
    """
    
    # 3. 角色扮演
    # 4. 决策点
    # 5. 评估
    # 6. 改进建议
    ...
```

---

## 七、Communication Plan

### 7.1 Status Page

```python
class StatusPage:
    """v7 Status Page。"""
    
    async def update_status(
        self,
        component: str,
        status: Literal['operational', 'degraded', 'partial_outage', 'major_outage', 'maintenance'],
        message: str,
    ) -> None:
        """更新状态。"""
        
        incident = Incident(
            component=component,
            status=status,
            message=message,
            timestamp=utcnow(),
        )
        
        await self.status_page_service.update(incident)
        
        # 通知用户
        if status in ('major_outage', 'partial_outage'):
            await self.notify_users(incident)
```

### 7.2 用户通知模板

```python
NOTIFICATION_TEMPLATES = {
    'incident_started': '''
    ⚠️ {service} is experiencing issues.
    
    Started: {start_time}
    Impact: {impact}
    
    We are investigating. Updates: {status_url}
    ''',
    
    'incident_resolved': '''
    ✅ {service} is now fully operational.
    
    Resolved at: {end_time}
    Duration: {duration}
    
    Postmortem: {postmortem_url}
    ''',
}
```

---

## 八、案例研究

### 8.1 案例:Datacenter Failure

```
1. 主 datacenter 网络故障
2. 健康检查失败
3. 自动触发 failover
4. 切流量到 backup region
5. 从异地备份恢复(15 分钟前 WAL)
6. 服务恢复
7. 用户通知:degraded → restored
8. 总 RTO: 1.5 小时(< 2h 目标)
```

### 8.2 案例:Ransomware

```
1. 检测异常加密活动
2. 立即隔离受影响系统
3. 切换到只读备份(异地)
4. 用 24h 前 backup 恢复
5. 验证无恶意代码
6. 加强安全(2FA / 最小权限)
7. 总 RPO: 24h(可接受)
```

---

## 九、与其他组件集成

| 组件 | 集成 |
|------|------|
| Backup Engine | 多区域备份 |
| Recovery | 检查点恢复 |
| Reliability | 自动 failover |
| Safety | 灾难时紧急停止 |

---

## 十、反思

**反思 1**:备份成本
- 多区域 + 高频 = 贵
- v7 用 lifecycle policy

**反思 2**:RPO/RTO 平衡
- 越小越贵
- v7 按业务分级

**反思 3**:演练重要性
- 不演练 = 灾时慌乱
- v7 定期 drill

**反思 4**:人为错误
- 大多数灾难有人为因素
- v7 用 runbook + checklist

---

> **下一篇**:[114_CHAOS_ENGINEERING.md](./114_CHAOS_ENGINEERING.md) — Chaos Engineering