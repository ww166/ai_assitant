# quant_fund 系统图表 (Mermaid)

> 配合 [ARCHITECTURE.md](ARCHITECTURE.md) 使用. Mermaid 格式, GitHub/VS Code/Notion 都能渲染.

## 1. 5 层架构

```mermaid
flowchart TB
    subgraph L5["L5 入口层"]
        CLI1["python -m quant_fund.orchestrator"]
        CLI2["python -m quant_fund.risk"]
        CLI3["python -m quant_fund.ops.cli"]
        SCRIPT["scripts/*.py (7)"]
        DASH["uvicorn dashboard.app"]
    end
    
    subgraph L4["L4 编排层"]
        DC["DailyCycle"]
        PC["PortfolioConstructor"]
        OT["OrderTranslator"]
        OS["OrchestratorState"]
        SCH["JobScheduler"]
    end
    
    subgraph L3["L3 决策层"]
        RD["RegimeDetector"]
        MS["MacroRegimeScorer"]
        QM["DataQualityMonitor"]
        ST["10 策略"]
        CB["StrategyCombiner"]
        BT["BacktestEngine"]
        WF["WalkForwardOptimizer"]
        MC["MonteCarlo"]
        RK["risk.*"]
    end
    
    subgraph L2["L2 执行层"]
        PB["PaperBroker"]
        TW["TWAPExecutor"]
        CM["ComplianceMonitor"]
        OC["OverrideController"]
        AL["Alerter"]
        HM["HealthMonitor + RecoveryManager"]
        RE["RiskEngine + RiskLimits + KillSwitch"]
    end
    
    subgraph L1["L1 数据层"]
        AK["AkshareDataSource"]
        BS["BaostockDataSource"]
        UM["UniverseManager"]
        TC["TradingCalendar"]
        PS["ParquetStore"]
        CH["5 特色源 (龙虎榜/北向/解禁/业绩/分钟)"]
        MC2["MacroDataSource (14 指标)"]
        T0["T+0 (ETF/可转债/期货)"]
        QF["DataFixer"]
    end
    
    subgraph L0["L0 基础"]
        CORE["core: types/enums/board/exceptions"]
    end
    
    L5 --> L4
    L4 --> L3
    L3 --> L2
    L2 --> L1
    L1 --> L0
```

## 2. 实盘 daily 数据流

```mermaid
flowchart LR
    A[akshare/baostock] --> B[AkshareDataSource]
    B --> C[DataQualityMonitor]
    C --> D[RegimeDetector]
    C --> E[MacroRegimeScorer]
    D --> F[10 Strategy.on_bars]
    E --> F
    F --> G[StrategyCombiner.combine]
    G --> H[PortfolioConstructor.construct]
    H --> I[OrderTranslator.translate]
    I --> J[PaperBroker.submit]
    J --> K[Portfolio.apply_fill]
    K --> L[OrchestratorState.save]
    L --> M[logs/orchestrator_state.json]
```

## 3. BacktestEngine.run() 决策点

```mermaid
flowchart TD
    START[run: strategy + bars] --> A1[构造 bars_by_symbol]
    A1 --> A2[推断停牌]
    A2 --> A3[初始 Portfolio + Broker + RiskEngine]
    A3 --> LOOP{每个 dt}
    
    LOOP -->|kill_switch engaged| BREAK[break]
    LOOP -->|warmup 不够| NEXT[下一个 dt]
    LOOP -->|signal 生成| T1[strategy.on_bars]
    T1 --> T2[close_on_no_signal?]
    T2 --> T3[_target_to_order]
    T3 --> T4[_pending_orders.append]
    T4 --> NEXT_BAR[下个 bar: _process_pending_order]
    NEXT_BAR --> P1{suspension?}
    P1 -->|yes| SKIP1[rejection + return None]
    P1 -->|no| P2{T+1 sell?}
    P2 -->|yes| SKIP2[t1_blocks++]
    P2 -->|no| P3{涨跌停?}
    P3 -->|yes| SKIP3[limit_lock_skips++]
    P3 -->|no| P4[fill_price + slippage]
    P4 --> P5{RiskEngine.check}
    P5 -->|reject| SKIP4[rejections risk++]
    P5 -->|accept| P6[佣金 + 印花税]
    P6 --> P7[portfolio.apply_fill]
    P7 --> NEXT
    
    NEXT --> LOOP
    BREAK --> END[equity_series + compute_all]
    END --> RESULT[BacktestResult]
```

## 4. DailyCycle.run() 完整流程

```mermaid
flowchart TD
    R[run: asof, strategies, override] --> S1[Step 1: Override 检查]
    S1 -->|kill engaged| SKIP1[skipped, return]
    S1 -->|paused| SKIP2[skipped, return]
    S1 --> S2[Step 2-3: 数据加载]
    S2 -->|universe 失败| FB[fallback 50 大盘股]
    S2 --> S3[Step 4: 质量检查]
    S3 --> S4[Step 5-6: Regime 检测]
    S4 --> S5[Step 7-8: 策略 + Combiner]
    S5 --> S6[Step 9: 合规去重]
    S6 --> S7[Step 10: 目标组合]
    S7 -->|placeholder total_equity| WARN["⚠ 缺陷 #1: 硬编码 100万"]
    WARN --> S8[Step 11: 订单生成]
    S8 --> S9[Step 12: 提交 PaperBroker]
    S9 -->|临时构造| WARN2["⚠ 缺陷 #4: 无 portfolio 注入"]
    WARN2 --> S10[Step 13: 状态持久化]
    S10 --> RES[DailyCycleResult ok=True]
```

## 5. 风险检查链路 (RiskLimits.check_order)

```mermaid
flowchart TD
    C[check_order] --> C1[max_order_value_cny]
    C1 -->|notional=0| EST["⚠ 缺陷 #5: market order bypass"]
    EST --> C2[max_position_pct]
    C2 --> C3[max_total_leverage]
    C3 --> C4[max_drawdown_pct]
    C4 --> C5[max_daily_loss_pct]
    C5 --> OUT[list RiskCheckResult]
```

## 6. OverrideController 状态机

```mermaid
stateDiagram-v2
    [*] --> Active
    Active --> Paused: pause()
    Paused --> Active: resume()
    Active --> KillEngaged: stop()
    KillEngaged --> Active: kill_switch_disengage()
    
    state Active {
        [*] --> Normal
    }
    state KillEngaged {
        [*] --> Engaged
    }
```

## 7. 模块依赖图 (核心部分)

```mermaid
flowchart LR
    subgraph Data
        AK[AkshareDataSource]
        BS[BaostockDataSource]
        CAL[TradingCalendar]
    end
    
    subgraph Decision
        STR[Strategy]
        CB[StrategyCombiner]
        RD[RegimeDetector]
        BT[BacktestEngine]
    end
    
    subgraph Execution
        PB[PaperBroker]
        RE[RiskEngine]
        KS[KillSwitch]
    end
    
    subgraph Orchestrator
        DC[DailyCycle]
        PC[PortfolioConstructor]
        OT[OrderTranslator]
    end
    
    AK --> STR
    AK --> DC
    BS --> STR
    CAL --> BT
    STR --> CB
    RD --> CB
    CB --> DC
    DC --> PC
    PC --> OT
    OT --> PB
    PB --> RE
    RE --> KS
```

## 8. HTTP API 拓扑

```mermaid
flowchart TB
    subgraph Dashboard
        ROOT[GET / HTML]
        SUM[GET /api/summary]
        POS[GET /api/positions]
        EQ[GET /api/equity]
        FIL[GET /api/fills]
        ALR[GET /api/alerts]
    end
    
    subgraph OrchestratorAPI
        OST[GET /api/orchestrator/status]
        OSTR[GET /api/orchestrator/strategies]
        OHIS[GET /api/orchestrator/history]
        ORUN[POST /api/orchestrator/run]
    end
    
    subgraph OverrideAPI
        OSTAT[GET /api/override/status]
        OSTO[POST /api/override/stop]
        OPUS[POST /api/override/pause]
        ORES[POST /api/override/resume]
        OBL[GET/POST/DELETE /api/override/blacklist]
    end
    
    subgraph HealthAPI
        HOV[GET /api/health/overall]
        HALL[GET /api/health/all]
        HAL[GET /api/health/alerts]
        H1[GET /api/health/state_file]
    end
    
    subgraph RecoveryAPI
        RS[GET /api/recovery/status]
        RR[POST /api/recovery/run/name]
        RA[POST /api/recovery/run_all]
    end
    
    Dashboard --> AppState
    OrchestratorAPI --> OrchestratorState
    OverrideAPI --> OverrideController
    HealthAPI --> HealthMonitor
    RecoveryAPI --> RecoveryManager
```

## 9. 持久化数据流

```mermaid
flowchart LR
    subgraph Run-time
        DC[DailyCycle]
        OC[OverrideController]
        HM[HealthMonitor]
        RM[RecoveryManager]
    end
    
    subgraph Persist
        OS[logs/orchestrator_state.json]
        KS[logs/kill_switch.json]
        BL[logs/blacklist.json]
        OS2[logs/override_state.json]
        AL[logs/audit.log]
        ALR[logs/alerts.log]
    end
    
    DC -->|save| OS
    OC -->|save| KS
    OC -->|save| BL
    OC -->|save state| OS2
    OC -->|audit| AL
    HM -->|alert| ALR
```

## 10. 数据流 - 端到端 (含所有阶段)

```mermaid
flowchart LR
    subgraph Sources
        S1[akshare A 股]
        S2[akshare 特色]
        S3[akshare 宏观]
    end
    
    subgraph Layer1
        L1A[AkshareDataSource]
        L1B[China-Specific Sources]
        L1C[MacroDataSource]
    end
    
    subgraph Layer3
        L3A[RegimeDetector]
        L3B[MacroRegimeScorer]
        L3C[5 教科书 + 5 A股 策略]
        L3D[StrategyCombiner]
    end
    
    subgraph Layer4
        L4A[PortfolioConstructor]
        L4B[OrderTranslator]
    end
    
    subgraph Layer2
        L2A[PaperBroker]
        L2B[RiskEngine]
        L2C[KillSwitch]
    end
    
    S1 --> L1A
    S2 --> L1B
    S3 --> L1C
    L1A --> L3C
    L1B --> L3C
    L1A --> L3A
    L1C --> L3B
    L3A --> L3D
    L3B --> L3D
    L3C --> L3D
    L3D --> L4A
    L4A --> L4B
    L4B --> L2A
    L2A --> L2B
    L2B --> L2C
```

