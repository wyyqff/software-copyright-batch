"""Local batch manager. Build only explicitly listed projects and files."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import unicodedata
import zipfile

from documents import render, ordinal

SKIP = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "node_modules",
    "build",
    "dist",
    "target",
    "vendor",
    "__pycache__",
    "out",
    ".idea",
    "交付",
    "软件著作权申请资料",
}
BINARY = {
    ".exe",
    ".dll",
    ".so",
    ".dylib",
    ".jar",
    ".woff",
    ".woff2",
    ".ttf",
    ".ico",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".pdf",
    ".docx",
    ".xlsx",
    ".mp4",
}
TEXT_DOCS = {".md", ".rst", ".txt", ".csv", ".json", ".toml", ".ini", ".yaml", ".yml"}
BLOCK = {
    ".key",
    ".pem",
    ".p12",
    ".pfx",
    ".db",
    ".sqlite",
    ".sqlite3",
    ".log",
    ".pyc",
    ".bak",
    ".zybackup",
    ".zip",
    ".rar",
    ".7z",
    ".tar",
    ".gz",
    ".env",
}
RESERVED = re.compile(r"^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)", re.I)
FIELDS = [
    "软件全称",
    "软件简称",
    "版本号",
    "软件分类",
    "开发完成日期",
    "开发方式",
    "软件说明",
    "发表状态",
    "首次发表日期",
    "著作权人",
    "权利范围",
    "权利取得方式",
    "开发的硬件环境",
    "运行的硬件环境",
    "开发该软件的操作系统",
    "软件开发环境 / 开发工具",
    "该软件的运行平台 / 操作系统",
    "软件运行支撑环境 / 支持软件",
    "编程语言",
    "源程序量",
    "开发目的",
    "面向领域 / 行业",
    "软件的主要功能",
    "软件的技术特点",
    "页数",
]
BLANK = FIELDS[4:12]
INPUT_FIELDS = set(FIELDS) - set(BLANK) - {"软件全称", "版本号", "页数", "源程序量"}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def check_short_name(name, short):
    """Treat cosmetic spacing or letter width changes as the same full name."""

    def comparable(value):
        return "".join(unicodedata.normalize("NFKC", value).casefold().split())

    need(isinstance(short, str), "软件简称应为文字，没有简称请留空")
    need(
        comparable(short) not in {"无", comparable(name)},
        "软件简称不能填“无”或与全称相同，没有简称请留空",
    )


def clean(s):
    need(
        isinstance(s, str)
        and s.strip() == s
        and 0 < len(s) <= 110
        and s[-1] != "."
        and not re.search(r'[\\/:*?"<>|\x00-\x1f]', s)
        and not RESERVED.match(s),
        f"无效路径段 {s!r}",
    )
    return s


def slug(s):
    need(
        re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", s or ""),
        "项目 ID 须为小写英文、数字、下划线或短横线",
    )
    return clean(s)


def link(p):
    return p.is_symlink() or bool(
        getattr(p.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def checked(root, key):
    need(isinstance(key, str), "文件路径必须是字符串")
    p = root
    for part in key.split("/"):
        clean(part)
        low = part.casefold()
        need(
            low not in SKIP
            and not low.startswith(
                (
                    ".env",
                    ".git",
                    "id_rsa",
                    "id_ed25519",
                    ".aws",
                    ".ssh",
                    "credentials.",
                    "secrets.",
                )
            )
            and Path(low).suffix not in BLOCK
            and low not in {".npmrc", ".netrc", "desktop.ini", ".ds_store"},
            f"禁止打包 {key}",
        )
        p = p / part
        need(not link(p), f"禁止链接或目录联接 {key}")
    need(
        p.is_file() and p.resolve().is_relative_to(root.resolve()),
        f"文件不在项目内 {key}",
    )
    return p


def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def save(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", dir=p.parent, encoding="utf-8", delete=False
    ) as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(f.name, p)


def script_digest(name):
    # Git may check out LF or CRLF; only normalize tool code, never product files.
    return hashlib.sha256(
        Path(__file__).with_name(name).read_text(encoding="utf8").encode()
    ).hexdigest()


def build_signature(cfg, hashes, photos, mode):
    """Keep the V3 fingerprint format. Photo keys are the packed chapter paths."""
    engine = {name: script_digest(name) for name in ("batch.py", "documents.py")}
    return hashlib.sha256(
        json.dumps(
            [engine, mode, cfg, hashes, photos], sort_keys=True, ensure_ascii=False
        ).encode()
    ).hexdigest()


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for part in iter(lambda: f.read(1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()


@contextmanager
def writer(directory):
    """OS releases the advisory lock if the Python process dies."""
    path = directory / ".scb-write.lock"
    need(
        not path.is_symlink() and (not path.exists() or not link(path)),
        "锁文件不能是链接",
    )
    with path.open("a+b") as f:
        try:
            if os.name == "nt":
                import msvcrt

                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError("该工作区正在写入，请在当前任务完成后重试") from exc
        yield


def previous(state, dest):
    """Accept an interrupted publication only if its intended ZIP is on disk."""
    record = load(state) if state.exists() else {}
    intent = state.with_suffix(".pending.json")
    if intent.exists():
        need(not link(intent), "写入记录不能是链接")
        pending = load(intent)
        if (
            pending["name"] == dest.name
            and dest.is_file()
            and not link(dest)
            and digest(dest) == pending["state"]["zip_sha256"]
        ):
            verify(dest)
            return pending["state"]
    return record


def publish(staged, dest, state, metadata, prior, save_record):
    intent = state.with_suffix(".pending.json")
    save(intent, dict(name=dest.name, state=metadata))
    need(
        not dest.is_symlink()
        and (
            (prior is None and not dest.exists())
            or (
                prior is not None
                and dest.is_file()
                and not link(dest)
                and digest(dest) == prior
            )
        ),
        "发布期间目标文件发生变化，拒绝覆盖",
    )
    os.replace(staged, dest)
    save_record(state, metadata)
    intent.unlink(missing_ok=True)


def inventory(root):
    """Discovery only. Unknown readable text is visible, never auto-selected."""
    need(root.is_dir(), "项目目录不存在")
    found = {"文档或配置": [], "程序候选": [], "无法判定": [], "程序入口候选": []}
    for current, dirs, files in os.walk(root):
        base = Path(current)
        dirs[:] = sorted(
            x
            for x in dirs
            if not x.startswith(".")
            and x.lower() not in SKIP
            and not link(base / x)
            and not (x.casefold() == "runtime" and (base / x / "python.exe").is_file())
        )
        for f in sorted(files):
            key = (base / f).relative_to(root).as_posix()
            try:
                p = checked(root, key)
                ext = p.suffix.lower()
                if ext in {
                    ".exe",
                    ".appimage",
                    ".msi",
                    ".apk",
                    ".cmd",
                    ".bat",
                    ".sh",
                    ".html",
                    ".htm",
                }:
                    found["程序入口候选"].append(key)
                if ext in TEXT_DOCS | {".pdf", ".docx", ".odt", ".doc", ".wps"}:
                    found["文档或配置"].append(key)
                elif ext not in BINARY and not f.endswith(
                    (".min.js", ".map", ".lock", ".min.css")
                ):
                    if p.stat().st_size > 2_000_000:
                        found["无法判定"].append(key)
                    else:
                        s = p.read_text(encoding="utf-8-sig")
                        if s.strip() and "\x00" not in s:
                            found["程序候选"].append(key)
            except UnicodeDecodeError:
                found["无法判定"].append(key)
            except (OSError, ValueError):
                continue
    return found


def init(args):
    root = args.root.resolve(strict=True)
    case = args.work.resolve() / "cases" / slug(args.id)
    need(
        not case.is_relative_to(root) and not root.is_relative_to(args.work.resolve()),
        "工作区与项目根目录应分开",
    )
    need(not case.parent.exists() or not link(case.parent), "cases 目录不能是链接")
    data = inventory(root)
    print("候选入口 SHA-256", {k: digest(root / k) for k in data["程序入口候选"]})
    cfg = {
        "name": clean(args.name),
        "version": clean(args.version),
        "root": str(root),
        "entry": "",
        "runtime": [],
        "source": [],
        "selection": [],
        "fields": {
            k: "" for k in FIELDS[1:4] + FIELDS[12:19] + FIELDS[20:24] if k != "版本号"
        },
        "checks": {
            "tested_build_sha256": "",
            "smoke_test": "",
            "rule_review": "",
            "development_record": "",
            "reviewer_notes": "",
        },
        "manual": {
            "intro": "",
            "features": "",
            "requirements": "",
            "chapters": [{"title": "", "body": "", "image": "01.png", "evidence": ""}],
            "faq": "",
            "glossary": "",
        },
    }
    case.mkdir(exist_ok=False, parents=True)
    (case / "images").mkdir()
    save(case / "project.json", cfg)
    save(case / "inventory.json", data)
    print(f"已建立 {case}，发现 {len(data['程序候选'])} 个候选文件。")


def wrap(s, columns=90):
    line = ""
    width = 0
    for ch in s.expandtabs(4):
        size = (
            0
            if unicodedata.combining(ch)
            else (2 if unicodedata.east_asian_width(ch) in "WF" else 1)
        )
        if width + size > columns:
            yield line
            line, width = "", 0
        line += ch
        width += size
    if line:
        yield line


def select(source, keys):
    need(
        keys and len(set(keys)) == len(keys) and set(keys) <= source.keys(),
        "选取列表重复、为空或超出运行源码范围",
    )
    lines = []
    trace = []
    for k in keys:
        first = len(lines) + 1
        for row in source[k]:
            if row.strip():
                lines.extend(wrap(row))
        need(len(lines) >= first, f"空文件 {k}")
        trace.append(
            {
                "path": k,
                "source_lines": len(source[k]),
                "start": first,
                "end": len(lines),
            }
        )
    if len(lines) < 3300:
        need(
            set(keys) == source.keys(),
            "排版行不足两个满卷，须将剩余运行源码纳入选择或核对范围",
        )
        if len(lines) > 59 * 55:
            return [("前30页", 1, lines[:1650]), ("后30页", 31, lines[1650:])], trace
        return [("全部", 1, lines)], trace
    return [("前30页", 1, lines[:1650]), ("后30页", 31, lines[-1650:])], trace


def images_for(case, manual, selected):
    from PIL import Image, ImageStat

    need(manual["chapters"], "没有操作章节")
    seen = set()
    results = []
    for i, item in enumerate(manual["chapters"], 1):
        need(item["evidence"] in selected, f"章节 {i} 的证据须对应运行源码文件")
        need(
            item["title"].strip() and item["body"].strip(), f"章节 {i} 缺少实际操作内容"
        )
        p = checked(case, "images/" + item["image"])
        with Image.open(p) as im:
            need(
                im.format in {"PNG", "JPEG"}
                and min(im.size) >= 300
                and max(im.size) >= 600
                and im.width * im.height <= 40_000_000,
                f"截图分辨率或格式不合适 {p.name}",
            )
            gray = im.convert("L")
            need(ImageStat.Stat(gray).stddev[0] > 2.0, f"疑似空白截图 {p.name}")
            key = hashlib.sha256(im.convert("RGB").tobytes()).digest()
            need(key not in seen, f"截图与其他章节完全相同 {p.name}")
            seen.add(key)
            results.append(
                (
                    p,
                    f"images/{i:02d}." + ("png" if im.format == "PNG" else "jpg"),
                    im.width,
                    im.height,
                )
            )
    return results


def manual_sections(manual, pictures):
    sections = []
    for name, key in [
        ("使用说明", "intro"),
        ("功能特点", "features"),
        ("运行条件", "requirements"),
    ]:
        sections.append((name, manual[key], None))
    for chapter, shot in zip(manual["chapters"], pictures):
        sections.append((chapter["title"], chapter["body"], shot))
    sections.extend(
        [("常见问题", manual["faq"], None), ("术语表", manual["glossary"], None)]
    )
    need(
        all(isinstance(s, str) and s.strip() for _, s, _ in sections), "手册段落不完整"
    )
    return sections


def one(case, work, mode, force):
    need(case.is_dir() and not link(case), "缺少独立项目目录")
    with writer(case):
        folder = {"draft": "草稿包", "word": "待核页", "native": "交付"}[mode]
        dest = work / folder / (slug(case.name) + ".zip")
        need(
            not dest.parent.is_symlink()
            and (not dest.parent.exists() or not link(dest.parent))
            and not dest.is_symlink()
            and (not dest.exists() or not link(dest)),
            "输出位置不能是链接",
        )
        state = case / (mode + ".json")
        need(
            not state.is_symlink() and (not state.exists() or not link(state)),
            "构建回执不能是链接",
        )
        old = previous(state, dest)
        need(isinstance(old, dict), "构建回执无效")
        # Retain the prior digest for overwrite protection, even after a failed
        # force rebuild. Only a newly published intent may supersede this attempt.
        if old:
            save(state, dict(old, status="pending"))
            intent = state.with_suffix(".pending.json")
            if (
                intent.exists()
                and dest.is_file()
                and old.get("zip_sha256") == digest(dest)
            ):
                intent.unlink()
        try:
            return _one(case, work, mode, force, dest, old)
        except Exception:
            save(state, dict(old, status="blocked"))
            raise


def check_handoff(cfg):
    """Prevent accidentally embedding a local user profile or unresolved draft tokens."""
    for field in ("manual", "fields", "checks", "handoff"):
        if field not in cfg:
            continue

        def leaves(value):
            if isinstance(value, dict):
                for child in value.values():
                    yield from leaves(child)
            elif isinstance(value, list):
                for child in value:
                    yield from leaves(child)
            elif isinstance(value, str):
                yield value

        for value in leaves(cfg[field]):
            need(
                not re.search(
                    r"(?i)(?:[a-z]:[/\\]users[/\\]|/(?:home|Users)/)[^/\\\s]+[/\\]",
                    value,
                ),
                f"{field} 可能含个人目录，改用相对位置或通用路径",
            )
            need(
                not re.search(
                    r"【截图预留|【待填写】|\{\{(?:著作权人|填写姓名|软件名称|版本号)\}\}",
                    value,
                ),
                f"{field} 存在未处理的模板文字",
            )


def _one(case, work, mode, force, dest, old):
    ident = case.name
    need(not link(case) and not link(case / "project.json"), "项目配置不能是链接")
    cfg = load(case / "project.json")
    check_handoff(cfg)
    name, version = clean(cfg["name"]), clean(cfg["version"])
    title = f"{name} {version}"
    root = Path(cfg["root"]).resolve(strict=True)
    need(
        not work.is_relative_to(root) and not root.is_relative_to(work),
        "项目与工作区重叠",
    )
    need(
        cfg["entry"] and cfg["source"] and cfg["selection"],
        "需完成开发或指定程序入口、运行源码及选取顺序",
    )
    keys = [*cfg["runtime"], *cfg["source"]]
    if cfg["entry"] not in cfg["source"]:
        keys.insert(0, cfg["entry"])
    need(
        len(set(k.casefold() for k in keys)) == len(keys),
        "请移除重复文件，运行资源和源码分开列出",
    )
    paths = {k: checked(root, k) for k in keys}
    hashes = {k: digest(p) for k, p in paths.items()}
    source = {}
    for key in cfg["source"]:
        p = paths[key]
        need(p.stat().st_size <= 8_000_000, "单个源码文件超过 8 MB，先核实是否构建产物")
        s = p.read_text(encoding="utf-8-sig")
        need("\0" not in s and s.strip(), f"二进制或空源码 {key}")
        source[key] = s.splitlines()
    parts, trace = select(source, cfg["selection"])
    checks = cfg["checks"]
    need(
        checks["tested_build_sha256"] == hashes[cfg["entry"]],
        "当前入口与实测文件指纹不一致，请重新实测",
    )
    for key in ("smoke_test", "rule_review", "development_record"):
        need(checks[key].strip(), f"缺少核对记录 {key}")
    manual = cfg["manual"]
    pics = images_for(case, manual, source)
    sections = manual_sections(manual, pics)
    photos = {rel: digest(p) for p, rel, _, _ in pics}
    need(
        not set(cfg["fields"]).intersection(BLANK),
        "权属与日期保留为空，实际身份信息应与工具配置分开保存",
    )
    need(
        set(cfg["fields"]) <= INPUT_FIELDS,
        "未知字段或覆盖自动计算的字段",
    )
    check_short_name(name, cfg["fields"].get("软件简称", ""))
    fields = {k: str(cfg["fields"].get(k, "")).strip() for k in FIELDS}
    fields.update(dict.fromkeys(BLANK, ""))
    fields.update(
        {
            "软件全称": name,
            "版本号": version,
            "源程序量": str(sum(map(len, source.values()))),
        }
    )
    need(
        not any(("\r" in v or "\n" in v) for v in fields.values()), "填表字段请使用单行"
    )
    need(
        500 <= len("".join(fields["软件的主要功能"].split())) <= 1300,
        "请核对主要功能说明，当前模板要求 500–1300 个非空白字符",
    )
    need(len(fields["编程语言"]) <= 120, "编程语言描述超过 120 字")
    need(0 < len(fields["软件的技术特点"]) <= 100, "技术特点须为 1–100 字")
    for k in FIELDS[12:18] + FIELDS[20:22]:
        need(len(fields[k]) <= 50, f"{k} 超过 50 字")
    need(
        all(fields[k] for k in ["软件分类", "编程语言", "开发目的", "面向领域 / 行业"]),
        "缺少分类、语言、目的或行业",
    )
    signature = build_signature(cfg, hashes, photos, mode)
    dest.parent.mkdir(exist_ok=True)
    need(not link(dest.parent) and not dest.is_symlink(), "输出位置不能是链接")
    state = case / (mode + ".json")
    if not dest.exists():
        old = {}
    else:
        need(
            old.get("zip_sha256") == digest(dest),
            "已有未登记或被修改的同名包，先另存并核对",
        )
        if (
            not force
            and old.get("status", "verified") == "verified"
            and old.get("fingerprint") == signature
        ):
            verify(dest)
            save(state, dict(old, status="verified"))
            return "unchanged", str(dest)
    with tempfile.TemporaryDirectory(dir=case) as tmp:
        wd = Path(tmp)
        archive = wd / "delivery.zip"
        pages = []
        codefiles = []
        manual_pages = None
        if mode != "draft":
            codefiles, pages, manual_pages = render(
                wd, title, parts, sections, strict=(mode == "native")
            )
        fields["页数"] = str(sum(pages)) if pages and all(pages) else ""
        prefix = clean(f"{name if cfg.get('handoff') else ident}_{version}") + "/"
        form = "01_登记材料（内部核对稿）/"
        app = "02_软件本体/"
        mid = "03_中间材料/"
        with zipfile.ZipFile(
            archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6
        ) as z:
            attachments = {}

            def write(key, raw):
                attachments[key] = hashlib.sha256(raw).hexdigest()
                z.writestr(prefix + key, raw)

            def note(key, s):
                write(key, s.encode("utf-8-sig"))

            def record(key, obj):
                write(key, json.dumps(obj, ensure_ascii=False, indent=2).encode())

            if cfg.get("handoff"):
                note(
                    "00_请先阅读.txt",
                    f"{title}\n\n"
                    + f"解压整个文件夹，在「02_软件本体」中打开「{cfg['entry']}」。\n"
                    + cfg["handoff"].strip()
                    + "\n\n"
                    + "01　登记材料为内部核对稿，未签章，不可直接提交。"
                    + {
                        "draft": "本包仅含底稿，未生成 Word。",
                        "word": "Word 未实测分页。",
                        "native": "已核对源程序 Word 总页数，仍需逐页复核。",
                    }[mode]
                    + "\n02　软件本体包含启动文件、源码及所需资源。移动时请保留目录结构。"
                    + "\n03　中间材料含原始截图、操作手册底稿与空白权属变量。仅供授权交接，请勿将整包上传至登记平台。"
                    + "\n\n开发记录　"
                    + checks["development_record"]
                    + "\n登记核对　"
                    + checks["rule_review"]
                    + "\n请核实权属、日期、开发方式和当期签章要求。无法如实作出的声明请勿签署。\n",
                )
            note(
                form + "01_填表参考.txt",
                "内部核对稿，非签署件。请核实开发过程、申报要求及权属。\n"
                + "开发记录："
                + checks["development_record"]
                + "\n\n"
                + "\n".join(k + "：" + v.replace("\n", " ") for k, v in fields.items()),
            )
            for doc in codefiles:
                write(form + doc.name, doc.read_bytes())
            for key, path in paths.items():
                z.write(path, prefix + app + key)
            record(
                mid + "权属与经办变量.json",
                {
                    "登记字段": dict.fromkeys(BLANK, ""),
                    "著作权人": [
                        dict.fromkeys(
                            (
                                "姓名或名称",
                                "主体类型",
                                "证件类型",
                                "号码",
                                "国家或地区",
                                "省市",
                                "权属依据",
                            ),
                            "",
                        )
                    ],
                    "经办人": dict.fromkeys(
                        ("姓名", "联系邮箱", "联系电话", "授权依据"), ""
                    ),
                },
            )
            content = f"# {title} 操作手册（内部核对稿）\n"
            for i, (section, body, image) in enumerate(sections, 1):
                content += f"\n## {ordinal(i)}、{section}\n\n{body}\n"
                if image:
                    z.write(image[0], prefix + mid + image[1])
                    content += f"\n![{section}]({image[1]})\n"
            note(mid + "手册.md", content)
            for label, _, rows in parts:
                note(mid + f"源程序_{label}.txt", "\n".join(rows) + "\n")
            record(
                mid + "核对记录.json",
                {
                    "title": title,
                    "mode": mode,
                    "checks": checks,
                    "attachments": attachments,
                    "entry": cfg["entry"],
                    "source_line_count": int(fields["源程序量"]),
                    "word_code_pages": pages,
                    "word_manual_pages": manual_pages,
                    "source_map": trace,
                    "app": hashes,
                    "images": photos,
                    "chapters": [
                        [x["title"], x["evidence"]] for x in manual["chapters"]
                    ],
                },
            )
        verify(archive)
        need(
            all(digest(p) == hashes[k] for k, p in paths.items()),
            "打包时输入发生变化，请重新运行",
        )
        need(
            all(digest(p) == photos[key] for p, key, _, _ in pics)
            and cfg == load(case / "project.json"),
            "截图或配置已变化",
        )
        need(
            (dest.exists() and digest(dest) == old.get("zip_sha256"))
            if old
            else not dest.exists(),
            "构建期间交付目录发生变化，请先核实",
        )
        next_state = {
            "status": "verified",
            "fingerprint": signature,
            "zip_sha256": digest(archive),
            "version": version,
        }
        publish(archive, dest, state, next_state, old.get("zip_sha256"), save)
    return "built", str(dest)


def verify(file):
    with zipfile.ZipFile(file) as z:
        names = z.namelist()
        need(len(names) == len(set(k.casefold() for k in names)), "重复文件名")
        for n in names:
            for part in n.split("/"):
                clean(part)
        need(z.testzip() is None, "ZIP 校验失败")
        records = [k for k in names if k.endswith("/03_中间材料/核对记录.json")]
        need(len(records) == 1, "缺少唯一核对记录")
        record = json.loads(z.read(records[0]))
        root = records[0].split("/")[0] + "/"
        need(all(k.startswith(root) for k in names), "压缩包根目录不唯一")
        need(record["entry"] in record["app"], "找不到程序入口")
        expected = {records[0]}
        for group, folder in [
            ("app", "02_软件本体/"),
            ("images", "03_中间材料/"),
            ("attachments", ""),
        ]:
            for key, want in record[group].items():
                expected.add(root + folder + key)
                with z.open(root + folder + key) as f:
                    h = hashlib.sha256()
                    for data in iter(lambda: f.read(1024 * 1024), b""):
                        h.update(data)
                    need(h.hexdigest() == want, f"内容不符 {key}")
        need(set(names) == expected, "ZIP 中存在未列入交接清单的文件")
        if record["mode"] != "draft":
            docs = [
                k for k in names if k.startswith(root + "01_") and k.endswith(".docx")
            ]
            need(len(docs) == 1 + len(record["word_code_pages"]), "Word 文件数量不符")
    return record["title"]


def run(args):
    work = args.work.resolve()
    home = work / "cases"
    need(home.is_dir() and not link(home), "没有可用项目，请先 init")
    ids = args.only or sorted(p.name for p in home.iterdir() if p.is_dir())
    need(ids and len(ids) == len(set(ids)), "没有项目或重复指定 ID")
    rows = []
    for ident in ids:
        try:
            case = home / slug(ident)
            status, msg = one(case, work, args.mode, args.force)
        except Exception as exc:
            status, msg = "blocked", str(exc)
        rows.append(dict(project=ident, status=status, detail=msg))
        print(ident, status, msg, flush=True)
    save(work / "last-run.json", rows)
    return int(any(row["status"] == "blocked" for row in rows))


def plan(root):
    need(root.is_dir(), "找不到项目父目录")
    results = []
    workspace = any((root / "plans").glob("*/brief.json"))
    for folder in sorted(root.iterdir()):
        if (
            not folder.is_dir()
            or link(folder)
            or folder.name.startswith(".")
            or (workspace and folder.name in {"plans", "batch", "outputs"})
            or any((folder / "plans").glob("*/brief.json"))
            or folder.name.lower() in SKIP | {"草稿包", "待核页"}
            or (folder / "skills/software-copyright-batch/SKILL.md").is_file()
            or (folder / "software-copyright-batch/SKILL.md").is_file()
            or (
                folder.name == "software-copyright-batch"
                and (folder / "SKILL.md").is_file()
            )
            or any((folder / "cases").glob("*/project.json"))
        ):
            continue
        data = inventory(folder)
        if data["程序入口候选"]:
            task = "核实版本与运行入口"
        elif data["程序候选"]:
            task = "审查项目并构建"
        elif data["文档或配置"]:
            task = "核对需求，尚无可识别的程序"
        else:
            task = "需人工判断"
        results.append(
            {
                "目录": folder.name,
                "下一步建议": task,
                "源码候选数": len(data["程序候选"]),
                "文档数": len(data["文档或配置"]),
                "程序入口候选": data["程序入口候选"],
            }
        )
    return results


def main():
    cli = argparse.ArgumentParser(
        description="软著项目批量交接工具，仅在本机生成核对材料"
    )
    commands = cli.add_subparsers(dest="cmd", required=True)
    queue = commands.add_parser("plan", help="只读盘点父目录中的各项目，输出下一步建议")
    queue.add_argument("root", type=Path)
    scan = commands.add_parser("scan", help="列出单个项目的候选文件")
    scan.add_argument("root", type=Path)
    start = commands.add_parser("init", help="为一个项目建立独立工作目录")
    start.add_argument("work", type=Path)
    start.add_argument("--id", required=True)
    start.add_argument("--root", type=Path, required=True)
    start.add_argument("--name", required=True)
    start.add_argument("--version", required=True)
    build = commands.add_parser(
        "build", help="按项目串行生成，某一项失败时继续处理其余项目"
    )
    build.add_argument("work", type=Path)
    build.add_argument(
        "--only", nargs="+", help="仅运行指定 ID，默认处理全部已登记项目"
    )
    build.add_argument(
        "--mode",
        choices=["draft", "word", "native"],
        default="native",
        help="底稿包、OfficeCLI 核对版、要求 Word 实测页数",
    )
    build.add_argument(
        "--force", action="store_true", help="重建可验证为本工具所产出的包"
    )
    check = commands.add_parser("verify", help="重读包内 CRC、入口资源和截图哈希")
    check.add_argument("file", type=Path)
    args = cli.parse_args()
    if args.cmd == "scan":
        print(json.dumps(inventory(args.root.resolve()), ensure_ascii=False, indent=2))
    elif args.cmd == "plan":
        print(json.dumps(plan(args.root.resolve()), ensure_ascii=False, indent=2))
    elif args.cmd == "init":
        init(args)
    elif args.cmd == "build":
        return run(args)
    else:
        print("通过", verify(args.file))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"失败：{exc}", file=sys.stderr)
        sys.exit(2)
