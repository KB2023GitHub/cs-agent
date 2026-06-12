# 智能客服系统

基于 **LangGraph + RAG（混合检索）** 的企业级智能客服系统，支持多轮对话、意图识别、知识库管理和流式输出。

## 功能特性

- **混合检索** — Dense 语义检索 + BM25 关键词检索 → RRF 融合 → bge-reranker 精排
- **意图路由** — 知识问答 / 闲聊 / 投诉转人工三类意图自动分流
- **流式对话** — SSE 流式输出，打字机效果
- **知识库管理** — 支持 PDF、DOCX、TXT、Markdown 文档上传与自动分块入库
- **会话管理** — 多会话创建、切换、历史记录
- **查询改写** — 检索结果不足时自动改写查询重新检索

## 技术架构

```
┌──────────────┐     SSE Stream      ┌──────────────────┐
│  React 前端   │ ◄─────────────────► │  FastAPI 后端     │
│  (Vite+TS)   │                     │  (Python)        │
└──────────────┘                     └───────┬──────────┘
                                             │
                           ┌─────────────────┼─────────────────┐
                           ▼                 ▼                  ▼
                    ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
                    │ LangGraph     │  │ 混合检索引擎  │  │ 知识库管理器  │
                    │ 对话状态图     │  │ Dense+Sparse  │  │ ChromaDB     │
                    │ 7节点路由     │  │ RRF+Reranker  │  │ bge-large-zh │
                    └──────────────┘  └──────────────┘  └──────────────┘
```

## 项目结构

```
cs-agent/
├── backend/
│   ├── main.py              # FastAPI 入口，17 个 API 路由
│   ├── models.py            # Pydantic 数据模型
│   ├── config.py            # 配置加载器
│   ├── kb_manager.py        # 知识库管理（文档加载→分块→向量存储）
│   ├── retriever.py         # 混合检索引擎
│   └── graph.py             # LangGraph 对话状态图
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── App.css
│   │   └── components/
│   │       ├── ChatContainer.tsx      # 聊天界面
│   │       ├── SessionSidebar.tsx     # 会话列表
│   │       ├── KnowledgeBasePanel.tsx # 知识库管理
│   │       └── SettingsModal.tsx      # 系统设置
│   ├── package.json
│   └── vite.config.ts
├── config/
│   └── config.yaml          # 系统配置
├── data/
│   ├── uploads/             # 上传文件
│   └── chroma_db/           # 向量数据库持久化
└── requirements.txt
```

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 18+
- Windows / macOS / Linux

### 1. 安装依赖

```bash
cd cs-agent
pip install -r requirements.txt
```

### 2. 配置

编辑 `config/config.yaml`，修改 LLM 配置：

```yaml
llm:
  provider: "qwen"
  api_key: "your-api-key"       # 修改为你的 API Key
  base_url: "https://dashscope.aliyuncs.com/compatible-mode/v1"
  model_name: "qwen3.5-plus"
```

### 3. 启动后端

```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

API 文档：http://localhost:8000/docs

### 4. 启动前端

```bash
cd frontend
npm install
npm run dev
```

访问 http://localhost:3000

## API 概览

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/chat/stream` | SSE 流式对话 |
| POST | `/api/chat` | 非流式对话 |
| POST | `/api/kb/upload` | 上传知识库文件 |
| GET | `/api/kb/list` | 知识库列表 |
| POST | `/api/kb/activate` | 激活知识库 |
| DELETE | `/api/kb/clear` | 清空知识库 |
| POST | `/api/session/create` | 创建会话 |
| GET | `/api/session/list` | 会话列表 |
| GET | `/api/session/{id}/messages` | 会话历史 |
| DELETE | `/api/session/{id}` | 删除会话 |
| GET | `/api/settings` | 获取设置 |
| PUT | `/api/settings` | 更新设置 |
| GET | `/api/health` | 健康检查 |

## 对话流程

```
用户输入 → 意图识别 → ┬─ knowledge → 混合检索 → 相关性评分 → ┬─ 生成答案
                      │                          └─ 不足 → 改写查询 → 重新检索
                      ├─ chitchat  → 闲聊回复
                      └─ complaint → 转人工
```

## 配置说明

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `llm.model_name` | qwen3.5-plus | 大模型名称 |
| `llm.temperature` | 0.7 | 生成温度 |
| `embedding.model_name` | BAAI/bge-large-zh-v1.5 | Embedding 模型 |
| `chunking.chunk_size` | 512 | 文档分块大小 |
| `chunking.chunk_overlap` | 64 | 分块重叠 |
| `retrieval.top_k_dense` | 20 | 语义检索候选数 |
| `retrieval.top_k_sparse` | 20 | 关键词检索候选数 |
| `retrieval.final_top_k` | 5 | 最终返回文档数 |