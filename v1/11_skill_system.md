# 11 · 技能体系（Skill System）

> 可复用、可组合、可学习的复合能力单元。

---

## 一、设计动机

### 1.1 工具 vs 技能

**关键区分**：

| 维度 | 工具（Tool） | 技能（Skill） |
|------|-------------|---------------|
| 粒度 | 原子能力 | 复合能力 |
| 抽象层级 | 低（具体功能） | 高（任务模式） |
| 组合性 | 弱 | 强 |
| 可复用性 | 强 | 强 |
| 学习曲线 | 缓 | 陡 |
| 触发方式 | 显式调用 | 模式匹配触发 |
| 典型例子 | 搜索、读文件 | "做竞品分析" |

**关键洞察**：工具是"做什么"，技能是"怎么做"。

### 1.2 为什么需要技能体系

**根本原因**：
1. **能力复用**：常见任务模式应可复用
2. **抽象层级**：用户/智能体应在合适抽象层级思考
3. **经验沉淀**：成功经验应固化为技能
4. **组合编排**：技能可组合成更复杂能力
5. **认知卸载**：常用流程不需要每次重新规划

### 1.3 设计目标

- **可发现**：技能易发现
- **可评估**：技能能力可评估
- **可复用**：技能易复用
- **可组合**：技能可灵活组合
- **可学习**：技能可从经验学习

---

## 二、技能分类

### 2.1 按领域分类

**A. 工程技能**
- 代码审查
- 单元测试编写
- API设计
- 数据库设计
- 系统重构

**B. 研究技能**
- 文献检索
- 信息综合
- 趋势分析
- 数据分析
- 报告写作

**C. 创作技能**
- 文章撰写
- 文案策划
- 设计构思
- 创意生成
- 内容编辑

**D. 运营技能**
- 数据监控
- 报告生成
- 异常处理
- 客户支持

**E. 通用技能**
- 问题分析
- 方案设计
- 文档撰写
- 演示制作

### 2.2 按抽象层级分类

**L1 · 元技能（Meta Skills）**
- 跨域通用
- 例：分析问题、生成方案、批判性思考

**L2 · 域技能（Domain Skills）**
- 特定领域
- 例：写代码、做研究、做设计

**L3 · 任务技能（Task Skills）**
- 具体任务
- 例：写Python函数、生成图表、做SQL查询

**L4 · 微技能（Micro Skills）**
- 极具体步骤
- 例：格式化输出、参数校验

### 2.3 按成熟度分类

**A. 标准技能（Standard）**
- 成熟稳定
- 大量验证
- 信任度高

**B. 实验技能（Experimental）**
- 较新
- 验证不充分
- 信任度中

**C. 草稿技能（Draft）**
- 初步设想
- 未充分验证
- 信任度低

---

## 三、技能模型

### 3.1 技能定义

```typescript
interface Skill {
  // 标识
  id: string;
  name: string;
  version: string;
  
  // 描述
  description: string;
  category: SkillCategory;
  layer: SkillLayer;
  tags: string[];
  
  // 触发
  triggerPatterns: TriggerPattern[];
  applicableScenarios: Scenario[];
  
  // 步骤
  steps: SkillStep[];
  
  // 输入输出
  inputs: SkillInput[];
  outputs: SkillOutput[];
  
  // 工具
  requiredTools: string[];
  optionalTools: string[];
  
  // 依赖
  requiredSkills: string[];
  optionalSkills: string[];
  
  // 约束
  preconditions: Condition[];
  postconditions: Condition[];
  constraints: Constraint[];
  
  // 质量
  evaluations: SkillEvaluation[];
  usageHistory: UsageRecord[];
  
  // 可组合
  composability: ComposabilityRules;
  
  // 来源
  source: SkillSource;
  author: string;
  license: string;
  
  // 状态
  maturity: SkillMaturity;
  status: SkillStatus;
  createdAt: Date;
  updatedAt: Date;
}
```

### 3.2 技能步骤

```typescript
interface SkillStep {
  id: string;
  sequence: number;
  type: 'tool' | 'sub_skill' | 'reasoning' | 'decision' | 'input' | 'output';
  description: string;
  
  // 内容
  toolId?: string;
  skillId?: string;          // 子技能
  prompt?: string;           // 推理步骤
  decisionConfig?: DecisionConfig;
  
  // 参数绑定
  inputBindings: InputBinding[];
  outputBindings: OutputBinding[];
  
  // 控制
  optional: boolean;
  conditional?: Condition;
  onError?: ErrorStrategy;
}
```

### 3.3 触发模式

```typescript
interface TriggerPattern {
  type: 'keyword' | 'intent' | 'context' | 'embedding';
  pattern: string;
  weight: number;
  conditions?: Condition[];
}
```

**触发方式**：
- **关键词**：用户输入含关键词
- **意图**：意图匹配
- **上下文**：上下文匹配
- **嵌入**：语义相似度匹配

---

## 四、技能的生命周期

### 4.1 技能创建

**A. 手工创建**
- 开发者/用户定义
- 明确步骤

**B. 从经验学习**
- 从执行经验中提取
- 自动识别模式

**C. 智能体生成**
- 智能体根据需求生成
- 自动测试

**D. 模板派生**
- 从模板派生
- 实例化

### 4.2 技能验证

**A. 单元验证**
- 每个步骤单独验证
- 工具调用正确

**B. 集成验证**
- 整体流程验证
- 步骤间衔接

**C. 真实场景验证**
- 真实任务验证
- 端到端测试

**D. 边缘情况验证**
- 异常输入
- 资源不足
- 部分失败

### 4.3 技能发布

**成熟度判定**：
- 通过完整验证
- 多场景测试
- 文档齐全

**发布流程**：
1. 内部测试
2. Beta测试
3. 正式发布
4. 持续监控

### 4.4 技能更新

- 错误修复
- 性能优化
- 新能力添加
- 兼容性更新

### 4.5 技能废弃

- 不再适用
- 已有更好替代
- 安全问题
- 维护成本过高

---

## 五、技能的发现

### 5.1 发现机制

**A. 关键词搜索**
- 用户输入关键词
- 匹配技能标签/描述

**B. 语义搜索**
- 意图向量化
- 相似技能检索

**C. 场景匹配**
- 任务场景分析
- 匹配适用技能

**D. 推荐系统**
- 基于历史
- 基于用户偏好
- 基于协同过滤

### 5.2 技能库

```typescript
interface SkillLibrary {
  skills: Skill[];
  categories: Category[];
  search: SearchAPI;
  recommendations: RecommendationAPI;
  ratings: Rating[];
}
```

### 5.3 智能推荐

**上下文感知推荐**：
- 当前任务
- 当前状态
- 用户偏好
- 历史使用

**协同推荐**：
- 相似用户用什么
- 相似任务用什么

---

## 六、技能的评估

### 6.1 评估维度

**A. 完成度**
- 能否完成预期任务
- 输出是否符合规格

**B. 质量**
- 输出质量如何
- 错误率
- 用户满意度

**C. 效率**
- 执行时间
- 资源消耗
- 步骤数

**D. 鲁棒性**
- 异常处理
- 边缘情况
- 失败恢复

**E. 通用性**
- 适用场景广度
- 参数灵活性
- 上下文适应

### 6.2 评估方法

**A. 离线评估**
- 标准测试集
- 对比基线

**B. 在线评估**
- 真实使用统计
- A/B测试

**C. 用户评估**
- 用户评分
- 用户反馈

**D. 同行评估**
- 其他智能体评估
- 专家评审

### 6.3 评估记录

```typescript
interface SkillEvaluation {
  skillId: string;
  evaluator: string;
  timestamp: Date;
  
  // 评分
  completion: number;          // 0-10
  quality: number;
  efficiency: number;
  robustness: number;
  generality: number;
  
  // 综合
  overallScore: number;
  
  // 评语
  comments: string;
  
  // 改进建议
  improvements: string[];
}
```

---

## 七、技能的使用

### 7.1 使用决策

**何时使用技能**：
- 任务匹配技能
- 技能能力满足需求
- 技能可信

**选择哪个技能**：
- 能力匹配度
- 历史表现
- 成本
- 可信度

### 7.2 调用流程

```
技能调用请求
   │
   ▼
┌─────────────────┐
│ 1. 前置检查      │  前置条件满足？
└────────┬────────┘
         ▼
┌─────────────────┐
│ 2. 输入准备      │  准备输入
└────────┬────────┘
         ▼
┌─────────────────┐
│ 3. 步骤执行      │  按步骤执行
└────────┬────────┘
         ▼
┌─────────────────┐
│ 4. 异常处理      │  失败处理
└────────┬────────┘
         ▼
┌─────────────────┐
│ 5. 后置验证      │  验证后置条件
└────────┬────────┘
         ▼
┌─────────────────┐
│ 6. 输出整理      │  整理输出
└────────┬────────┘
         ▼
返回结果
```

### 7.3 自适应执行

技能执行不应是死板流程，应能适应：
- 动态调整步骤
- 跳过可选步骤
- 处理意外情况
- 优化执行路径

---

## 八、技能的组合

### 8.1 组合模式

**A. 顺序组合**
```
Skill A → Skill B → Skill C
```

**B. 并行组合**
```
       ┌─→ Skill A
Input ─┼─→ Skill B
       └─→ Skill C
```

**C. 嵌套组合**
```
Skill A 包含 Skill B 和 Skill C
```

**D. 条件组合**
```
        ┌─→ Skill A
Input ──┤
        └─→ Skill B (if 条件)
```

**E. 循环组合**
```
Skill → 检查 → Skill → ...
```

### 8.2 可组合性规则

```typescript
interface ComposabilityRules {
  // 兼容性
  compatibleWith: string[];    // 兼容的技能
  incompatibleWith: string[];  // 不兼容的技能
  
  // 组合模式
  modes: ('sequential' | 'parallel' | 'nested' | 'conditional' | 'iterative')[];
  
  // 接口约束
  inputCompatibility: CompatibilityRule[];
  outputCompatibility: CompatibilityRule[];
  
  // 顺序约束
  orderConstraints?: OrderConstraint[];
}
```

### 8.3 组合的设计模式

**A. 流水线（Pipeline）**
- 串行技能
- 数据沿管道流

**B. 分支-合并（Fork-Join）**
- 并行技能
- 结果合并

**C. 黑板（Blackboard）**
- 共享状态
- 多技能协作

**D. 状态机（State Machine）**
- 技能作为状态
- 状态转换

---

## 九、技能的学习

### 9.1 从经验学习

**学习流程**：
```
多次执行
   │
   ▼
┌─────────────────┐
│ 1. 模式识别      │  识别成功模式
└────────┬────────┘
         ▼
┌─────────────────┐
│ 2. 步骤抽象      │  抽象为技能
└────────┬────────┘
         ▼
┌─────────────────┐
│ 3. 参数化        │  参数化变量
└────────┬────────┘
         ▼
┌─────────────────┐
│ 4. 测试          │  验证技能
└────────┬────────┘
         ▼
┌─────────────────┐
│ 5. 发布          │  发布到技能库
└────────┬────────┘
         ▼
新技能
```

### 9.2 学习类型

**A. 模仿学习**
- 观察人类专家
- 模仿行为

**B. 强化学习**
- 基于反馈
- 优化策略

**C. 演示学习**
- 从示例学习
- 提取模式

**D. 迁移学习**
- 跨任务迁移
- 加速学习

### 9.3 学习的稳定性

**挑战**：
- 学习可能破坏已有能力
- 学习样本可能偏差
- 学习的可解释性

**机制**：
- **A/B测试**：新旧技能对比
- **回滚机制**：效果不好回滚
- **隔离测试**：隔离环境测试
- **渐进部署**：逐步推广

---

## 十、技能与工具的关系

### 10.1 层次关系

```
技能（Skill）
   │
   ├─ 工具调用（Tool Call）
   │
   ├─ 子技能（Sub-Skill）
   │
   ├─ 推理（Reasoning）
   │
   └─ 决策（Decision）
```

### 10.2 协作机制

- 技能调用工具
- 技能包含子技能
- 技能可独立使用
- 工具被技能使用

### 10.3 边界

**何时用工具**：
- 单一原子能力
- 灵活组合
- 细粒度控制

**何时用技能**：
- 复合流程
- 标准任务
- 高复用

---

## 十一、技能的市场化

### 11.1 技能市场

**市场价值**：
- 经验可分享
- 能力可交易
- 集体智慧

**市场功能**：
- 技能发布
- 技能检索
- 技能评价
- 技能授权
- 技能交易

### 11.2 技能质量保证

**A. 来源认证**
- 认证开发者
- 认证机构

**B. 质量评级**
- 自动评估
- 用户评分

**C. 安全审计**
- 安全检查
- 权限审计

### 11.3 商业模式

- 免费技能
- 付费技能
- 订阅技能
- 企业授权

---

## 十二、技能的可观测性

### 12.1 使用统计

- 调用次数
- 成功率
- 平均时长
- 平均成本
- 用户评分

### 12.2 异常监控

- 失败率
- 异常模式
- 性能退化

### 12.3 价值度量

- 时间节省
- 错误减少
- 用户满意度

---

## 十三、技能与提示词的关系

### 13.1 角色分工

**提示词**：
- 定义"如何思考"
- 模板化的输入

**技能**：
- 定义"如何做"
- 流程化的执行

### 13.2 协作方式

- 技能使用提示词
- 提示词指导技能
- 两者可组合

### 13.3 设计哲学

- **提示词**：偏向"思考框架"
- **技能**：偏向"执行流程"

---

## 十四、总结

技能体系是AI助手系统的"专业能力库"，使AI能高效复用经验、灵活组合能力。

**关键特征**：
1. **复合能力**：原子工具的组合
2. **可发现**：智能搜索和推荐
3. **可评估**：多维度评估
4. **可复用**：跨任务复用
5. **可组合**：灵活组合

**核心价值**：
- 提升效率
- 沉淀经验
- 标准化输出
- 降低错误
- 共享集体智慧

---

> 下一篇：[12_prompt_system.md](./12_prompt_system.md) · 提示词体系详细设计
