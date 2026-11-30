# 大模型自动化评测与可观测性平台

基于本地私有化 RAG 知识库问答系统的自动化评测平台：多维评分（准确率/相关性/事实一致性/格式/安全，LLM-as-a-Judge + 规则双轨）、多模型/Prompt 横向对比、完整调用链与异常记录、Token/延迟可观测、MySQL 落库与 Matplotlib 看板、Prompt 版本管理与回归。

## 能力清单

- 质量量化：accuracy（规则准确率）、relevance、factuality、format、safety 五维评分，加权总分。
- 效果对比：`scripts/compare.py` 或 `POST /eval/compare`，同评测集跑多配置产出排行榜 + 对比图。
- 问题定位：`llm_calls` 表按 `trace_id` 记录每次调用的输入、输出、异常、Token 与延迟；`GET /runs/{run_id}/calls` 查看调用链。
- 成本观察：Token 消耗、调用次数、首字延迟、总耗时按模型聚合（不换算费用，只看用量）。
- 迭代依据：历史评测落 MySQL，版本趋势 + Bad Case 分布 + 回归阈值告警。

## 与被测系统的关系（完全独立）

评测平台只通过 HTTP 调原项目已有的 `app/api.py` 服务（默认 `http://127.0.0.1:8000`），不 `import` 原项目代码、不读写原项目文件，两个项目可分开部署、互不影响。端口约定：RAG 服务 8000、评测平台 API 8002、Streamlit 8501。

## 环境

Conda 环境 `rag-kb`（Python 3.11）。依赖已装：fastapi、uvicorn、sqlalchemy、pymysql、cryptography、matplotlib、httpx、pandas、tenacity、python-dotenv、pydantic。

## 运行

```bash
conda run -n rag-kb python scripts/init_db.py          # 建库建表
conda run -n rag-kb python scripts/run_eval.py --samples 3 --version v1
conda run -n rag-kb python tests/smoke_test.py         # 冒烟测试（import + SQLite）
```

完整演示（全量评测集、打印逐条结果并生成看板）：

```bash
conda run -n rag-kb python scripts/demo_http.py   # 需先在 8000 端口起原项目 app/api.py
```

多模型横向对比：

```bash
conda run -n rag-kb python scripts/compare.py --models qwen2.5:7b,qwen2.5:14b --samples 3
```

注册新 Prompt 版本并跑回归：

```bash
conda run -n rag-kb python scripts/run_eval.py \
  --prompt-template data/prompt_versions/candidate.txt \
  --baseline v1
```

启动 API：

```bash
conda run -n rag-kb uvicorn app.main:app --port 8002
```

常用接口：`GET /runs`、`GET /runs/{run_id}`、`GET /runs/{run_id}/calls`（调用链）、`POST /eval/run`、`POST /eval/compare`。

## 配置

复制 `.env.example` 为 `.env`。MySQL 拿不到密码前可用 SQLite 降级验证，拿到密码后把 `RAG_EVAL_DB_URL` 换成 `mysql+pymysql://root:密码@127.0.0.1:3306/rag_eval?charset=utf8mb4` 并执行 `init_db.py`。
