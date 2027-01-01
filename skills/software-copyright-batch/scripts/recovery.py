"""Observe the result at export, just before reading, and after restore.

A file picker may switch panels. When the export panel unmounts the business
result, use the most recent explicit check of that same result. Never substitute
a later import confirmation or an unrelated screenshot for the result.
"""

from batch import need


def read(page, change):
    field = page.locator(change["selector"])
    if field.count() != 1:
        return None
    if change["field"] == "value":
        return field.input_value()
    return " ".join(field.inner_text().split())


def matches(change, actual):
    if actual is None:
        return False
    wanted = change["value"]
    if change["field"] != "value":
        wanted = " ".join(wanted.split())
    if change["field"] == "contains":
        return wanted in actual
    return wanted == actual


def at_export(page, item):
    observed = read(page, item)
    return item.get("recent") if observed is None else observed


class Monitor:
    def __init__(self, transitions, candidates=None):
        self.items = [dict(item) for item in transitions]
        # Candidate observations are local to a single browser context.
        self.pending = {
            slot: [dict(item) for item in options]
            for slot, options in (candidates or {}).items()
        }

    def snapshot(self, page, slot):
        for item in self.items:
            if item["slot"] == slot:
                observed = at_export(page, item)
                need(
                    matches(item, observed),
                    "恢复断言与导出前业务结果不一致。选择能在导出前核对的实际值，不能用导入提示代替",
                )
                item["stored"] = observed
        if slot in self.pending:
            # Other fields may also change, e.g. a message or import counter.
            # Bind a real business field to its value at the instant of export.
            for item in self.pending.pop(slot):
                observed = at_export(page, item)
                if matches(item, observed):
                    self.items.append(dict(item, stored=observed))
                    break
            else:
                raise ValueError(f"交接样例 {slot} 的恢复结果与导出前业务值不符")

    def before_upload(self, page, scene, slot):
        for item in self.items:
            if item["after"] != scene["file"] or item["slot"] != slot:
                continue
            actual = read(page, item)
            need(
                "stored" in item and "changed" in item, "未见本次导出和改动时的业务结果"
            )
            need(
                actual is not None
                and actual == item["changed"]
                and not matches(item, actual),
                "上传前已复原、结果又变化或控件不可读，不能归因于本次导入",
            )
            item["read"] = True

    def observe(self, page, scene):
        for item in self.items:
            where = scene["file"]
            if where == item["before"]:
                changed = read(page, item)
                need(
                    changed is not None and not matches(item, changed),
                    "恢复前已出现期望结果或缺少实际改动",
                )
                item["changed"] = changed
            if where == item["after"]:
                need(
                    item.get("read") and item["stored"] == read(page, item),
                    "未复原本次导出的结果",
                )
                item["done"] = True
        for options in (self.items, *self.pending.values()):
            for item in options:
                if "stored" not in item and any(
                    q["selector"] == item["selector"] and item["field"] in q
                    for q in scene["checks"]
                ):
                    item["recent"] = read(page, item)

    def finish(self):
        need(
            not self.pending and all(item.get("done") for item in self.items),
            "未执行全部恢复核对",
        )
