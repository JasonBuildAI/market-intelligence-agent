# AI 驱动的竞品分析 Agent 协作系统

基于多 Agent 协作的自动化竞品分析平台，模拟真实的数字调研小组，通过采集、分析、撰写、质检等独立 Agent 的协同，自动完成从公开信息采集到结构化竞品报告输出的全链路工作。

## 核心特性

### 🤖 多 Agent 协作系统
- **Research Agent**：从多个数据源采集竞品信息
- **Analysis Agent**：对数据进行深度分析（功能对比、定价分析、SWOT）
- **Writer Agent**：生成结构化竞品分析报告
- **Reviewer Agent**：对报告进行质量审查

### 📊 DAG 工作流编排
- 有向无环图式的任务编排与执行
- 支持并行采集多个竞品
- 可配置的节点依赖关系

### 🔄 交叉审查反馈闭环
- 质检 Agent 对输出结果进行审查
- 自动反馈给撰写 Agent 进行修订
- 支持最多 3 轮修订迭代

### 🔍 完整可观测性
- **指标收集**：任务、Agent、API、LLM 调用的完整指标
- **链路追踪**：分布式追踪，记录完整调用链路
- **日志聚合**：集中收集和查询系统日志

### 📝 结果可追溯
- 每条分析结论均有据可查
- 每个 Agent 的决策过程完全透明
- 支持查看中间产物和执行详情

### 🔐 多模型支持
- 支持 OpenAI、Anthropic、DeepSeek 等 8+ 主流模型
- 可视化配置管理界面
- 支持模型测试和用量统计

## 技术架构

```
后端：Python 3.11 + FastAPI + SQLAlchemy
Agent 框架：LangChain + LangGraph
LLM 服务：支持 OpenAI、Anthropic、DeepSeek、Azure、智谱AI 等
数据库：MySQL 8.0 + ChromaDB（向量数据库）
任务队列：Celery + Redis
前端：React 18 + TypeScript + Ant Design
部署：Docker Compose
```

## 快速开始

### 1. 环境要求

- Docker Desktop 20.10+
- Docker Compose 2.0+
- Python 3.11+（本地开发）
- Node.js 18+（本地开发）

### 2. 启动服务

```bash
# 进入项目目录
cd competitor-analysis-agent-system

# 启动所有服务（Docker 方式）
docker-compose up -d

# 或者本地开发方式
# 1. 启动基础设施
docker-compose up -d mysql chromadb redis

# 2. 安装后端依赖
cd backend
pip install -r requirements.txt

# 3. 启动后端服务
uvicorn app.main:app --reload

# 4. 安装前端依赖（新终端）
cd ../frontend
npm install

# 5. 启动前端服务
npm start
```

### 3. 配置模型

首次使用需要配置 LLM API：
1. 访问 http://localhost:3000
2. 进入"模型配置"页面
3. 点击"添加配置"
4. 选择提供商并输入 API Key
5. 点击"测试"验证配置
6. 设为默认模型

### 4. 访问系统

- 前端界面：http://localhost:3000
- 后端 API：http://localhost:8000
- API 文档：http://localhost:8000/docs

## 使用指南

### 创建竞品分析任务

1. 打开前端界面 http://localhost:3000
2. 点击"创建任务"按钮
3. 输入任务名称，例如："AI编程助手竞品分析"
4. 输入竞品列表，例如："GitHub Copilot, Cursor, Trae, Windsurf"
5. 选择分析维度（核心功能、定价策略等）
6. 点击"创建"按钮

### 启动分析任务

1. 在任务列表中找到刚创建的任务
2. 点击"启动"按钮
3. 系统会自动执行以下流程：
   - 采集 Agent 从多个数据源采集竞品信息
   - 分析 Agent 对数据进行深度分析
   - 撰写 Agent 生成结构化报告
   - 质检 Agent 对报告进行质量审查
   - 如审查不通过，自动进入反馈循环
4. 可以在 Agent 监控页面查看执行进度

### 查看分析报告

1. 任务完成后，进入"报告中心"
2. 点击报告标题查看详情
3. 可以导出 Markdown、HTML 或 PDF 格式

### 查看执行溯源

1. 进入"系统监控"页面
2. 查看实时指标和日志
3. 点击具体任务查看完整链路追踪

## API 接口

### 任务管理

- `POST /api/v1/tasks` - 创建任务
- `GET /api/v1/tasks` - 获取任务列表
- `GET /api/v1/tasks/{task_id}` - 获取任务详情
- `POST /api/v1/tasks/{task_id}/start` - 启动任务
- `POST /api/v1/tasks/{task_id}/stop` - 停止任务
- `DELETE /api/v1/tasks/{task_id}` - 删除任务

### 模型配置管理

- `GET /api/v1/llm-configs/providers` - 获取支持的提供商
- `GET /api/v1/llm-configs` - 获取配置列表
- `POST /api/v1/llm-configs` - 创建配置
- `PUT /api/v1/llm-configs/{config_id}` - 更新配置
- `DELETE /api/v1/llm-configs/{config_id}` - 删除配置
- `POST /api/v1/llm-configs/test` - 测试配置
- `POST /api/v1/llm-configs/{config_id}/set-default` - 设为默认

### Agent 监控

- `GET /api/v1/agents/task/{task_id}` - 获取任务执行记录
- `GET /api/v1/agents/{execution_id}` - 获取执行详情
- `GET /api/v1/agents/{execution_id}/logs` - 获取执行日志

### 报告管理

- `GET /api/v1/reports/task/{task_id}` - 获取报告列表
- `GET /api/v1/reports/{report_id}` - 获取报告详情
- `GET /api/v1/reports/{report_id}/export?format=markdown` - 导出报告

### 溯源查询

- `GET /api/v1/traceability/report/{report_id}` - 获取报告溯源信息
- `GET /api/v1/traceability/{conclusion_id}` - 获取完整溯源链路

### 可观测性

- `GET /api/v1/observability/metrics/system` - 系统指标
- `GET /api/v1/observability/metrics/tasks` - 任务指标
- `GET /api/v1/observability/metrics/agents` - Agent 指标
- `GET /api/v1/observability/traces/{trace_id}` - 链路追踪
- `GET /api/v1/observability/logs` - 日志查询
- `GET /api/v1/observability/logs/errors/summary` - 错误汇总

## 项目结构

```
competitor-analysis-agent-system/
├── docker-compose.yml          # Docker 编排配置
├── .env                        # 环境变量
├── backend/                    # 后端服务
│   ├── app/
│   │   ├── main.py            # FastAPI 入口
│   │   ├── config.py          # 配置管理
│   │   ├── models/            # 数据库模型
│   │   │   ├── database.py   # 数据库表定义
│   │   │   ├── schemas.py    # Pydantic 模型
│   │   │   ├── schema.py      # 竞品知识 Schema
│   │   │   └── llm_config.py  # LLM 配置模型
│   │   ├── services/          # 业务服务层
│   │   │   ├── llm_service.py
│   │   │   ├── data_collection.py
│   │   │   └── repositories.py
│   │   ├── agents/            # Agent 实现
│   │   │   ├── base.py       # Agent 基类
│   │   │   ├── research_agent.py
│   │   │   ├── analysis_agent.py
│   │   │   ├── writer_agent.py
│   │   │   └── reviewer_agent.py
│   │   ├── workflow/          # 工作流引擎
│   │   │   ├── dag.py        # DAG 图定义
│   │   │   ├── nodes.py      # 节点定义
│   │   │   ├── feedback.py   # 反馈机制
│   │   │   └── coordinator.py # Agent 协调器
│   │   ├── observability/     # 可观测性系统
│   │   │   ├── metrics.py    # 指标收集
│   │   │   ├── tracing.py    # 链路追踪
│   │   │   └── logger_aggregator.py # 日志聚合
│   │   └── api/               # API 路由
│   ├── Dockerfile
│   └── requirements.txt
└── frontend/                   # 前端应用
    ├── src/
    │   ├── pages/             # 页面组件
    │   │   ├── Dashboard.tsx
    │   │   ├── Tasks.tsx
    │   │   ├── Agents.tsx
    │   │   ├── Reports.tsx
    │   │   ├── LLMConfig.tsx  # 模型配置页
    │   │   ├── Observability.tsx # 系统监控页
    │   │   └── TaskDetail.tsx # 任务详情页
    │   ├── services/
    │   │   └── api.ts        # API 调用封装
    │   ├── types/
    │   │   └── index.ts      # TypeScript 类型
    │   └── App.tsx            # 主应用
    ├── Dockerfile
    └── package.json
```

## 配置说明

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| DATABASE_URL | MySQL 连接字符串 | mysql+aiomysql://root:root123@localhost:3306/competitor_analysis |
| DEEPSEEK_API_KEY | DeepSeek API 密钥 | - |
| CHROMA_HOST | ChromaDB 主机 | localhost |
| CHROMA_PORT | ChromaDB 端口 | 8001 |
| REDIS_URL | Redis 连接字符串 | redis://localhost:6379/0 |
| CELERY_BROKER_URL | Celery Broker | redis://localhost:6379/1 |
| CELERY_RESULT_BACKEND | Celery Backend | redis://localhost:6379/2 |

### 支持的 LLM 提供商

- OpenAI (GPT-4, GPT-3.5)
- Anthropic (Claude 3)
- DeepSeek (DeepSeek Chat, Coder)
- Azure OpenAI
- 智谱AI (GLM-4)
- Moonshot (Moonshot V1)
- 通义千问 (Qwen)
- 百川智能 (Baichuan)

## 竞品知识 Schema

系统定义了完整的竞品数据结构，包括：

- **基础信息**：公司背景、规模、融资
- **产品功能**：功能特性、优劣势
- **定价策略**：套餐、折扣、试用
- **市场定位**：目标用户、差异化
- **用户评价**：评论、评分、情感
- **技术架构**：技术栈、安全认证
- **营销策略**：渠道、内容、合作

## 开发指南

### 添加新的 Agent

1. 在 `backend/app/agents/` 目录下创建新的 Agent 文件
2. 继承 `BaseAgent` 基类
3. 实现 `execute` 方法
4. 在 `backend/app/agents/__init__.py` 中导出

### 添加新的分析维度

1. 在 `backend/app/models/schema.py` 中定义新的 Schema
2. 在 `PRESET_DIMENSIONS` 中添加维度配置
3. 在 Agent 中实现对应的分析逻辑

### 前端开发

1. 在 `frontend/src/pages/` 目录下创建页面组件
2. 在 `frontend/src/App.tsx` 中添加路由
3. 使用 Ant Design 组件构建界面

## 故障排除

### Docker 服务无法启动

```bash
# 检查 Docker 状态
docker-compose ps

# 查看服务日志
docker-compose logs mysql
docker-compose logs backend

# 重启服务
docker-compose restart
```

### 数据库连接失败

1. 检查 MySQL 服务是否正常运行
2. 确认环境变量中的数据库连接字符串正确
3. 检查防火墙设置

### API 调用失败

1. 检查后端服务是否正常运行
2. 查看后端日志：`docker-compose logs backend`
3. 确认 API 路径和参数正确

### LLM 配置问题

1. 访问 http://localhost:3000/llm-config
2. 检查 API Key 是否正确
3. 使用"测试"按钮验证配置
4. 确认网络可以访问对应 API

## 许可证

MIT License

## 贡献指南

欢迎提交 Issue 和 Pull Request！

## 联系方式

如有问题，请通过 GitHub Issue 联系。
