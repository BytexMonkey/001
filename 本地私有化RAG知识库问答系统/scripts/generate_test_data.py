"""批量生成虚拟测试文档（TXT / DOCX / PDF），用于压测与演示。

运行：
    conda run -n rag-kb python scripts/generate_test_data.py --txt 200 --docx 20 --pdf 10

文档内容为程序生成的虚构资料，仅用于测试系统可运行性，不代表任何真实制度。
"""
from __future__ import annotations

import argparse
import random
import re
from pathlib import Path

import docx
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
CJK_FONT = "/Library/Fonts/Arial Unicode.ttf"

# 随机数占位符对应的取值范围（#1# ~ #10#）
RANGES = [
    (1, 3), (2, 5), (5, 15), (100, 500), (1000, 5000),
    (100, 999), (10, 90), (3, 10), (9, 11), (1, 5),
]

DOMAINS: dict[str, list[tuple[str, list[str]]]] = {
    "制度": [
        ("考勤与请假", [
            "员工每日标准工作时间为 9:00 至 18:00，午休 1 小时。",
            "事假需提前 #1# 天在 OA 系统申请，经直属主管审批后生效。",
            "病假超过 #2# 天的，须附医院出具的病假证明。",
            "年假每满一年增加 1 天，上限 #3# 天。",
        ]),
        ("报销管理", [
            "因公产生的差旅、招待等费用应在发生后 #4# 天内提交报销单。",
            "单笔金额超过 #5# 元的报销，需要部门经理和财务总监双重审批。",
            "发票抬头必须为公司全称，否则不予报销。",
        ]),
        ("远程办公", [
            "经主管批准后，员工每周最多可远程办公 #2# 天。",
            "远程办公期间应保持即时通讯在线并及时响应消息。",
            "涉及保密项目的员工不得在家处理涉密资料。",
        ]),
        ("设备与账号", [
            "公司发放的设备仅用于工作用途，离职时应完整归还。",
            "所有账号密码应定期更换，不得转借他人使用。",
            "发现账号异常时应立即联系 IT 部门。",
        ]),
    ],
    "产品": [
        ("产品概述", [
            "本产品面向企业知识管理场景，支持多租户隔离和私有化部署。",
            "产品提供全文检索、向量检索和混合检索三种模式。",
        ]),
        ("部署方式", [
            "支持私有化部署和 SaaS 两种方式，私有化部署适合数据安全要求高的客户。",
            "SaaS 方式按月付费，无需自建服务器。",
        ]),
        ("服务器配置", [
            "建议至少 8 核 CPU、32GB 内存、100GB 可用磁盘。",
            "知识库文档超过 10 万条时，建议使用 GPU 加速检索。",
        ]),
        ("文档支持", [
            "支持 PDF、Word、TXT、Markdown、HTML 等格式，上传后自动解析并建立索引。",
            "支持增量导入，重复文档会自动去重。",
        ]),
    ],
    "技术": [
        ("系统架构", [
            "系统采用检索加生成的 RAG 架构，生成阶段使用本地大模型。",
            "向量化使用 bge-m3 中文模型，输出维度为 1024。",
        ]),
        ("检索性能", [
            "单次向量检索耗时通常在 #7# 毫秒以内。",
            "检索结果按相似度从高到低排序，默认返回 Top-#8# 条。",
        ]),
        ("安全设计", [
            "所有数据均保存在本地，不上传到任何外部服务。",
            "支持按文档来源设置访问权限，便于溯源和审计。",
        ]),
        ("可扩展性", [
            "向量库支持水平扩展，可将数据分片存储到多个节点。",
            "生成模型支持热切换，更换模型无需重启服务。",
        ]),
    ],
    "培训": [
        ("新员工入职", [
            "新员工应在入职当日完成账号开通、设备领取和保密协议签署。",
            "入职培训包括公司制度、信息安全和企业文化三个部分。",
        ]),
        ("信息安全", [
            "严禁将公司资料上传到个人网盘或第三方工具。",
            "收到可疑邮件或链接时应立即上报 IT 部门。",
        ]),
        ("工具使用", [
            "常用办公系统包括 OA、邮件、即时通讯和知识库。",
            "文件共享应使用公司指定的协作平台。",
        ]),
        ("应急响应", [
            "发现数据泄露或账号异常时，应第一时间断开网络并上报。",
            "信息安全事件处理流程见《信息安全管理办法》。",
        ]),
    ],
    "行政": [
        ("办公区域", [
            "办公时间为周一至周五 9:00 至 18:00，法定节假日正常休息。",
            "加班需提前申请，经批准后可按规定调休。",
        ]),
        ("会议与访客", [
            "会议室通过 OA 系统预订，每人每天最多预订 #1# 个时段。",
            "访客进入办公区须在前台登记并领取访客证。",
        ]),
        ("办公用品", [
            "办公用品按季度统一申请，由行政部统一采购。",
            "单次领用金额超过 #4# 元的，需部门负责人审批。",
        ]),
        ("车辆与出行", [
            "因公用车需提前一天在 OA 系统申请。",
            "市内交通费报销需提供行程单或发票。",
        ]),
    ],
    "财务": [
        ("费用报销", [
            "差旅费报销需附行程单、住宿发票和交通票据。",
            "业务招待费报销需注明招待对象、事由和人数。",
        ]),
        ("预算管理", [
            "各部门应在每年 #9# 月前提交下一年度预算。",
            "预算外支出需经总经理办公会审议。",
        ]),
        ("发票管理", [
            "电子发票和纸质发票具有同等效力，但电子发票只能报销一次。",
            "发票抬头错误或信息不完整的，不予报销。",
        ]),
        ("资金支付", [
            "付款申请审批通过后，财务部在 #10# 个工作日内完成支付。",
            "紧急付款可走加急流程，但需财务总监审批。",
        ]),
    ],
}


def _fill(text: str, rng: random.Random) -> str:
    def rep(m: re.Match) -> str:
        i = int(m.group(1))
        lo, hi = RANGES[i - 1]
        return str(rng.randint(lo, hi))
    return re.sub(r"#(\d)#", rep, text)


def gen_document(domain: str, idx: int, rng: random.Random, long: bool = False) -> dict:
    out = {"title": f"{domain}资料·第 {idx:04d} 号", "sections": []}
    if long:
        out["title"] += "·长文档"
        # 长文档：把该领域全部小节重复 3 遍并追加修订标记，制造足够长度以触发多切片
        for rep in range(3):
            for heading, paras in DOMAINS[domain]:
                body = [_fill(p, rng) for p in paras]
                if rep > 0:
                    body = [b + f"（第 {rep} 次修订）" for b in body]
                out["sections"].append((heading, body))
        return out
    sections = list(DOMAINS[domain])
    rng.shuffle(sections)
    picked = sections[: rng.randint(3, len(sections))]
    for heading, paras in picked:
        body = [_fill(p, rng) for p in paras[: rng.randint(2, len(paras))]]
        out["sections"].append((heading, body))
    return out


def _wrap_paras(doc: dict) -> list[str]:
    lines = [doc["title"]]
    for heading, paras in doc["sections"]:
        lines.append(heading)
        lines.extend(paras)
    return lines


def write_txt(path: Path, doc: dict) -> None:
    path.write_text("\n".join(_wrap_paras(doc)) + "\n", encoding="utf-8")


def write_docx(path: Path, doc: dict) -> None:
    d = docx.Document()
    d.add_heading(doc["title"], level=1)
    for heading, paras in doc["sections"]:
        d.add_heading(heading, level=2)
        for p in paras:
            d.add_paragraph(p)
    d.save(str(path))


def write_pdf(path: Path, doc: dict) -> None:
    pdfmetrics.registerFont(TTFont("CJK", CJK_FONT))

    def header_footer(canvas, pdf):
        canvas.saveState()
        canvas.setFont("CJK", 10)
        canvas.drawString(60, A4[1] - 30, "内部资料·请勿外传")
        canvas.drawCentredString(A4[0] / 2, 30, f"第 {pdf.page} 页")
        canvas.restoreState()

    pdf = SimpleDocTemplate(str(path), pagesize=A4)
    style = ParagraphStyle("cn", fontName="CJK", fontSize=12, leading=18, wordWrap="CJK")
    story = [Paragraph(doc["title"], style)]
    for heading, paras in doc["sections"]:
        story.append(Paragraph(heading, style))
        story.extend(Paragraph(p, style) for p in paras)
    pdf.build(story, onFirstPage=header_footer, onLaterPages=header_footer)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--txt", type=int, default=200)
    ap.add_argument("--docx", type=int, default=20)
    ap.add_argument("--pdf", type=int, default=10)
    ap.add_argument("--long", type=int, default=0)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    RAW.mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed)
    domains = list(DOMAINS)
    count = 0
    for i in range(args.txt):
        d = gen_document(rng.choice(domains), i + 1, rng)
        write_txt(RAW / f"{d['title'].replace('资料·第 ', '_').replace(' 号', '')}.txt", d)
        count += 1
    for i in range(args.docx):
        d = gen_document(rng.choice(domains), i + 1, rng)
        write_docx(RAW / f"{d['title'].replace('资料·第 ', '_文档_').replace(' 号', '')}.docx", d)
        count += 1
    for i in range(args.pdf):
        d = gen_document(rng.choice(domains), i + 1, rng)
        write_pdf(RAW / f"{d['title'].replace('资料·第 ', '_手册_').replace(' 号', '')}.pdf", d)
        count += 1
    for i in range(args.long):
        d = gen_document(rng.choice(domains), 9000 + i, rng, long=True)
        write_txt(RAW / f"{d['title'].replace('资料·第 ', '_长文_').replace(' 号', '').replace('·长文档', '')}.txt", d)
        count += 1
    print(f"已生成 {count} 个文档 -> {RAW}")


if __name__ == "__main__":
    main()
