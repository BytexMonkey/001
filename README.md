# 知物智能客服多 Agent 系统

为智能家居厂商搭建的 7×24 小时智能客服。基于 LangGraph 的 Router + 4 个专项子 Agent 架构，自动处理产品咨询、订单查询、退款退货、报修建单与转人工；订单 / 工单业务通过 MCP 协议拆成独立服务。

## 技术栈

Python 3.11 · LangGraph · 多 Agent 编排 · MCP / FastMCP · RAG（Chroma + bge-m3）· FastAPI · MySQL · JWT · Pydantic · pytest · DeepSeek / Qwen（Ollama）

## 架构

```
用户 -> FastAPI(/api/chat, JWT)
          |
          v
      Router（一次 LLM 意图分类，不带工具）
       |        |        |         |         |
      RAG     订单      工单      闲聊      转人工
     (Chroma) (MCP)    (MCP)
          \        \      /
           \        \    /
        MySQL（订单/工单/用户）  +  Checkpointer（短期记忆）
```

- **Router + 4 子 Agent**：每个子 Agent 只挂自己需要的工具，新增业务只需加一个子 Agent。
- **路由粘性**：扩展状态加入 `last_agent`，「好的」「不喜欢」这类短句延续上一轮子 Agent，不打断进行中的退款 / 报修流程。
- **身份传递**：`user_id` 放进 `RunnableConfig`，随图执行自动流转到子 Agent 与工具。
- **MCP 解耦**：订单、工单是独立 FastMCP 服务（共 8 个工具），Agent 通过 MCP 客户端调用，换真实业务系统时 Agent 端零改动。
- **防幻觉 RAG**：来源标注 + 相似度阈值拒答 + 按需检索。
- **状态机与越权**：退款只允许 `shipped/completed` 发起，重复 / 跳步请求由代码拦截；越权查询直接拒绝。
- **工程化**：pydantic-settings fail-fast、结构化日志、pytest 分层测试。

## 快速开始

环境使用 conda（Python 3.11），不复用其他项目环境：

```bash
conda create -y -n agent-kf python=3.11
conda activate agent-kf
pip install -r requirements.txt
cp .env.example .env   # 修改 SECRET_KEY 与 MySQL 配置
```

启动 MySQL（本机已装 MySQL 时，脚本会在 3307 端口起一个 root 免密的本地实例，不动系统 MySQL）：

```bash
bash scripts/start_mysql.sh
python -m scripts.seed
```

启动 API：

```bash
uvicorn app.api.main:app --host 0.0.0.0 --port 8000
```

接口文档：http://localhost:8000/docs

## 测试与评测

```bash
pytest -q
python -m scripts.eval_router   # Router 意图分类准确率
python -m scripts.smoke_test    # 端到端冒烟
```

## 配置（.env）

| 变量 | 说明 | 默认 |
| --- | --- | --- |
| `SECRET_KEY` | JWT 密钥（必填） | 无 |
| `LLM_MODEL` | 对话模型，DeepSeek / Qwen 一键切换 | `qwen2.5:7b` |
| `EMBEDDING_MODEL` | 向量模型 | `bge-m3` |
| `OLLAMA_BASE_URL` | Ollama 地址 | `http://localhost:11434` |
| `MYSQL_*` | MySQL 连接 | `127.0.0.1:3306/zhishi_cs` |
| `RAG_SIMILARITY_THRESHOLD` | 拒答阈值 | `0.55` |

## Docker 说明

已提供 `Dockerfile` 与 `docker-compose.yml`（API + MySQL 容器化）。macOS 上 Ollama 走 Metal 原生 GPU 加速，放进容器只能走 CPU、明显变慢，故推理层不容器化；容器内通过 `host.docker.internal` 访问宿主机 Ollama。
