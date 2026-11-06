"""RAG 检索工具：知识库检索 + 未命中拒答信号。"""

from langchain_core.tools import tool

from app.rag.store import search


@tool
def search_knowledge_base(query: str) -> str:
    """检索产品知识库回答用户问题；知识库未命中时如实告知无法回答。"""
    hits = search(query)
    if not hits:
        return (
            "【知识库未命中】知识库中没有找到与该问题相关的内容，"
            "请如实告知用户暂时无法回答，并建议转人工客服。"
        )
    lines = [f"- [来源:{h['source']}] {h['text']}" for h in hits]
    return "检索到的参考内容：\n" + "\n".join(lines)
