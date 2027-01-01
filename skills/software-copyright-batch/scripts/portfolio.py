"""Build and re-check one offline delivery with no nested archives.

The authorization boundary is a work directory for ONE authorized recipient.
No application is ever run directly from an untrusted ZIP or from the evidence
index. Only enumerated software files matching the project snapshot are replayed.
"""

from contextlib import ExitStack
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import posixpath
import stat
import tempfile
from urllib.parse import urlsplit, unquote
import zipfile

import assessment
import batch
from batch import checked, clean, digest, link, need, save, slug
import fieldbook
import handover
import replay
import volumes as v

ROOT = "软件交接册/"
NAME = "软件与登记核对稿.zip"
TOOLS = (
    "scout",
    "demand",
    "utility_depth",
    "window_fit",
    "discovery",
    "capabilities",
    "visual_plan",
    "product_review",
    "reuse_review",
    "recovery",
    "flow",
    "diagnostics",
    "materials_bridge",
    "manual_review",
    "research_review",
    "ui_review",
    "assessment",
    "scope_review",
    "design_report",
    "print_review",
    "volumes",
    "handover",
    "portfolio",
    "review_ui",
    "studio_ui",
    "representations",
    "art",
    "fieldbook",
    "reckon",
    "registration",
    "word_review",
    "documents",
    "batch",
    "preflight",
    "replay",
    "export_checks",
)


def hashed(data):
    return hashlib.sha256(data).hexdigest()


def token(value):
    return hashed(json.dumps(value, ensure_ascii=False, sort_keys=True).encode())


def paths(base, keys):
    import flow

    directory = flow.folder(
        flow.folder(flow.folder(base, "outputs"), "汇总"), token(keys)[:12]
    )
    return directory / NAME, directory / "portfolio.json"


def state(base, keys, readings, minimum):
    ledger = []
    for k in keys:
        plan = base / "plans" / slug(k)
        case = base / "batch" / "cases" / k
        ledger.append([k, assessment.key_material(plan, case)])
    assets = Path(__file__).resolve().parents[1] / "assets"
    includes = (
        "studio.css",
        "handbook.css",
        "brand.svg",
        "lucide.json",
        "lucide-LICENSE.txt",
    )
    return token(
        [
            {name: digest(checked(assets, name)) for name in includes},
            ledger,
            digest(readings) if readings else None,
            minimum,
            {name: batch.script_digest(name + ".py") for name in TOOLS},
        ]
    )


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            need(values["id"] not in self.ids, "页面上存在重复锚点")
            self.ids.add(values["id"])
        for key in ("href", "src"):
            if key in values:
                self.links.append((tag, values[key]))


def references(files, pages, pdfs):
    """Check generated relative targets and anchors without any network requests."""
    tables = {}
    for name, raw in pages.items():
        table = Links()
        table.feed(raw.decode("utf-8"))
        table.close()
        tables[name] = table
    for name, table in tables.items():
        for tag, href in table.links:
            parsed = urlsplit(href)
            if parsed.scheme in ("http", "https") and tag == "a" and name == v.LIBRARY:
                fieldbook.key(href)
                continue
            path = unquote(parsed.path)
            need(
                not parsed.netloc
                and not parsed.scheme
                and not path.startswith(("/", "\\"))
                and "\\" not in path
                and not parsed.query,
                "交接页出现未许可的外部引用",
            )
            target = (
                posixpath.normpath(posixpath.join(posixpath.dirname(name), path))
                if path
                else name
            )
            need(target in files, f"交接链接失效 {name} → {target}")
            anchor = unquote(parsed.fragment)
            if not anchor:
                continue
            if target in tables:
                need(anchor in tables[target].ids, f"找不到位置 {anchor}")
            else:
                need(
                    target in pdfs
                    and anchor.startswith("page=")
                    and anchor[5:].isdigit()
                    and 0 < int(anchor[5:]) <= pdfs[target],
                    "PDF 链接页码无效",
                )


def scan(z, root=ROOT):
    original = z.namelist()
    need(original and all(n.startswith(root) for n in original), "交付包目录不唯一")
    seen = set()
    for info in z.infolist():
        name = info.filename[len(root) :]
        for part in name.split("/"):
            clean(part)
        need(
            name.casefold() not in seen
            and not name.casefold().endswith(".zip")
            and not info.is_dir()
            and not stat.S_ISLNK(info.external_attr >> 16)
            and not info.flag_bits & 1,
            "合订目录含重复文件、嵌套包、加密项或链接",
        )
        seen.add(name.casefold())
    need(z.testzip() is None, "合订 ZIP 读回失败")
    return {n[len(root) :]: hashed(z.read(n)) for n in original}


def previous(file, path):
    """Recover a post-rename crash only if every byte matches the staged record."""
    current = assessment.optional(path.parent, path.name) or {}
    pending = assessment.optional(path.parent, path.with_suffix(".pending.json").name)
    need(
        not file.is_symlink()
        and (not file.exists() or (file.is_file() and not link(file))),
        "目标文件不能是链接或目录",
    )
    if file.exists():
        want = digest(file)
        if (
            pending
            and pending["name"] == file.name
            and pending["state"]["zip_sha256"] == want
        ):
            current = pending["state"]
        need(
            current.get("file") == file.name and current.get("zip_sha256") == want,
            "同名汇总包没有回执或被改动，保留原件，请先核实",
        )
        with zipfile.ZipFile(file) as z:
            need(
                scan(z, current.get("root", ROOT)) == current.get("files"),
                "已存文件与回执不符",
            )
    return current


def pages_for(rows, on, reader):
    n = len(reader["entries"]) if reader else 0
    pages = {
        v.COVER: handover.home(rows, on, n),
        v.LESSONS: handover.recap(rows, on, n),
    }
    if reader:
        pages[v.LIBRARY] = fieldbook.page(reader, "../" + v.COVER)
    for i, row in enumerate(rows, 1):
        root = v.label(row, i) + "/"
        pages[root + v.DETAIL] = handover.detail(row)
    return {k: raw.encode("utf8") for k, raw in pages.items()}


def check_item(base, z, files, prefix, row, report, run):
    cfg = row["cfg"]
    proof = row["proof"]
    v.bind_pages(row)
    pack = base / "outputs" / "交付" / row["receipt"]["file"]
    need(digest(pack) == row["receipt"]["zip_sha256"], "验证期间单项成品变化")
    local = {
        key[len(prefix) :]: value
        for key, value in files.items()
        if key.startswith(prefix)
    }
    expected = {
        v.SOURCE,
        v.DESIGN,
        v.MANUAL,
        v.GUIDE,
        v.DETAIL,
        v.REFERENCE,
        v.OWNER,
        v.EDIT + "01_软件设计说明书.docx",
    }
    with zipfile.ZipFile(pack) as original:
        old = cfg["name"] + "_" + cfg["version"] + "/"
        images = {
            v.SUPPORT + stored: v.SUPPORT + key
            for key, stored in v.image_paths(original, old, cfg).items()
        }
        for name in original.namelist():
            part = name.removeprefix(old)
            if part.startswith(v.FORM) and part.endswith(".docx"):
                target = v.EDIT + Path(part).name
            elif part in (v.REFERENCE, v.OWNER) or part.startswith(
                (v.APP, v.SUPPORT + "images/")
            ):
                target = images.get(part, part)
            else:
                continue
            expected.add(target)
            need(
                local.get(target) == hashed(original.read(name)),
                f"合订内容与单项文件不同 {target}",
            )
    supplied = {}
    for key, (part, step) in v.specimen(row).items():
        expected.add(part)
        need(
            local.get(part) == proof["samples"][step["sample"]["name"]], "试用样例不符"
        )
        supplied[key] = replay.sample_bytes(z.read(ROOT + prefix + part), step)
    need(
        set(local) == expected,
        f"项目内存在多余文件或缺项 {sorted(set(local) ^ expected)[:5]}",
    )
    raw = {k: z.read(ROOT + prefix + k) for k in (v.SOURCE, v.DESIGN, v.MANUAL)}
    info = v.pdf_check(row, raw)
    need(info == report["print"], "物理打印核对记录有变化")
    row["print"] = info
    need(local[v.GUIDE] == hashed(handover.guide(row).encode()), "阅读提示未更新")
    need(report["unpacked"] == proof["replay"], "合订包缺少完整回放记录")
    if run:
        with tempfile.TemporaryDirectory(prefix="交接 解压复验 ") as td:
            tmp = Path(td)
            for path, want in proof["files"].items():
                part = prefix + v.APP + path
                need(files.get(part) == want, "运行文件不符 " + path)
                file = v.store(tmp, path, z.read(ROOT + part))
                need(digest(file) == want, "解压内容变化")
            import capabilities

            runs = replay.replay(
                tmp,
                cfg["entry"],
                row["scenes"],
                supplied=supplied,
                transitions=row["summary"]["transitions"],
                **capabilities.replay_args(row.get("spec") or {}, row["scenes"]),
            )
            need(runs["replay"] == proof["replay"], "合订包未重放全部场景")
            print(
                row["plan"].name,
                "合订包实测",
                len(runs["replay"]),
                "次场景",
                flush=True,
            )
    return {
        prefix + v.SOURCE: len(info["source"]["rows"]),
        prefix + v.DESIGN: len(info["design"]["rows"]),
        prefix + v.MANUAL: info["manual"]["pages"],
    }


def verify(base, file, rows, reader, record, run=False):
    need(
        file.is_file() and not link(file) and digest(file) == record["zip_sha256"],
        "待核对的汇总文件有变化",
    )
    need(
        [r["plan"].name for r in rows] == record["ids"], "项目选择或排序和汇总回执不同"
    )
    with zipfile.ZipFile(file) as z:
        files = scan(z)
        need(files == record["files"], "合订包与记录不一致")
        pdfs = {}
        prefixes = []
        for i, row in enumerate(rows, 1):
            prefix = v.label(row, i) + "/"
            prefixes.append(prefix)
            pdfs.update(
                check_item(
                    base,
                    z,
                    files,
                    prefix,
                    row,
                    record["projects"][row["plan"].name],
                    run,
                )
            )
        html = pages_for(rows, record["on"], reader)
        need(
            all(name.startswith(tuple(prefixes)) or name in html for name in files),
            "合订包有未授权附件",
        )
        need(
            all(files.get(name) == hashed(raw) for name, raw in html.items()),
            "交接页未反映当前材料",
        )
        references(files, html, pdfs)
    need(digest(file) == record["zip_sha256"], "核对期间汇总文件有改动")


def build(base, staged, rows, reader, before, on):
    dest = staged.parent / "work"
    dest.mkdir()
    record = dict(
        status="verified",
        on=on,
        file=staged.name,
        stamp=before,
        ids=[r["plan"].name for r in rows],
        projects={},
    )
    for i, row in enumerate(rows, 1):
        key = row["plan"].name
        root = dest / v.label(row, i)
        print(key, "开始打印核页", flush=True)
        checks = v.generate(base, row, root)
        v.store(root, v.GUIDE, handover.guide(row))
        record["projects"][key] = dict(print=checks, unpacked=row["proof"]["replay"])
    for name, raw in pages_for(rows, on, reader).items():
        v.store(dest, name, raw)
    manifest = {}
    with zipfile.ZipFile(
        staged, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as z:
        for file in sorted(dest.rglob("*")):
            if file.is_file():
                path = file.relative_to(dest).as_posix()
                manifest[path] = digest(checked(dest, path))
                z.write(file, ROOT + path)
    record.update(files=manifest, zip_sha256=digest(staged))
    verify(base, staged, rows, reader, record, True)
    return record


def receipt_copy(parent, record, *, check_only=False):
    """Keep immutable comparison evidence for a previously delivered ZIP."""
    import flow

    root = flow.folder(parent, "历史回执")
    path = root / clean(record["zip_sha256"] + ".json")
    need(
        not path.exists() or (path.is_file() and not link(path)), "历史回执路径已被占用"
    )
    content = {k: record[k] for k in ("on", "ids", "status", "zip_sha256", "files")}
    for k in ("root", "profile"):
        if k in record:
            content[k] = record[k]
    if path.is_file() or path.is_symlink():
        old = batch.load(checked(root, path.name))
        need(old == content, "同摘要历史回执存在冲突，请先另存原件")
    elif not check_only:
        save(path, content)
    return path


def archive_only(file, receipt):
    """No software execution or workspace access. Tests historical equality only."""
    need(
        file.is_file() and receipt.is_file() and not link(file) and not link(receipt),
        "请选择实际归档文件与可信回执",
    )
    record = batch.load(receipt)
    need(
        record["status"] == "verified" and record["zip_sha256"] == digest(file),
        "历史回执与文件不符",
    )
    with zipfile.ZipFile(file) as z:
        files = scan(z, record.get("root", ROOT))
        marker = v.GUIDE if "root" in record else v.COVER
        need(record["files"] == files and marker in files, "历史清单不符")
    need(record["zip_sha256"] == digest(file), "读取期间副本已变更")
    print(
        "历史副本与所给回执一致",
        record["on"],
        len(files),
        "项。没有运行软件，不代表当前版本或登记条件已核实。",
    )
    return 0


def run(base, keys, args):
    import flow

    dest, receipt = paths(base, keys)
    with ExitStack() as group:
        group.enter_context(batch.writer(base))
        for k in sorted(keys):
            plan = flow.folder(flow.folder(base, "plans"), slug(k))
            case = flow.folder(flow.folder(flow.folder(base, "batch"), "cases"), k)
            need(plan.is_dir() and case.is_dir(), f"请先建立项目 {k}")
            group.enter_context(batch.writer(plan))
            group.enter_context(batch.writer(case))

        def mark():
            return state(base, keys, args.readings, args.minimum)

        before = mark()
        report, rows, reader = assessment.collect(
            base, keys, readings=args.readings, minimum=args.minimum
        )
        assessment.show(report)
        need(report["summary"]["can_bundle"], "存在缺项，不得静默省略，先查看 assess")
        need(mark() == before, "检查过程中输入变化")

        def still_current():
            after, _, _ = assessment.collect(
                base, keys, readings=args.readings, minimum=args.minimum
            )
            need(mark() == before and after == report, "制作或解压复测期间证据有变化")

        old = previous(dest, receipt)
        if dest.exists():
            need(
                old.get("status") == "verified" and old.get("ids") == keys,
                "原汇总包的状态或项目范围不符，请保留原件并核对",
            )
        if args.cmd == "verify-bundle":
            need(
                old.get("status") == "verified" and old.get("stamp") == before,
                "没有匹配的当前回执，请检查范围、资料、脚本或重新合订",
            )
            check = args.copy if args.copy else dest
            verify(base, check, rows, reader, old, args.replay)
            still_current()
            receipt_copy(receipt.parent, old)
            if receipt.with_suffix(".pending.json").exists() and dest.exists():
                save(receipt, old)
                receipt.with_suffix(".pending.json").unlink()
            print("已核对", len(old["files"]), "个文件", check, old["zip_sha256"])
            return 0
        dest.parent.mkdir(parents=True, exist_ok=True)
        prior = old.get("zip_sha256") if dest.exists() else None
        if (
            prior
            and old.get("status") == "verified"
            and old.get("stamp") == before
            and old.get("ids") == keys
        ):
            verify(base, dest, rows, reader, old)
            still_current()
            save(receipt, old)
            receipt_copy(receipt.parent, old)
            receipt.with_suffix(".pending.json").unlink(missing_ok=True)
            print("已复核，无改动", dest)
            return 0
        flow.folder(receipt.parent, "历史回执")
        with tempfile.TemporaryDirectory(dir=dest.parent) as td:
            staged = Path(td) / dest.name
            record = build(base, staged, rows, reader, before, report["on"])
            still_current()
            if prior and old.get("status") == "verified":
                receipt_copy(receipt.parent, old)
            receipt_copy(receipt.parent, record, check_only=True)
            batch.publish(staged, dest, receipt, record, prior, save)
            receipt_copy(receipt.parent, record)
        print("已合订", len(record["files"]), "个文件", dest, record["zip_sha256"])
        return 0
