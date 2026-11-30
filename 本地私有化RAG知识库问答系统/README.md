# 本地私有化 RAG 知识库问答系统

一个完全离线、单机部署的检索增强生成（RAG）问答系统：把本地 PDF / Word / TXT 文档向量化入库，用本地大模型回答用户问题，并强制只依据资料作答、标注来源，资料外的问题明确拒答。

## 架构与数据流

```
PDF/Word/TXT
    │  解析 + 清洗（去页眉页脚/乱码/重复段落）
    ▼
语义切片（段落优先 + 字符兜底 + 重叠区）
    │  bge-m3 向量化
    ▼
Chroma 本地向量库（带 source/page 元数据，可溯源）
    ▲
    │  相似度召回 Top-K（可设阈值过滤）
    │
用户问题 ──► 检索 ──► 拼接 Prompt ──► qwen2.5 生成 ──► 回答（引用来源/拒答兜底）
                     ▲
                     └── 多轮记忆（会话缓存，旧轮压缩）
```

## 技术栈

- 推理：Ollama + qwen2.5（本地，走 Apple Silicon 的 Metal 加速）
- 向量：bge-m3 中文向量模型
- 向量库：Chroma（本地持久化）
- 编排：LangChain
- 界面：Streamlit
- 文档解析：pypdf / python-docx / charset-normalizer

## 环境与运行

Conda 环境：`rag-kb`（Python 3.11）。

```bash
# 1. 进入环境
conda activate rag-kb

# 2. 启动界面
streamlit run app/main.py

# 3. 其他脚本
python scripts/smoke_test.py       # 端到端冒烟测试
python scripts/benchmark.py        # 模型横向对比
python scripts/eval_retrieval.py   # Top-K / 阈值调优实验
python scripts/generate_test_data.py --txt 200 --docx 20 --pdf 10  # 生成虚拟测试数据
python scripts/ingest_all.py       # 批量入库 data/raw 下所有文档
```

首次使用需先准备好模型（已下载可跳过）：

```bash
ollama pull qwen2.5:7b
ollama pull bge-m3
```

## 关键设计

### 1. 模型选型

机器为 Apple Silicon、24GB 统一内存。生成模型与向量模型需同时常驻，故选 4.7GB 的 `qwen2.5:7b`（量化 Q4）+ 1.2GB 的 `bge-m3`。实测（本机 RAG 链路）：

| 模型 | 平均耗时 | 结论 |
| --- | --- | --- |
| qwen2.5:7b | 2.0s | 快，质量够用，最终选择 |
| qwen2.5:14b | 3.6s | 质量略高，慢约 1.8 倍 |
| deepseek-r1:14b | 8.9s | 推理模型，正确但过慢 |

三者答案质量相当、都能正确引用来源和拒答，因此按「效果-资源占用」折中选择 7b。

### 2. 文档处理

- 编码探测解决 TXT 乱码；PDF 按页提取，用「跨页重复短行」启发式去页眉页脚；规范化空白后精确去重。
- 切片按语义段落优先，达到字符上限兜底；相邻切片保留 60 字符重叠，防止边界信息被切断。
- 向量化后写入 Chroma，带 `source`（文档名）与 `page`（页码）元数据，支持增量导入与溯源。

### 3. 检索链路

LangChain 编排「提问向量化 → 相似度召回 Top-K → 拼接 Prompt → 生成」。Top-K 与相似度阈值均可调：召回过少信息不全，过多引入噪声，实测阈值约 0.35 可滤掉明显无关片段（见 `scripts/eval_retrieval.py`）。

### 4. Prompt 与幻觉抑制

Prompt 分层设计：角色设定 → 仅依据参考资料作答 → 引用来源 → 资料外明确拒答（「未收录」）。超长上下文走 Map-Reduce：先按片段总结要点，再汇总作答（见 `app/rag.py` 的 `ask_long`）。

### 5. 多轮对话记忆

按 session_id 维护对话缓存，注入近 6 轮；最近 3 轮保留完整内容，更早轮次压缩冗长回答，控制上下文长度并保持指代连贯。

## 关于 Docker 的说明

macOS 上 Ollama 走 Metal 原生 GPU 加速；若放进 Docker，推理只能走 CPU、明显变慢，故推理层不容器化。这是真实的工程权衡。向量库与 Python 服务如需容器化，可后续补 Dockerfile。

## 面试自测问题

1. 为什么生成模型选 7b 而不是 14b/30b？量化档位如何影响内存和效果？
2. 切片为什么「语义段落优先 + 字符兜底」，重叠区解决什么问题？
3. Top-K 太小/太大各有什么后果？相似度阈值怎么定？
4. 怎么从机制上防止模型编造？资料里没有答案时会发生什么？
5. 多轮记忆如何做到「保持连贯但不无限膨胀上下文」？
6. 超长文档拼接超过上下文窗口时怎么办？
