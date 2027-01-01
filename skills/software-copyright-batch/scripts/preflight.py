"""Review the extracted deliverables against the independently supplied product spec."""

import hashlib
import json
import zipfile

from batch import (
    BLANK,
    FIELDS,
    INPUT_FIELDS,
    check_short_name,
    manual_sections,
    need,
    select,
)
from word_review import audit_documents


def audit_bundle(path, cfg, files, mode, proof):
    with zipfile.ZipFile(path) as z:
        prefix = z.namelist()[0].split("/")[0] + "/"

        def read(rel):
            return z.read(prefix + rel).decode("utf-8-sig")

        name, version = cfg["name"], cfg["version"]
        need(prefix == f"{name}_{version}/", "压缩包与项目名称版本不一致")
        entry = cfg["entry"]
        guide = read("00_请先阅读.txt")
        need(entry in guide and cfg["handoff"].strip() in guide, "未包含启动说明")
        folder = "03_中间材料/"
        receipt = json.loads(read(folder + "核对记录.json"))
        need(
            receipt["mode"] == mode
            and receipt["app"] == files
            and receipt["entry"] == entry,
            "核对记录不是本次产物",
        )
        variables = json.loads(read(folder + "权属与经办变量.json"))
        need(
            variables["登记字段"] == dict.fromkeys(BLANK, "")
            and isinstance(variables["著作权人"], list)
            and len(variables["著作权人"]) == 1
            and all(
                group and all(value == "" for value in group.values())
                for group in (*variables["著作权人"], variables["经办人"])
            ),
            "交接变量有填充值或结构异常",
        )
        need(
            receipt["checks"] == cfg["checks"]
            and receipt["title"] == f"{name} {version}",
            "核对记录和实测信息不符",
        )
        form = "01_登记材料（内部核对稿）/"
        info = read(form + "01_填表参考.txt").splitlines()[-len(FIELDS) :]
        parsed = dict(row.split("：", 1) for row in info)
        need(
            list(parsed) == FIELDS
            and parsed["软件全称"] == name
            and parsed["版本号"] == version,
            "填表字段或版本不符",
        )
        need(not any(parsed[k] for k in BLANK), "应保留权属与待核实字段为空")
        fields = cfg["fields"]
        check_short_name(name, fields.get("软件简称", ""))
        need(
            set(fields) <= INPUT_FIELDS
            and all(parsed[k] == str(fields.get(k, "")).strip() for k in INPUT_FIELDS),
            "参考信息和输入不符",
        )
        sources = {k: read("02_软件本体/" + k).splitlines() for k in cfg["source"]}
        need(
            int(parsed["源程序量"]) == sum(map(len, sources.values())),
            "运行源码行数不符",
        )
        parts, trace = select(sources, cfg["selection"])
        need(trace == receipt["source_map"], "代码来源清单不符")
        for label, _, lines in parts:
            need(
                read(folder + f"源程序_{label}.txt") == "\n".join(lines) + "\n",
                "交付源码与排版底稿不符",
            )
        if mode == "native":
            need(
                0 < receipt["word_manual_pages"] < 60,
                "手册需单独复核交存范围，暂不自动分卷",
            )
            actual = receipt["word_code_pages"]
            need(
                actual == [(len(p[2]) + 54) // 55 for p in parts]
                and parsed["页数"] == str(sum(actual)),
                "代码分页或填表页数不符",
            )
        else:
            need(not parsed["页数"], "无实测不得填写页数")
        manual = read(folder + "手册.md")
        need(
            manual.startswith(f"# {name} {version} 操作手册")
            and "【截图预留" not in manual,
            "手册标题不符或截图缺失",
        )
        chapters = cfg["manual"]["chapters"]
        need(len(chapters) == len(receipt["images"]), "图片和章节数量不符")
        need(
            receipt["chapters"] == [[c["title"], c["evidence"]] for c in chapters],
            "章节与源码索引不一致",
        )
        for k in ("intro", "features", "requirements", "faq", "glossary"):
            need(cfg["manual"][k] in manual, "手册缺少必要段落 " + k)
        for chapter, (image, want) in zip(chapters, receipt["images"].items()):
            need(
                chapter["body"] in manual
                and f"![{chapter['title']}]({image})" in manual
                and want == proof["images/" + chapter["image"]]
                and hashlib.sha256(z.read(prefix + folder + image)).hexdigest() == want,
                "图文核对失败",
            )
        if mode != "draft":
            sections = manual_sections(
                cfg["manual"], [proof["images/" + c["image"]] for c in chapters]
            )
            audit_documents(z, prefix, cfg, parts, sections)
        return dict(
            fields=len(parsed),
            source_files=len(sources),
            chapters=len(chapters),
            pages=receipt["word_code_pages"],
            manual_pages=receipt["word_manual_pages"],
            status="内部核对稿",
        )
