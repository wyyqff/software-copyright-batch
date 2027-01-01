"""One recipient-facing archive per verified application. No booklet or nested ZIP."""

from contextlib import nullcontext
from copy import copy
from datetime import date
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import zipfile

import assessment
import batch
from batch import checked, clean, digest, link, load, need, save, slug
import portfolio
import volumes as v

MANUAL = v.FORM + "03_操作手册.pdf"
DESIGN = v.FORM + "04_软件设计说明书.pdf"


def load_row(base, plan, case, design):
    import flow

    status, detail = flow.inspect_project(base, plan, case, "native")
    need(status == "verified", "请先核对单项 run 的结果 " + detail)
    cfg = load(checked(case, "project.json"))
    receipt = load(checked(plan, "release-native.json"))
    native = flow.folder(flow.folder(base, "outputs"), "交付") / clean(receipt["file"])
    if design:
        return dict(
            assessment.enhanced(plan, case, cfg, receipt.get("stamp")),
            native_file=native,
        )
    root = Path(cfg["root"]).resolve(strict=True)
    return dict(
        plan=plan,
        case=case,
        cfg=cfg,
        receipt=receipt,
        native_file=native,
        registration=assessment.advice(plan, case),
        proof=load(checked(case, "probe.json")),
        scenes=load(checked(case, "scenes.json")),
        code={
            k: checked(root, k).read_text(encoding="utf-8-sig").splitlines()
            for k in cfg["source"]
        },
    )


def platform_row(base, plan, case):
    import flow
    import platform_review
    import product_review
    from preflight import audit_bundle

    state = case / "native.json"
    need(state.is_file(), "桌面或服务项目先用 batch.py build --mode native 核页")
    spec_file, spec = flow.platform_spec(base, plan)
    platform_review.review(case, spec_file)
    evidence = load(checked(case, "platform.json"))
    if spec.get("edition") == 4 or "reuse" in evidence:
        product_review.resolve(case, evidence.get("reuse"))
    cfg = load(checked(case, "project.json"))
    need(cfg.get("handoff", "").strip(), "补齐启动说明 handoff 后重建核对包")
    package = flow.folder(case.parent.parent, "交付") / (slug(case.name) + ".zip")
    need(package.is_file() and not link(package), "未找到可信的桌面核对包")
    receipt = load(checked(case, "native.json"))
    need(
        receipt.get("status", "verified") == "verified",
        "上次原始包构建失败，修复后重新核页",
    )
    need(receipt.get("zip_sha256") == digest(package), "内部桌面包已改动")
    batch.verify(package)
    root = Path(cfg["root"]).resolve(strict=True)
    files = {
        k: digest(checked(root, k))
        for k in [cfg["entry"], *cfg["source"], *cfg["runtime"]]
    }
    photos = {
        "images/" + c["image"]: digest(checked(case, "images/" + c["image"]))
        for c in cfg["manual"]["chapters"]
    }
    packed = {
        rel: digest(p)
        for p, rel, _, _ in batch.images_for(case, cfg["manual"], cfg["source"])
    }
    need(
        receipt.get("fingerprint")
        == batch.build_signature(cfg, files, packed, "native"),
        "当前配置、程序、图片或核页工具已变，重新 build --mode native",
    )
    audit = audit_bundle(package, cfg, files, "native", photos)
    return dict(
        plan=plan,
        case=case,
        cfg=cfg,
        scenes=[],
        copy_spec=spec_file if spec.get("edition") == 4 else None,
        proof=dict(proof=photos, files=files),
        receipt=dict(receipt, file=package.name, audit=audit),
        native_file=package,
        registration=assessment.advice(plan, case),
        code={
            k: checked(root, k).read_text(encoding="utf-8-sig").splitlines()
            for k in cfg["source"]
        },
    )


def layout(row):
    return clean(row["cfg"]["name"] + "_" + row["cfg"]["version"]) + "/"


def instructions(row, design):
    cfg = row["cfg"]
    pages = row["print"]
    lines = [
        v.title(row),
        "",
        f"完整解压，在「02_软件本体」里打开「{cfg['entry']}」。",
        cfg["handoff"].strip(),
        "",
        "01　登记材料供内部核对，包括填表参考、源程序与操作手册。"
        + ("另附软件设计说明书。" if design else ""),
        f"源程序 {len(pages['source']['rows'])} 页，图文手册 {pages['manual']['pages']} 页。",
        "02　软件本体包含程序及所需资源，请保留文件夹结构。",
        "03　中间材料保留可编辑文档、原始截图与空白权属变量。修改后需要复核。",
        *(
            f"试用样例「{path}」　{step['sample']['instruction'].strip()}"
            for path, step in v.specimen(row).values()
        ),
        "",
        "待核事项",
        "请按实际情况核实著作权人、开发方式、日期和当次签章承诺。核对稿未经签署，请勿整包提交。",
        *row["registration"]["warnings"],
    ]
    if pages["source"]["short"]:
        lines.append("有源程序页不足 50 行，请核对真实分页与适用要求。")
    return ("\r\n".join(lines) + "\r\n").encode("utf-8-sig")


def originals(row):
    """Compare the published bytes with the verified inputs, never the print folder."""
    src = row["native_file"]
    need(
        not link(src) and digest(src) == row["receipt"]["zip_sha256"], "内部包发生变化"
    )
    root = layout(row)
    with zipfile.ZipFile(src) as z:
        expected = {
            key: portfolio.hashed(z.read(root + key)) for key in (v.REFERENCE, v.OWNER)
        }
        for filename in z.namelist():
            prefix = root + v.FORM
            if filename.startswith(prefix) and filename.endswith(".docx"):
                name = v.EDIT + clean(filename[len(prefix) :])
                need(name not in expected, "可编辑文档重名")
                expected[name] = portfolio.hashed(z.read(filename))
    proof = row["proof"]
    expected.update({v.APP + k: sha for k, sha in proof["files"].items()})
    expected.update(
        {
            v.SUPPORT + k: sha
            for k, sha in proof["proof"].items()
            if k.startswith("images/")
        }
    )
    for path, step in v.specimen(row).values():
        expected[path] = proof["samples"][step["sample"]["name"]]
    return expected


def issued_files(row, design):
    paths = {v.SOURCE: v.SOURCE, MANUAL: v.MANUAL}
    if design:
        name = v.EDIT + "01_软件设计说明书.docx"
        paths.update({DESIGN: v.DESIGN, name: name})
    return paths


def verify(file, record, row, design):
    need(
        file.is_file() and not link(file) and digest(file) == record["zip_sha256"],
        "交付副本已改变或不存在",
    )
    root = layout(row)
    need(
        record.get("root") == root and record.get("ids") == [row["plan"].name],
        "项目、版本或选择范围已变",
    )
    with zipfile.ZipFile(file) as z:
        files = portfolio.scan(z, root)
        need(files == record["files"], "独立交付清单变化")
        expected = originals(row)
        need(
            set(files) == {v.GUIDE, *expected, *issued_files(row, design)},
            "存在未知或遗漏的交付材料",
        )
        need(
            all(files.get(k) == sha for k, sha in expected.items()),
            "交付内容与原始核对包、实测程序或样例不一致",
        )
        if design:
            need(
                files[v.EDIT + "01_软件设计说明书.docx"] == record.get("design_digest"),
                "可编辑设计说明与核页稿不符",
            )
        raw = {v.SOURCE: z.read(root + v.SOURCE), v.MANUAL: z.read(root + MANUAL)}
        if design:
            raw[v.DESIGN] = z.read(root + DESIGN)
        checks = v.pdf_check(row, raw, design=design)
        need(checks == record["print"], "真实分页或内容变化")
        row["print"] = checks
        need(z.read(root + v.GUIDE) == instructions(row, design), "交付说明与证据不同")
    need(digest(file) == record["zip_sha256"], "复查时交付副本变化")


def write(base, staged, row, design, stamp):
    work = staged.parent / "parts"
    root = layout(row)
    checks = v.generate(base, row, work, include_design=design)
    paths = {k: checked(work, k) for k in originals(row)}
    paths.update({k: checked(work, p) for k, p in issued_files(row, design).items()})
    guide = instructions(row, design)
    manifest = {v.GUIDE: portfolio.hashed(guide)}
    with zipfile.ZipFile(
        staged, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as z:
        z.writestr(root + v.GUIDE, guide)
        for key, path in sorted(paths.items()):
            manifest[key] = digest(path)
            z.write(path, root + key)
    record = dict(
        status="verified",
        on=date.today().isoformat(),
        ids=[row["plan"].name],
        root=root,
        stamp=stamp,
        file=staged.name,
        zip_sha256=digest(staged),
        files=manifest,
        print=checks,
        design=design,
        design_digest=row.get("design_digest"),
    )
    decision = assessment.optional(row["plan"], "decision.json") or {}
    if decision.get("edition") == 4:
        import discovery

        record["profile"] = discovery.profile(decision.get("profile"))
    verify(staged, record, row, design)
    return record


def input_token(plan, case, *, platform, design):
    core = [
        assessment.key_material(plan, case),
        design,
        {
            name: batch.script_digest(name + ".py")
            for name in (*portfolio.TOOLS, "delivery")
        },
    ]
    if platform:
        core.extend(
            [
                batch.script_digest("platform_review.py"),
                digest(checked(case, "platform.json"))
                if (case / "platform.json").is_file()
                else None,
                digest(checked(case, "native.json"))
                if (case / "native.json").is_file()
                else None,
            ]
        )
    return portfolio.token(core)


def local_folder(explicit):
    need(
        explicit.is_absolute()
        and not str(explicit).startswith(("//", "\\\\"))
        and ".." not in explicit.parts,
        "交付位置请用本机绝对目录",
    )
    need(
        all(
            not p.is_symlink() and (not p.exists() or (p.is_dir() and not link(p)))
            for p in (explicit, *explicit.parents)
        ),
        "请使用真实交付目录，不能指向文件、链接或目录联接",
    )
    return explicit


def preference_file():
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    root = local_folder(home / "workspaces" / "software-copyright-batch")
    return root / "交付设置.json"


def preference(settings):
    if not settings.exists() and not settings.is_symlink():
        return {}
    need(not link(settings) and settings.is_file(), "请核对本机交付设置文件")
    config = load(settings)
    need(
        isinstance(config, dict)
        and isinstance(config.get("directory"), str)
        and config["directory"].strip(),
        "交付设置.json 需填写 directory 绝对目录",
    )
    return config


def destination(explicit=None):
    """Only an explicit option or private local preference may change final output."""
    if explicit is None:
        config = preference(preference_file())
        if not config:
            return None
        explicit = Path(config["directory"])
    return local_folder(explicit)


def configure(directory):
    """Update only the local preference. Never create or populate the target."""
    selected = local_folder(directory)
    settings = preference_file()
    settings.parent.mkdir(parents=True, exist_ok=True)
    with batch.writer(settings.parent):
        config = preference(settings)
        if config.get("directory") != str(selected):
            save(settings, {**config, "directory": str(selected)})
        need(destination() == selected, "请检查写入后的本机交付设置")
    return selected


def handoff(source, folder, record):
    """Publish a verified copy. A same-name file can only be reused byte for byte."""
    if folder is None:
        return "已核实工作区成品", source
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / clean(source.name)
    expected = record["zip_sha256"]

    def existing():
        need(
            not target.is_symlink()
            and target.is_file()
            and not link(target)
            and digest(target) == expected,
            f"交付目录已有不同内容的同名文件，保留旧件。请核对真实版本或指定其他目录 {target.name}",
        )
        return "目录中已有同一成品", target

    if target.exists() or target.is_symlink():
        return existing()
    # Stage on the destination volume; neither a partial nor an unverified
    # archive should ever become visible as a final ZIP. Do not leave a lock,
    # receipt, plan, personal configuration or other metadata in this folder.
    with TemporaryDirectory(prefix=".scb-", dir=folder) as tmp:
        stage = Path(tmp) / "pending"
        shutil.copyfile(source, stage)
        need(digest(stage) == expected, "转交时原包已变化，请重新核对当前成品")
        try:
            if os.name == "nt":
                stage.rename(target)  # Windows rename fails if the target was created.
            else:
                os.link(stage, target)  # Atomic creation, with no replacement.
        except FileExistsError:
            return existing()
    return "已交付", target


def one(base, key, plan, case, args):
    import flow

    def state():
        return input_token(plan, case, platform=args.platform, design=args.design)

    before = state()
    row = (
        platform_row(base, plan, case)
        if args.platform
        else load_row(base, plan, case, args.design)
    )
    need(state() == before, "核对时项目输入发生变化")
    output = flow.folder(flow.folder(base, "outputs"), "独立交付")
    dest = output / clean(layout(row)[:-1] + ".zip")
    receipts = case if args.platform else plan
    receipt = receipts / "delivery.json"
    # A successful *older* publish is not a fallback for an interrupted upgrade.
    # Let only deliver recover a matching post-rename state or re-stage the intent.
    pending = receipt.with_suffix(".pending.json")
    intent = None
    if pending.exists() or pending.is_symlink():
        job = assessment.optional(receipts, pending.name)
        intent = job.get("state") if isinstance(job, dict) else None
        need(
            isinstance(intent, dict)
            and job.get("name") == dest.name == intent.get("file")
            and intent.get("ids") == [key]
            and intent.get("status") == "verified"
            and isinstance(intent.get("design"), bool)
            and intent.get("zip_sha256"),
            "待发布记录与本项目不符，请保留现场核对",
        )
        option = " --design" if intent["design"] else "（不带 --design）"
        need(
            args.cmd == "deliver" and intent["design"] is args.design,
            "上次发布中断，先按原选项恢复 deliver" + option,
        )
    old = portfolio.previous(dest, receipt)
    if dest.exists():
        need(
            old.get("ids") == [key] and old.get("status") == "verified",
            "目标已属于其他项目或缺少实测回执",
        )
    active = (
        old.get("stamp") == before
        and old.get("status") == "verified"
        and (intent is None or (dest.exists() and intent == old))
    )

    def guard():
        if args.platform:
            platform_row(base, plan, case)
        else:
            status, detail = flow.inspect_project(base, plan, case, "native")
            need(status == "verified", "交付前证据复查失败 " + detail)
        need(state() == before, "生成期间资料变动，请重做受影响的步骤")

    if args.cmd in {"verify-delivery", "handoff"} or (dest.exists() and active):
        need(active, "未找到本次材料、选项与工具版本对应的回执")
        chosen = getattr(args, "copy", None) or dest
        verify(chosen, old, row, args.design)
        if row.get("copy_spec") and args.cmd in {"verify-delivery", "handoff"}:
            import platform_review

            need(
                platform_review.check_unpacked(case, row["copy_spec"], old),
                "缺少本版解压复测记录",
            )
        guard()
        if args.cmd == "deliver":
            if intent is not None:
                save(receipt, old)
                pending.unlink()
            portfolio.receipt_copy(receipts, old)
        if args.cmd == "handoff":
            return handoff(chosen, args.to, old)
        if row.get("copy_spec") and args.cmd == "deliver":
            return "已核包，请确认解压复测后运行 handoff 或 verify-delivery", chosen
        return "已复核", chosen
    prior = old.get("zip_sha256") if dest.exists() else None
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as tmp:
        staged = Path(tmp) / dest.name
        record = write(base, staged, row, args.design, before)
        guard()
        if prior:
            portfolio.receipt_copy(receipts, old)
        portfolio.receipt_copy(receipts, record, check_only=True)
        batch.publish(staged, dest, receipt, record, prior, save)
        portfolio.receipt_copy(receipts, record)
    if row.get("copy_spec"):
        return "已打包，待解压复测与 handoff 或 verify-delivery", dest
    return "已独立打包", dest


def catalog(base, keys, history=None, out=None):
    """Reuse verified local profiles, never titles, source, users, screenshots or URLs."""
    import discovery
    import flow
    import json

    result = []

    def include(value):
        item = discovery.anonymous(value)
        if item not in result:
            result.append(item)

    if history:
        for item in discovery.library(load(history)):
            include(item)
    for key in keys:
        plan = flow.folder(flow.folder(base, "plans"), slug(key))
        case = flow.folder(flow.case_pool(base), key)
        roots = [p for p in (plan, case) if (p / "delivery.json").is_file()]
        need(len(roots) == 1, f"{key} 缺少独立交付回执，或两种交付路线冲突")
        for root in (plan, case):
            pending = root / "delivery.pending.json"
            need(
                not (pending.exists() or pending.is_symlink()),
                f"{key} 上次发布中断，先恢复 deliver",
            )
        r = load(checked(roots[0], "delivery.json"))
        need(
            r.get("ids") == [key] and r.get("status") == "verified" and "profile" in r,
            f"{key} 缺少已交付的 V4 业务特征",
        )
        archive = flow.folder(flow.folder(base, "outputs"), "独立交付") / clean(
            r["file"]
        )
        need(
            archive.is_file()
            and not link(archive)
            and digest(archive) == r.get("zip_sha256"),
            "历史副本与交付摘要不同",
        )
        frozen = load(checked(roots[0], "历史回执/" + r["zip_sha256"] + ".json"))
        need(
            all(frozen.get(k) == r[k] for k in ("ids", "zip_sha256", "profile")),
            "历史回执与产品特征不符",
        )
        if roots[0] == case:
            import platform_review

            need(
                platform_review.check_unpacked(case, checked(plan, "spec.json"), r),
                "缺少本版解压复测记录",
            )
        include(r["profile"])

    raw = json.dumps(result, ensure_ascii=False, indent=2)
    if out is None:
        print(raw)
    else:
        need(
            out.suffix.lower() == ".json" and not out.is_symlink() and not out.exists(),
            "请指定新的本地特征 JSON，不覆盖原历史",
        )
        with out.open("x", encoding="utf8") as f:
            f.write(raw + "\n")
        print(len(result), "项本地特征已保存，跨工作区复用前请核实授权与脱敏。")
    return 0


def run(base, keys, args):
    import flow

    need(
        not getattr(args, "copy", None) or len(keys) == 1, "一个副本只允许核对一个项目"
    )
    need(
        not (args.platform and args.design),
        "桌面实测路线使用图文手册，独立设计稿应按实际技术栈另核",
    )
    if args.cmd == "handoff":
        args = copy(args)
        args.to = destination(args.to)
    failed = 0
    with batch.writer(base):
        for key in keys:
            try:
                plan = flow.folder(flow.folder(base, "plans"), slug(key))
                case = flow.folder(flow.case_pool(base, args.standalone), key)
                need(
                    (args.platform or plan.is_dir()) and case.is_dir(),
                    "缺少已验收的项目",
                )
                with (
                    batch.writer(plan) if plan.is_dir() else nullcontext(),
                    batch.writer(case),
                ):
                    choice = copy(args)
                    cfg = load(checked(case, "project.json"))
                    need(cfg.get("entry"), "先填写实际入口")
                    if Path(cfg["entry"]).suffix.casefold() not in {".html", ".htm"}:
                        choice.platform = True
                    need(
                        not (choice.platform and choice.design),
                        "原生项目的设计稿需另按技术栈核实",
                    )
                    status, path = one(base, key, plan, case, choice)
                print(key, status, path, flush=True)
            except Exception as exc:
                print(key, "受阻，勿交付旧包", assessment.readable(exc), flush=True)
                failed += 1
    label = {"deliver": "本次打包", "handoff": "本次交付"}.get(args.cmd, "本次复核")
    if args.cmd == "handoff" and args.to is None:
        label = "工作区核包（未另存副本）"
    print(
        label,
        len(keys) - failed,
        "项，受阻",
        failed,
        "项。完成适用的解压复测后用 handoff 交付，或用 verify-delivery 只核对。"
        if args.cmd == "deliver"
        else "项。仅以本轮逐项核实的文件为准。",
    )
    return int(bool(failed))
