"""Search the local design bibliography. Only a reader opening a link goes online."""

import json
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

TOPICS = {
    "按钮与命令": (
        "把两处作用相同的命令合并。把对象和结果写在动词旁，保留窄窗里最常用的动作。",
        "用未选择、可提交、写入中、失败、完成五种状态试一次，检查重复提交与撤销。",
    ),
    "表单与反馈": (
        "按填写顺序把单位、范围和示例放回字段边。让历史有效值与尚未提交的输入分开。",
        "输入超限值后保留内容和上一笔结果，改正后只更新对应对象。",
    ),
    "列表与表格": (
        "让识别对象的列稳定，数量右对齐，变化量共用比例尺。批量操作靠近已选范围。",
        "同名两行排序后再操作，复查选中对象和未选邻项。窄窗仍要看得到原值与变更。",
    ),
    "布局与导航": (
        "先让整张原件和当前动作共享视口。低频导航收进菜单，连续处理时才常驻队列。",
        "试一条超过一行的中文标题。缩窄后不横向找主动作，调宽后保留选择和输入。",
    ),
    "文字与层级": (
        "从真实中文表头、最长对象名和包含负号的小数开始试排。把范围写进读数，减掉重复标题。",
        "去掉强调色后，让另一人指出当前对象、单项变化和整体结果各在哪里。",
    ),
    "色彩与图标": (
        "让主操作、选中、不可用、警告各有形状或文字线索。只在成组且含义熟悉的命令上省略文字。",
        "检查灰度、深浅两种背景及高对比。不要让外壳配色改变被评作品的原始证据。",
    ),
    "动态与可达性": (
        "动效只解释变化来自哪里、操作作用于谁。避免重排时让另一行接替当前焦点。",
        "减弱动效后复查状态。用代码核对顺序和可用性，单列未验证的系统交互。",
    ),
    "设计流程": (
        "从任务结果反推工作区。用同一批内容比较两种动作顺序，淘汰更容易读错的一种。",
        "藏起品牌、颜色和装饰后再看，说明哪一步少找了一次、哪个误判被避免。",
    ),
}
ARTICLES = {"优设", "Smashing Magazine"}
ORIGINS = {
    "优设": "www.uisdc.com",
    "Smashing Magazine": "www.smashingmagazine.com",
    "Windows": "MicrosoftDocs/windows-dev-docs",
    "Ant Design": "ant-design/ant-design",
    "Carbon": "carbon-design-system/carbon-website",
    "Semi Design": "DouyinFE/semi-design",
    "Arco Design": "arco-design/arco-design",
    "GOV.UK": "alphagov/govuk-design-system",
}
INDEX = Path(__file__).resolve().parents[1] / "assets" / "design-sources.json"


def entries():
    rows = json.loads(INDEX.read_text("utf-8"))
    seen = set()
    for topic, source, title, link in rows:
        url = urlsplit(link)
        prefix = ORIGINS.get(source)
        if source in ARTICLES:
            valid = url.netloc == prefix
        else:
            valid = (
                prefix
                and url.netloc == "github.com"
                and url.path.startswith(f"/{prefix}/blob/")
            )
        if not (
            valid
            and url.scheme == "https"
            and topic in TOPICS
            and title.strip()
            and link not in seen
        ):
            raise ValueError("设计索引包含无效来源、重复链接或空标题")
        seen.add(link)
    return rows


def find(text="", source="", limit=8):
    """Interleave publications, so one component library cannot fill the first page."""
    terms = text.casefold().split()
    buckets = {}
    for row in entries():
        topic, author, title, _ = row
        if source and author != source:
            continue
        plain = f"{topic} {author} {title}".casefold()
        if all(term in plain for term in terms):
            buckets.setdefault(author, []).append(row)
    for bucket in buckets.values():
        bucket.sort(key=lambda row: -sum(t in row[2].casefold() for t in terms))
    out = []
    while any(buckets.values()) and len(out) < limit:
        for key in ORIGINS:
            if buckets.get(key):
                out.append(buckets[key].pop(0))
    return out[:limit]


def attach(commands):
    cmd = commands.add_parser("library", help="查离线设计文章与规范索引，不发网络请求")
    cmd.add_argument("query", nargs="?", default="", help="主题或标题关键词，用空格组合")
    cmd.add_argument("--source", choices=ORIGINS)
    cmd.add_argument("--limit", type=int, choices=range(1, 41), metavar="1..40", default=8)
    cmd.add_argument("--json", action="store_true")


def run(args):
    hits = find(args.query, args.source, args.limit)
    subjects = {r[0]: TOPICS[r[0]] for r in hits}
    if args.json:
        print(json.dumps(dict(topics=subjects, matches=hits), ensure_ascii=False, indent=2))
    elif not hits:
        print("未找到。可改用", "、".join(TOPICS))
    else:
        print("按题目检索。采用具体做法前打开原文核对版本、使用环境和适用边界。")
        for topic, guidance in list(subjects.items())[:2]:
            print(topic, *guidance)
        for topic, author, title, url in hits:
            print(f"{author}　{title}　{url}")
    return 0


def bookshelf():
    rows = entries()
    counts = Counter(r[0] for r in rows)
    articles = sum(r[1] in ARTICLES for r in rows)
    sources = "".join(f"<option>{escape(k)}</option>" for k in ORIGINS)
    menu = "".join(f'<option value="{k}">{k}　{counts[k]}</option>' for k in TOPICS)
    packed = escape(json.dumps({"rows": rows, "topics": TOPICS}, ensure_ascii=False))
    return f"""
    <div class="spread">
    <div class="deck-title"><div><p>按主题查做法</p><h1>设计资料索引</h1></div>
    <span>{articles} 篇设计文章　·　{len(rows) - articles} 篇规范与组件指南</span></div>
    <div class="catalog"><div class="lookup">
    <input type="search" id="query" placeholder="搜索标题或主题，如「表格」" aria-label="搜索资料">
    <select id="subject" aria-label="主题"><option value="">全部主题</option>{menu}</select>
    <select id="publication" aria-label="来源"><option value="">全部来源</option>{sources}</select></div>
    <div id="suggestion"></div><div class="page-nav"><p id="matches" role="status"></p>
    <button type="button" id="prev">上一页</button><button type="button" id="next">下一页</button></div>
    <div id="papers"></div>
    <template id="reading">{packed}</template>
    <noscript>浏览器未启用脚本。可用 flow.py library 按关键词查询。</noscript>
    <p class="index-note">按主题精简或翻译题名。检索在本地完成，点击条目联网查看原文。建议结合任务核实平台与版本。</p></div></div>"""
