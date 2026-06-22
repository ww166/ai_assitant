# 10 · 人工干预机制设计

> **本文目的**: 设计完整的**人工干预机制**, 让用户可以随时**添加、
> 减少、修正**信息、数据、策略、参数、订单等所有内容。这是系统
> "灵活性、可控性、应急性"的核心保证。

---

## 一、设计原则

### 1.1 干预层级

按时间敏感度分三层:

| 层级 | 时间要求 | 接入方式 | 例子 |
|------|---------|----------|------|
| **紧急** | < 5 秒 | CLI / Telegram / 短信 | 紧急停机, 紧急撤单 |
| **快速** | < 1 分钟 | Web UI / Telegram | 暂停策略, 修改参数 |
| **常规** | < 1 小时 | Web UI / 配置文件 | 添加股票, 修改策略, 添加新数据源 |

### 1.2 接入方式

| 接入 | 适合 |
|------|------|
| **CLI 命令** | 紧急, 自动化, 服务器本地 |
| **Telegram Bot** | 移动, 紧急, 通知 + 操作 |
| **Web UI** | 可视化, 多账户, 复杂操作 |
| **配置文件** | 大规模, 部署, 版本管理 |
| **API** | 系统集成, 第三方工具 |
| **环境变量** | 密钥, 部署差异 |

### 1.3 安全设计

- **认证**: 所有操作需要认证 (密码/2FA/API key)
- **授权**: 角色化 (admin/trader/viewer)
- **审计**: 所有操作有日志
- **撤销**: 重要操作有撤销窗口
- **二次确认**: 关键操作需要二次确认
- **白名单**: 紧急操作只有授权人可以执行

---

## 二、紧急操作 (CLI)

### 2.1 设计

CLI 必须**永远可用**, 即使 dashboard / web 失败, 即使 Telegram 断网。

```bash
quant emergency stop              # 立即停机
quant emergency pause             # 暂停所有交易
quant emergency resume            # 恢复
quant emergency cancel-all        # 撤销所有未成交订单
quant emergency flatten           # 清仓所有持仓
quant emergency flatten --symbol 600000.SH  # 清仓指定股票
quant emergency blacklist add X.SH  # 加入黑名单 (永不再交易)
quant emergency blacklist remove X.SH
quant emergency list-blacklist
```

### 2.2 实现

```python
class EmergencyCommands:
    def __init__(self, system):
        self.system = system

    def stop(self):
        """立即停止整个系统."""
        self.system.halt()  # 停止所有异步任务
        self.system.kill_switch.engage(
            KillReason.MANUAL, "User emergency stop"
        )
        logger.critical("EMERGENCY STOP by user")
        return "System stopped"

    def pause(self):
        """暂停所有新订单, 但保持当前持仓."""
        self.system.pause_new_orders()
        return "New orders paused"

    def cancel_all(self):
        """撤销所有未成交订单."""
        n = self.broker.cancel_all_open()
        return f"{n} orders cancelled"

    def flatten(self, symbol=None):
        """清仓 (按市价单)."""
        positions = self.portfolio.positions
        if symbol:
            pos = positions.get(symbol)
            if not pos or pos.quantity == 0:
                return f"No position in {symbol}"
            orders = [self.make_market_close_order(symbol, pos.quantity)]
        else:
            orders = [
                self.make_market_close_order(s, p.quantity)
                for s, p in positions.items() if p.quantity != 0
            ]
        results = self.broker.submit_batch(orders)
        return f"{len(results)} close orders submitted"
```

### 2.3 安全: 二次确认

```python
def confirm_action(action, params):
    """对于重要操作, 需要二次确认."""
    if action in ["flatten", "stop"]:
        if not params.get("confirmed"):
            return f"Action '{action}' requires confirmation: " \
                   f"--confirmed {action} {params}"
    return execute(action, params)
```

### 2.4 审计

```python
def audit(action, params, result, user):
    AuditLog.objects.create(
        timestamp=datetime.now(),
        user=user,
        action=action,
        params=params,
        result=result,
    )
```

---

## 三、配置热更新

### 3.1 文件监听

```python
class ConfigWatcher:
    """监听配置文件变化, 热更新配置."""
    def __init__(self, config_path, on_change):
        self.path = Path(config_path)
        self.on_change = on_change
        self.last_mtime = 0
        self._start()

    def _start(self):
        # 使用 watchdog 或简单的 polling
        def watch():
            while True:
                mtime = self.path.stat().st_mtime
                if mtime != self.last_mtime:
                    self.last_mtime = mtime
                    self.on_change(self.path)
                time.sleep(5)
        threading.Thread(target=watch, daemon=True).start()
```

### 3.2 应用配置

```python
class ReloadableConfig:
    def __init__(self):
        self.config = self.load()

    def reload(self):
        new = self.load()
        diff = self.diff(self.config, new)
        self.apply_diff(diff)
        self.config = new
        logger.info(f"Config reloaded: {diff}")

    def apply_diff(self, diff):
        # 应用变更
        for key, value in diff.items():
            if key in self.STRATEGY_PARAMS:
                self.strategy.update_param(key, value)
            elif key in self.RISK_PARAMS:
                self.risk_engine.update_param(key, value)
            # ...
```

### 3.3 用例

- 调整某策略的 `max_position_pct` → 立即生效
- 修改风险参数 → 立即生效
- 调整 universe → 下个周期生效
- 修改数据源 → 切换

---

## 四、策略热更新

### 4.1 策略代码热更新

**挑战**: 策略代码修改后, 如何不重启系统应用新代码?

**方案 A: 完整重启 (简单可靠)**
- 修改策略代码
- 触发 "reload" 命令
- 系统自动重启, 加载新策略
- 缺点: 中断 (秒级)

**方案 B: 进程内动态加载 (高级)**
- 策略以模块形式存在
- `importlib.reload()` 热更新
- 新建策略实例, 旧策略实例退役
- 缺点: 复杂, 有状态/无状态问题

**方案 C: 外部策略服务 (生产)**
- 策略单独进程 (gRPC / HTTP)
- 系统调用策略
- 策略更新 = 单独重启
- 缺点: 复杂, 但灵活

**我们选 A**: 简单可靠, 适合 Year 1-2

```bash
quant strategy reload --name trend_following
# 触发: 重新加载 strategy 目录, 验证, 重启
```

### 4.2 参数热更新

**比代码热更新简单**:

```bash
quant strategy set --name trend_following --param fast=15 --param slow=50
# 立即应用 (不重启)
```

---

## 五、动态数据修改

### 5.1 手动添加数据

```bash
# 手动标记某只股票为 ST (即使交易所没改)
quant data mark-suspended --symbol 600000.SH --date 2024-12-01

# 手动调整某只股票的价格 (用于历史回测修正)
quant data override-price --symbol 600000.SH --date 2024-12-01 --price 10.5

# 手动添加事件
quant data add-event --symbol 600000.SH --date 2024-12-01 --type earnings --value 1.5
```

### 5.2 数据修正

```python
class DataCorrections:
    def add_correction(self, symbol, date, field, new_value, reason):
        """添加数据修正记录."""
        correction = Correction(
            symbol=symbol, date=date, field=field,
            new_value=new_value, reason=reason,
            timestamp=datetime.now(), user=current_user,
        )
        db.save(correction)
        # 重新计算依赖的指标
        self.invalidate_cache(symbol, date)
```

### 5.3 黑名单管理

```bash
# 加入黑名单 (永不再交易)
quant blacklist add 600000.SH --reason "财务造假"

# 临时黑名单 (时间窗口)
quant blacklist add 600000.SH --until 2025-06-30

# 查看黑名单
quant blacklist list
```

---

## 六、Telegram Bot (远程紧急控制)

### 6.1 设计

**功能**:
- /status - 当前 PnL, 持仓, 风险
- /positions - 详细持仓
- /orders - 当前订单
- /pause - 暂停
- /resume - 恢复
- /cancel all - 撤销所有
- /flatten - 清仓
- /emergency - 紧急停机
- /blacklist add X.SH
- /alert - 配置告警

**安全**:
- 用户 ID 白名单
- 操作有 2FA (PIN 码)
- 审计日志
- 速率限制

### 6.2 实现

```python
class TelegramBot:
    def __init__(self, token, allowed_users, system):
        self.bot = Bot(token)
        self.allowed = allowed_users
        self.system = system

    async def handle(self, update):
        user_id = update.effective_user.id
        if user_id not in self.allowed:
            await update.message.reply_text("Unauthorized")
            return
        cmd = update.message.text
        if cmd == "/status":
            await self.send_status(update)
        elif cmd == "/emergency":
            self.system.emergency_stop()
            await update.message.reply_text("STOPPED")
        # ...
```

---

## 七、Web UI (可视化操作)

### 7.1 扩展现有 dashboard

在已有 dashboard 基础上扩展:

```
新增页面:
- /admin/strategies  (策略管理)
- /admin/blacklist  (黑名单)
- /admin/data       (数据管理)
- /admin/manual     (人工干预)
- /admin/audit      (审计日志)
- /admin/alerts     (告警配置)
```

### 7.2 关键操作界面

**人工下单**:
- 输入: 代码, 方向, 数量, 价格
- 风控检查 (再次)
- 二次确认
- 提交

**修改持仓**:
- 现有持仓列表
- 一键清仓 (单只 / 全部)
- 修改止损 (使用条件单)

**管理策略**:
- 启用/暂停/停止
- 修改参数
- 重新加载

---

## 八、API 接入

### 8.1 REST API

```python
# 紧急操作
POST /api/emergency/stop
POST /api/emergency/pause
POST /api/emergency/resume
POST /api/emergency/cancel-all
POST /api/emergency/flatten
POST /api/emergency/blacklist/add
POST /api/emergency/blacklist/remove

# 策略管理
POST /api/strategies/{name}/pause
POST /api/strategies/{name}/resume
PUT  /api/strategies/{name}/params
POST /api/strategies/{name}/reload

# 数据管理
POST /api/data/blacklist
POST /api/data/override
POST /api/data/event
```

### 8.2 WebSocket 推送

```python
# 实时推送
WS /ws/events
- 订单回报
- 成交回报
- 风险告警
- 状态变化
```

---

## 九、审计与回滚

### 9.1 审计日志

```python
class AuditLog(BaseModel):
    timestamp: datetime
    user: str  # "cli", "telegram", "web", "api"
    user_id: str
    action: str
    params: dict
    before: dict
    after: dict
    result: str
    error: str
```

### 9.2 回滚

```python
class RollbackManager:
    def snapshot(self, name):
        """记录当前状态."""
        state = self.system.export_state()
        db.save(Snapshot(name=name, state=state, timestamp=now()))

    def rollback(self, snapshot_name):
        """回滚到指定快照."""
        snap = db.get(Snapshot, snapshot_name)
        self.system.import_state(snap.state)
        logger.warning(f"Rolled back to {snapshot_name}")
```

### 9.3 操作历史

```bash
quant audit list                # 显示最近 100 条
quant audit list --action flatten  # 按操作类型过滤
quant audit rollback <snap_id>  # 回滚
```

---

## 十、配置中心

### 10.1 集中配置

```yaml
# config/overrides.yaml
emergency:
  allowed_users: ["user1", "user2"]
  require_pin: true
  auto_pause_threshold: 0.05  # 5% daily loss

telegram:
  enabled: true
  token: ${TELEGRAM_BOT_TOKEN}
  allowed_chat_ids: [123456789]

blacklist:
  - symbol: 600000.SH
    reason: 财务造假
    added_at: 2024-12-01
    expires: null  # 永不过期
```

### 10.2 分级配置

| 文件 | 内容 | 加载频率 |
|------|------|----------|
| `config/default.yaml` | 默认值 | 启动 |
| `config/{env}.yaml` | 环境覆盖 | 启动 |
| `config/overrides.yaml` | 运行时覆盖 | 热更新 |
| 环境变量 | 密钥/部署 | 启动 |
| DB | 黑名单/事件/参数 | 实时 |

---

## 十一、剧本 (Playbooks)

### 11.1 紧急停机剧本

```
触发: 用户意识到重大风险
1. CLI: `quant emergency stop`
2. 系统立即:
   - 停止所有新订单
   - 撤掉所有未成交订单
   - 持仓保留 (不主动清)
3. 通知:
   - Telegram
   - Email
4. 用户 review 后:
   - 清仓 / 持有 / 恢复
```

### 11.2 单只股票紧急处理

```
触发: 持仓股票出黑天鹅
1. 收到告警 (财报造假/退市/重大违规)
2. CLI: `quant emergency flatten --symbol X.SH`
3. 系统按市价清仓
4. 通知
5. 复盘
```

### 11.3 策略问题处理

```
触发: 策略出现异常行为
1. 监控告警 (回撤超阈值/异常交易)
2. 自动暂停该策略
3. 通知
4. 用户 review:
   - 重启 / 修改参数 / 停止
```

### 11.4 数据问题处理

```
触发: 数据源失效/数据异常
1. 监控告警
2. 自动切换备用源
3. 如果全部失败, 暂停自动交易
4. 用户 review
```

---

## 十二、关键设计

### 12.1 可用性 SLA

| 功能 | SLA |
|------|-----|
| 紧急 CLI | 99.99% (本地) |
| Telegram Bot | 99.9% |
| Web UI | 99.5% |
| 配置文件热更新 | 99.5% |
| API | 99.5% |

### 12.2 响应时间 SLA

| 操作 | 时间 |
|------|------|
| CLI stop | < 100ms |
| Telegram stop | < 1s |
| Web UI 操作 | < 1s |
| 配置热更新 | < 5s |
| 策略热更新 | < 30s |
| 数据修改 | < 5s |

### 12.3 测试

- 每个紧急命令都有集成测试
- 每个剧本都有演练
- 灾备演练每年 1+ 次

---

## 十三、关键反思

1. **人必须能控制机器** - 这不是技术问题, 是生存问题
2. **紧急操作必须极简** - 越简单越可靠
3. **多渠道接入** - 任何一个失效不影响其他
4. **审计是基础** - 没有审计就没有信任
5. **回滚是保险** - 错误必须能撤销
6. **剧本是经验** - 把应急流程文档化
7. **演练验证** - 真的发生时要管用
8. **持续改进** - 每次应急后复盘改进
9. **权限分级** - 不同人不同权限
10. **永不骄傲** - 自动化 ≠ 无人化

**结论**: 人工干预不是"自动化失败时的备胎", 而是系统的**核心组件**。
没有完善的人工干预机制, 系统就不可能安全地实盘运行。

