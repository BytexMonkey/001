import httpx
import pytest

from app.config import get_settings


def _ollama_available() -> bool:
    try:
        response = httpx.get(
            f"{get_settings().ollama_base_url}/api/tags", timeout=3.0
        )
        return response.status_code == 200
    except Exception:
        return False


@pytest.mark.skipif(not _ollama_available(), reason="Ollama 未运行")
def test_index_and_search(tmp_path, monkeypatch):
    import app.rag.store as store

    settings = get_settings()
    monkeypatch.setattr(settings, "chroma_dir", str(tmp_path / "chroma"))
    store._client = None

    store.index_text(
        "知物智能门锁 X1 支持指纹、密码、NFC 开锁，续航最长 12 个月。",
        "门锁说明",
    )
    hits = store.search("门锁怎么开锁")
    assert len(hits) >= 1
    assert hits[0]["source"] == "门锁说明"

    outside = store.search("Python 装饰器怎么写")
    assert outside == []
