from app.rag.chunker import split_text


def test_empty_text():
    assert split_text("") == []


def test_paragraph_split():
    text = "甲" * 30 + "\n\n" + "乙" * 30 + "\n\n" + "丙" * 30
    chunks = split_text(text, chunk_size=50, overlap=0)
    assert len(chunks) == 3


def test_long_paragraph_char_fallback():
    text = "长" * 2500
    chunks = split_text(text, chunk_size=800, overlap=0)
    assert len(chunks) == 4
    assert all(len(c) <= 800 for c in chunks)


def test_overlap_is_applied():
    text = "\n\n".join(f"段落{i}" * 60 for i in range(3))
    chunks = split_text(text, chunk_size=200, overlap=50)
    assert len(chunks) == 3
    assert chunks[1][:50] == chunks[0][-50:]
