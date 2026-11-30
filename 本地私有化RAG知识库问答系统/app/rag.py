"""检索 + 生成链路：提问向量化 -> 相似度召回 Top-K -> 拼 Prompt -> 模型生成。"""
from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama

from . import config
from .prompts import RAG_SYSTEM_PROMPT, build_rag_prompt, build_summary_prompt
from .store import get_vectorstore


def retrieve(
    question: str,
    top_k: int | None = None,
    threshold: float | None = None,
) -> list[dict]:
    """召回 Top-K 相似片段，返回带相似度分数的列表。"""
    vs = get_vectorstore()
    top_k = top_k or config.TOP_K
    hits = vs.similarity_search_with_relevance_scores(question, k=top_k)
    blocks = []
    for doc, score in hits:
        if threshold is not None and score < threshold:
            continue
        blocks.append({
            "text": doc.page_content,
            "source": doc.metadata.get("source", ""),
            "page": doc.metadata.get("page"),
            "score": round(float(score), 4),
        })
    return blocks


def answer(
    question: str,
    context_blocks: list[dict],
    memory_context: str | None = None,
    model: str | None = None,
) -> str:
    """把召回片段和历史记忆拼进 Prompt，交给模型生成。"""
    llm = ChatOllama(
        model=model or config.LLM_MODEL,
        temperature=config.TEMPERATURE,
        num_predict=config.MAX_TOKENS,
        num_ctx=4096,
        **config.ollama_kwargs(),
    )
    prompt = build_rag_prompt(question, context_blocks)
    if memory_context:
        prompt = f"【对话历史】\n{memory_context}\n\n{prompt}"
    messages = [
        SystemMessage(content=RAG_SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ]
    return llm.invoke(messages).content


def ask(
    question: str,
    top_k: int | None = None,
    threshold: float | None = None,
    memory_context: str | None = None,
    model: str | None = None,
) -> tuple[str, list[dict]]:
    """完整问答入口：返回 (答案, 召回的片段列表)。"""
    blocks = retrieve(question, top_k=top_k, threshold=threshold)
    text = answer(question, blocks, memory_context=memory_context, model=model)
    return text, blocks


def _summarize_blocks(blocks: list[dict]) -> list[dict]:
    """Map-Reduce 的 Map 阶段：把每个超长片段先压成要点。"""
    llm = ChatOllama(
        model=config.LLM_MODEL,
        temperature=0.1,
        num_predict=300,
        num_ctx=4096,
        **config.ollama_kwargs(),
    )
    summaries = []
    for b in blocks:
        prompt = build_summary_prompt(b["source"], b["text"])
        s = llm.invoke([HumanMessage(content=prompt)]).content
        summaries.append({
            "text": s,
            "source": b["source"],
            "page": b.get("page"),
            "score": b.get("score"),
        })
    return summaries


def ask_long(
    question: str,
    top_k: int | None = None,
    threshold: float | None = None,
    max_chars: int = 4000,
    model: str | None = None,
) -> tuple[str, list[dict]]:
    """超长上下文处理：拼接后超阈值时，先分段总结再汇总作答。

    返回 (答案, 原始召回片段列表)，原始片段用于溯源。
    """
    blocks = retrieve(question, top_k=top_k, threshold=threshold)
    total = sum(len(b["text"]) for b in blocks)
    if total <= max_chars:
        return answer(question, blocks, model=model), blocks
    summaries = _summarize_blocks(blocks)
    text = answer(question, summaries, model=model)
    return text, blocks
