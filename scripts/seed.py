"""写入演示数据：用户、订单、工单，并索引知识库。"""

from decimal import Decimal

from sqlalchemy import select

from app.config import get_settings
from app.db import get_session_factory, init_db
from app.models import Order, Ticket, User
from app.rag.store import index_text
from app.security import hash_password


DEMO_KB = [
    (
        "智能门锁X1产品说明",
        "知物智能门锁 X1 支持指纹、密码、NFC、临时密码四种开锁方式，采用 C 级锁芯，"
        "续航最长 12 个月，支持与手机 App 联动远程查看开锁记录。"
        "指纹识别采用半导体活体识别，识别时间小于 0.5 秒。"
        "安装需门厚 40-110 毫米，支持标准国标锁体。",
    ),
    (
        "智能摄像头C2产品说明",
        "知物智能摄像头 C2 提供 2K 超清画质，支持 360 度全景巡航、人形侦测、"
        "移动侦测报警、双向语音通话与本地 SD 卡存储，也支持云存储。"
        "夜视距离最远 10 米，支持 Wi-Fi 6 联网。",
    ),
    (
        "智能音箱S3产品说明",
        "知物智能音箱 S3 内置语音助手，支持音乐播放、智能家居设备控制、闹钟与天气查询。"
        "支持蓝牙 5.3 与 Wi-Fi 双连接，内置四个麦克风阵列，支持远场唤醒。",
    ),
    (
        "退货退款政策",
        "自签收之日起 7 天内，商品未拆封、配件齐全可无理由退货；"
        "已拆封但存在质量问题的商品，15 天内可申请换货或退货。"
        "退款在商品寄回并验收入库后 3-5 个工作日内原路退回。"
        "已完成的订单若已过 15 天，原则上不支持无理由退款，质量问题除外。",
    ),
    (
        "安装与保修政策",
        "知物智能家居产品整机保修一年，主要部件保修三年。"
        "安装类产品（门锁、窗帘电机等）提供免费上门安装服务，安装费由厂商承担。"
        "保修期内非人为损坏免费维修，人为损坏按成本价收取配件费。",
    ),
]


def seed_database() -> None:
    settings = get_settings()
    init_db()
    db = get_session_factory()()
    try:
        demo = db.execute(
            select(User).where(User.username == "demo")
        ).scalar_one_or_none()
        if demo is None:
            demo = User(
                username="demo",
                phone="13800000000",
                password_hash=hash_password("demo123456"),
            )
            db.add(demo)
            db.commit()
            db.refresh(demo)

        if db.execute(select(Order).where(Order.user_id == demo.id)).first() is None:
            db.add_all(
                [
                    Order(
                        user_id=demo.id,
                        order_no="ZS20261106001",
                        product="知物智能门锁 X1",
                        amount=Decimal("1299.00"),
                        status="completed",
                    ),
                    Order(
                        user_id=demo.id,
                        order_no="ZS20261106002",
                        product="知物智能摄像头 C2",
                        amount=Decimal("399.00"),
                        status="shipped",
                    ),
                    Order(
                        user_id=demo.id,
                        order_no="ZS20261106003",
                        product="知物智能音箱 S3",
                        amount=Decimal("299.00"),
                        status="paid",
                    ),
                ]
            )
            db.add(
                Ticket(
                    user_id=demo.id,
                    category="报修",
                    description="门锁指纹识别不灵敏，需要上门检修",
                    status="open",
                )
            )
            db.commit()
    finally:
        db.close()

    for title, text in DEMO_KB:
        index_text(text, source=title)

    print(
        f"演示数据与知识库已就绪：账号 demo / demo123456，数据库 {settings.mysql_db}"
    )


if __name__ == "__main__":
    seed_database()
