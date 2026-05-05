# StudyHelp Agent - 快速参考

## 项目结构概览

```
studyhelp_agent/
├── src/
│   ├── agents/              # 智能体模块
│   │   ├── system_coordinator.py  # 系统协调Agent (已完善) ⭐
│   │   ├── job_parser.py         # 作业解析Agent
│   │   ├── evaluator.py          # 评价分析Agent (已完善)
│   │   ├── feedback_generator.py # 反馈生成Agent (已完善)
│   │   ├── plugin_manager.py     # 学科插件管理Agent (已完善)
│   │   └── base.py             # Agent基类
│   ├── core/                # 核心模块
│   │   ├── workflow.py     # LangGraph工作流 (已完善) ⭐
│   │   ├── state.py       # 状态管理
│   │   └── ...
│   ├── models/              # 数据模型
│   ├── plugins/            # 学科插件
│   └── services/            # 服务模块
├── tests/                   # 测试用例
│   ├── test_coordinator.py # 系统协调测试 (新增) ⭐
│   └── ...
└── ...
```

## 五大核心Agent

| Agent | 职责 | 状态 |
|-------|------|------|
| **SystemCoordinator** ⭐ | 任务分配、状态管理、流程控制 | 已完善 |
| JobParser | 作业解析（OCR、公式识别） | 待完善 |
| **Evaluator** ⭐ | 评价分析、多维度评分 | 已完善 |
| **FeedbackGenerator** ⭐ | 个性化反馈、多模态支持 | 已完善 |
| **PluginManager** ⭐ | 插件管理、版本控制 | 已完善 |

## 核心文件说明

### 1. 系统协调Agent (`src/agents/system_coordinator.py`)

**ProcessingStage** - 处理阶段枚举：
- INITIALIZING, PARSING, EVALUATING, FEEDBACK_GENERATING, COMPLETING
- COMPLETED, FAILED, PENDING_REVIEW

**SystemEvent** - 系统事件枚举：
- JOB_SUBMITTED, PARSING_STARTED/COMPLETED
- EVALUATION_STARTED/COMPLETED, FEEDBACK_STARTED/COMPLETED
- JOB_COMPLETED, ERROR_OCCURRED, REVIEW_REQUESTED

**RetryStrategy** - 重试策略：
- 指数退避算法
- 最大重试次数控制

**SystemHealth** - 健康监控：
- Agent状态追踪
- 插件状态追踪
- 整体健康度评估

### 2. 工作流 (`src/core/workflow.py`)

**JobProcessingWorkflow** - LangGraph 1.0 工作流：
- 7个节点：coordinator, plugin_manager, job_parser, evaluator, feedback_generator, error_handler, completion_handler
- 条件边实现智能路由
- 自动重试机制

## 快速测试

### 运行测试

```bash
# 运行系统协调测试
pytest tests/test_coordinator.py -v

# 运行插件测试
pytest tests/test_plugins.py -v

# 运行反馈测试
pytest tests/test_feedback.py -v

# 运行所有测试
pytest tests/ -v
```

### 代码示例

```python
import asyncio
from src.core.workflow import job_workflow
from src.agents.system_coordinator import system_coordinator

async def main():
    # 方式1：使用workflow简化处理
    result = await job_workflow.process_job_simple(
        student_id="S001",
        subject="数学",
        file_path="homework.png",
        file_type="png",
        grade="初一"
    )
    print(f"结果: {result['status']}")

    # 方式2：直接使用协调器
    state = await system_coordinator.initialize_job(
        student_id="S001",
        subject="语文",
        file_path="essay.pdf",
        file_type="pdf",
        grade="初二"
    )

    # 获取健康状态
    health = system_coordinator.get_health_status()
    print(f"系统健康: {health['overall']}")

asyncio.run(main())
```

## 实现的功能对照

| TRACE 要求 | 实现状态 |
|------------|----------|
| LangGraph 1.0图结构 | ✅ 完整实现 |
| 任务分配（<2秒响应） | ✅ 完整实现 |
| 状态管理与共享 | ✅ 完整实现 |
| 异常处理与重试 | ✅ 指数退避重试 |
| 备用方案切换 | ✅ 备用引擎机制 |
| 实时监控与日志 | ✅ 健康状态追踪 |
| 人工介入支持 | ✅ PENDING_REVIEW状态 |
| 状态持久化 | ✅ Redis缓存 |

## 工作流状态机

```
PENDING → PARSING → PARSED → EVALUATING → EVALUATED → FEEDBACK_GENERATING → COMPLETED
   │          │                                        │
   └──────────┴────────── FAILED ←─────────────────────┘
                             │
                    PENDING_REVIEW (人工介入)
```

## 异常处理流程

```
错误发生
    ↓
RetryStrategy.should_retry()?
    ├── Yes → 指数退避延迟 → 重试 (最多MAX_RETRIES次)
    │              │
    │              └── 重试成功 → 继续流程
    │              │
    │              └── 重试失败 → 再次尝试
    │
    └── No → 标记FAILED → 记录错误日志 → 通知用户
```

## 下一步建议

1. 完善作业解析Agent (JobParser)
2. 集成LangSmith实现完整可观测性
3. 实现更多学科插件（物理、化学）
4. 添加Web管理界面
