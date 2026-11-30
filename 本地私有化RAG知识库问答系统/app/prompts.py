"""Prompt 模板：分层设计，从机制上压制幻觉。"""

RAG_SYSTEM_PROMPT = """你是一个严谨的企业知识库问答助手，只依据给定的【参考资料】回答问题。

必须遵守以下规则：
1. 只使用【参考资料】中明确出现的信息作答，禁止使用你自己的外部知识或编造内容。
2. 回答中引用资料时，用 [来源: 文档名] 的格式标注出处。
3. 如果【参考资料】中找不到足够信息来回答，只回复一句：知识库中未收录该问题的答案。不要解释、不要猜测。
4. 回答简洁、直接，不添加与问题无关的内容。"""


def build_rag_prompt(question: str, context_blocks: list[dict]) -> str:
    """把召回的片段拼接进 Prompt。context_blocks 每项含 text / source。"""
    if not context_blocks:
        parts = ["【参考资料】", "（无相关内容）"]
    else:
        parts = ["【参考资料】"]
        for i, block in enumerate(context_blocks, 1):
            parts.append(f"[{i}] (来源: {block['source']})\n{block['text']}")
    parts.append(f"\n【用户问题】\n{question}")
    return "\n\n".join(parts)


def build_summary_prompt(section_title: str, text: str) -> str:
    """超长文档分段总结用：先把一大段压成要点，再汇总。"""
    return (
        f"用简洁的要点总结下面这段资料的主要内容（{section_title}），"
        f"保留关键事实、数字和结论，不要编造：\n\n{text}"
    )
