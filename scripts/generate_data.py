"""生成生产规模的模拟数据：用户、订单、退款、工单、知识库。

用法：
    python -m scripts.generate_data --users 80 --orders 600 --tickets 150

数据用固定随机种子生成，可复现。
"""

import argparse
import random
from datetime import datetime, timedelta
from decimal import Decimal

import chromadb

from app.config import get_settings
from app.db import Base, get_engine, get_session_factory
from app.models import Order, Refund, Ticket, User
from app.rag.store import index_text
from app.security import hash_password


SURNAMES = "王李张刘陈杨黄赵吴周徐孙马朱胡郭何高林罗郑梁谢宋唐许韩冯邓曹彭曾"
GIVEN = "伟芳娜敏静丽强磊军洋勇艳杰娟涛明超秀霞平刚桂英华宇晨浩然子轩梓萱欣怡雨桐思远俊杰嘉欣可馨佳怡一诺天佑"

PRODUCTS = [
    ("知物智能门锁 X1", "1299.00"),
    ("知物智能门锁 X1 Pro", "1699.00"),
    ("知物智能摄像头 C2", "399.00"),
    ("知物智能摄像头 C2 Pro", "549.00"),
    ("知物智能音箱 S3", "299.00"),
    ("知物智能音箱 S3 Max", "499.00"),
    ("知物智能窗帘电机 D1", "699.00"),
    ("知物智能网关 G2", "199.00"),
    ("知物人体传感器 M1", "129.00"),
    ("知物门窗传感器 M2", "99.00"),
    ("知物智能灯泡 L1", "79.00"),
    ("知物智能插座 P1", "89.00"),
    ("知物空调伴侣 A1", "139.00"),
    ("知物智能猫眼 V1", "899.00"),
    ("知物智能门铃 B1", "349.00"),
    ("知物智能温控器 T1", "259.00"),
]

ORDER_STATUS_WEIGHTS = [
    ("completed", 55),
    ("paid", 18),
    ("shipped", 10),
    ("refunded", 15),
    ("refunding", 2),
]
TICKET_CATEGORIES = ["报修", "安装预约", "投诉", "产品咨询", "物流查询"]
TICKET_STATUS_WEIGHTS = [("open", 40), ("processing", 30), ("resolved", 30)]
REFUND_REASONS = [
    "质量问题，功能异常",
    "不想要了",
    "拍错了型号",
    "与描述不符",
    "重复购买",
    "收到货有划痕",
]

KB_DOCS = [
    (
        "门锁X1产品说明",
        "知物智能门锁 X1 支持指纹、密码、NFC、临时密码、机械钥匙五种开锁方式，"
        "采用 C 级锁芯与半导体活体指纹识别，识别时间小于 0.5 秒。"
        "内置 5000mAh 电池，续航最长 12 个月，支持低电量提醒。"
        "支持 App 远程查看开锁记录、临时密码分享、防撬报警。"
        "适配门厚 40-110 毫米，支持标准国标锁体。",
    ),
    (
        "门锁X1Pro产品说明",
        "知物智能门锁 X1 Pro 在 X1 基础上新增 3D 人脸识别与可视猫眼，"
        "支持红外夜视、门前逗留侦测、可视对讲与录像存储。"
        "采用双电池设计，续航最长 8 个月，支持应急 Type-C 供电开锁。",
    ),
    (
        "摄像头C2产品说明",
        "知物智能摄像头 C2 提供 2K 超清画质，支持 360 度全景巡航、"
        "人形侦测、移动侦测报警、双向语音通话，支持本地 SD 卡与云存储双备份。"
        "夜视距离最远 10 米，支持 Wi-Fi 6 与有线网口联网。",
    ),
    (
        "音箱S3产品说明",
        "知物智能音箱 S3 内置语音助手，支持音乐播放、智能家居设备控制、"
        "闹钟、天气与行程查询。内置四麦克风阵列支持远场唤醒，"
        "支持蓝牙 5.3 与 Wi-Fi 双连接。",
    ),
    (
        "窗帘电机D1产品说明",
        "知物智能窗帘电机 D1 支持遥控、App、语音三种控制方式，"
        "可实现定时开合、百分比开合与手拉启动。静音设计，运行噪音低于 35 分贝，"
        "支持停电手拉与遇阻停止保护。",
    ),
    (
        "网关与传感器说明",
        "知物智能网关 G2 采用 Zigbee 3.0 协议，单网关可接入 64 个子设备，"
        "人体传感器 M1 与门窗传感器 M2 配合可实现离家布防、回家撤防与联动报警。",
    ),
    (
        "灯泡插座与温控说明",
        "知物智能灯泡 L1 支持 1600 万色调节与亮度无级调节，"
        "智能插座 P1 支持定时开关与电量统计，温控器 T1 可联动空调伴侣 A1 实现恒温。",
    ),
    (
        "猫眼门铃说明",
        "知物智能猫眼 V1 支持 1080P 可视对讲与移动侦测抓拍，"
        "门铃 B1 支持远程应答、访客留言与免打扰时段设置。",
    ),
    (
        "退货退款政策",
        "自签收之日起 7 天内，商品未拆封、配件齐全可无理由退货；"
        "已拆封但存在质量问题的商品，15 天内可申请换货或退货。"
        "退款在商品寄回并验收入库后 3-5 个工作日内原路退回。"
        "已完成的订单若超过 15 天，原则上不支持无理由退款，质量问题除外。",
    ),
    (
        "安装与保修政策",
        "知物智能家居产品整机保修一年，主要部件保修三年。"
        "门锁、窗帘电机等安装类产品提供免费上门安装服务，安装费由厂商承担。"
        "保修期内非人为损坏免费维修，人为损坏按成本价收取配件费。",
    ),
    (
        "售后服务流程",
        "售后问题可通过 App 在线客服、电话或工单系统报修。"
        "报修后 24 小时内会有工程师联系，市区 48 小时内上门。"
        "维修完成后提供 90 天质保。",
    ),
    (
        "会员与积分规则",
        "注册即送 100 积分，消费 1 元累计 1 积分，积分可在商城抵扣。"
        "会员等级分为普通、银卡、金卡，金卡会员享受优先客服与免费延长保修一年。",
    ),
]


def _name() -> str:
    return random.choice(SURNAMES) + "".join(
        random.choice(GIVEN) for _ in range(random.randint(1, 2))
    )


def _phone() -> str:
    return "1" + random.choice("3456789") + "".join(
        random.choice("0123456789") for _ in range(9)
    )


def _order_no(created: datetime, seq: int) -> str:
    return f"ZS{created:%Y%m%d%H%M%S}{seq:04d}"


def generate(args) -> None:
    settings = get_settings()
    engine = get_engine()

    # 重置业务表
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    # 重置知识库
    client = chromadb.PersistentClient(path=settings.chroma_dir)
    try:
        client.delete_collection("product_kb")
    except Exception:
        pass

    db = get_session_factory()()
    password_hash = hash_password("123456")
    try:
        users = []
        for i in range(args.users):
            users.append(
                User(
                    username=f"u{10001 + i}",
                    phone=_phone(),
                    password_hash=password_hash,
                    created_at=datetime.now() - timedelta(days=random.randint(1, 360)),
                )
            )
        db.add_all(users)
        db.commit()
        for u in users:
            db.refresh(u)

        now = datetime.now()
        orders = []
        for i in range(args.orders):
            user = random.choice(users)
            product, price = random.choice(PRODUCTS)
            status = random.choices(
                [s for s, _ in ORDER_STATUS_WEIGHTS],
                weights=[w for _, w in ORDER_STATUS_WEIGHTS],
            )[0]
            created = now - timedelta(days=random.randint(0, 180))
            orders.append(
                Order(
                    user_id=user.id,
                    order_no=_order_no(created, i + 1),
                    product=product,
                    amount=Decimal(price),
                    status=status,
                    created_at=created,
                )
            )
        db.add_all(orders)
        db.commit()
        for o in orders:
            db.refresh(o)

        refunds = []
        for o in orders:
            if o.status in ("refunding", "refunded"):
                refunds.append(
                    Refund(
                        order_id=o.id,
                        user_id=o.user_id,
                        reason=random.choice(REFUND_REASONS),
                        status="approved" if o.status == "refunded" else "pending",
                        created_at=o.created_at + timedelta(days=random.randint(1, 10)),
                    )
                )
        db.add_all(refunds)

        tickets = []
        for _ in range(args.tickets):
            user = random.choice(users)
            category = random.choice(TICKET_CATEGORIES)
            status = random.choices(
                [s for s, _ in TICKET_STATUS_WEIGHTS],
                weights=[w for _, w in TICKET_STATUS_WEIGHTS],
            )[0]
            tickets.append(
                Ticket(
                    user_id=user.id,
                    category=category,
                    description=_ticket_description(category),
                    status=status,
                    created_at=now - timedelta(days=random.randint(0, 120)),
                )
            )
        db.add_all(tickets)
        db.commit()
    finally:
        db.close()

    for title, text in KB_DOCS:
        index_text(text, source=title)

    print(
        f"已生成生产模拟数据：用户 {len(users)}、订单 {len(orders)}、"
        f"退款 {len(refunds)}、工单 {len(tickets)}、知识库 {len(KB_DOCS)} 篇"
    )
    print("所有用户密码统一为 123456，用户名 u10001 起")


def _ticket_description(category: str) -> str:
    pool = {
        "报修": [
            "设备频繁离线，无法远程控制",
            "指纹识别不灵敏，需要上门检修",
            "门锁报警声音异常",
            "摄像头画面模糊，夜视偏色",
            "音箱无法唤醒语音助手",
            "窗帘电机运行时异响",
        ],
        "安装预约": [
            "需要预约上门安装门锁",
            "需要预约上门安装窗帘电机",
            "需要预约上门安装摄像头",
        ],
        "投诉": [
            "对售后处理结果不满意",
            "客服响应太慢",
            "维修后问题依旧",
        ],
        "产品咨询": [
            "门锁支持哪些开锁方式",
            "摄像头夜视距离多远",
            "音箱能否控制其他设备",
            "App 如何绑定设备",
        ],
        "物流查询": [
            "物流一直未更新，疑似丢件",
            "快递显示已签收但我没收到",
            "补发配件物流到哪了",
        ],
    }
    return random.choice(pool.get(category, pool["报修"]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--users", type=int, default=80)
    parser.add_argument("--orders", type=int, default=600)
    parser.add_argument("--tickets", type=int, default=150)
    args = parser.parse_args()
    random.seed(20261106)
    generate(args)


if __name__ == "__main__":
    main()
