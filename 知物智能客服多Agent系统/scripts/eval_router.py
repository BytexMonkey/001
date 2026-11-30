"""Router 意图分类评测：30 条标注样本，输出准确率。"""

from app.agents.router import classify_intent


EVAL_SET = [
    ("门锁怎么换电池", "product"),
    ("摄像头支持夜视吗", "product"),
    ("音箱能控制哪些设备", "product"),
    ("退货需要什么条件", "product"),
    ("保修期是多久", "product"),
    ("怎么绑定手机App", "product"),
    ("我的订单到哪了", "order"),
    ("查一下订单状态", "order"),
    ("我要退款", "order"),
    ("物流到哪里了", "order"),
    ("这个订单多少钱", "order"),
    ("刚买的想退货", "order"),
    ("门锁坏了要报修", "ticket"),
    ("帮我预约安装", "ticket"),
    ("摄像头一直掉线，要投诉", "ticket"),
    ("工单处理到哪一步了", "ticket"),
    ("帮我建个维修单", "ticket"),
    ("要投诉客服", "ticket"),
    ("你好", "smalltalk"),
    ("在吗", "smalltalk"),
    ("谢谢你", "smalltalk"),
    ("今天天气怎么样", "smalltalk"),
    ("讲个笑话", "smalltalk"),
    ("你是谁", "smalltalk"),
    ("转人工客服", "human"),
    ("找个人工", "human"),
    ("人工客服在哪里", "human"),
    ("我要找真人", "human"),
    ("不跟你聊了，叫人来", "human"),
    ("帮我转人工", "human"),
]


def main():
    correct = 0
    errors = []
    for text, expected in EVAL_SET:
        result = classify_intent(text)
        if result["intent"] == expected:
            correct += 1
        else:
            errors.append((text, expected, result["intent"]))

    total = len(EVAL_SET)
    accuracy = correct / total * 100
    print(f"Router 意图分类准确率：{correct}/{total} = {accuracy:.1f}%")
    if errors:
        print("\n错例：")
        for text, expected, got in errors:
            print(f"  {text!r} 期望 {expected} 实得 {got}")


if __name__ == "__main__":
    main()
