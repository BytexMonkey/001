from app.agents.router import extract_json, is_sticky, normalize_intent


def test_is_sticky_short_message():
    assert is_sticky("好的", "order")
    assert is_sticky("嗯", "ticket")


def test_is_sticky_word_list():
    assert is_sticky("不喜欢", "rag")
    assert is_sticky("退了", "order")


def test_not_sticky_when_human():
    assert not is_sticky("好的", "human")
    assert not is_sticky("好的", "")


def test_force_reroute_to_human():
    assert not is_sticky("转人工", "ticket")
    assert not is_sticky("人工", "order")


def test_long_message_not_sticky():
    assert not is_sticky("帮我查一下订单的状态", "order")


def test_extract_json_with_code_fence():
    raw = '```json\n{"intent": "order", "reason": "查订单"}\n```'
    assert extract_json(raw) == {"intent": "order", "reason": "查订单"}


def test_normalize_intent():
    assert normalize_intent("ORDER") == "order"
    assert normalize_intent("unknown") == "smalltalk"
