"""Content-driven breakpoints from the selected grids, without creating product UI."""

from dataclasses import dataclass

from batch import need
from visual_plan import regions, tracks


@dataclass
class Grid:
    name: str
    width: int
    columns: int
    boxes: dict
    limiting: list


def measure(name, rows, minimum, gap):
    """A region spanning s equal columns also has s - 1 internal gutters."""
    boxes = dict(regions(rows))
    cols = len(rows[0])
    limits = {}
    for area, (_, start, _, end) in boxes.items():
        span = end - start
        width = minimum[area] - (span - 1) * gap
        # Round each track up once so fractional rendering never costs a pixel.
        limits[area] = max(1, (width + span - 1) // span)
    basis = max(limits.values())
    return Grid(
        name,
        basis * cols + (cols - 1) * gap,
        cols,
        boxes,
        [area for area, w in limits.items() if w == basis],
    )


@dataclass
class Responsive:
    gap: int
    minimum: dict
    wide: Grid
    compact: Grid

    def active(self):
        if self.compact.width < self.wide.width:
            yield self.compact
        yield self.wide

    def describe(self):
        widths = (
            f"按当前内容和等宽列推算，工作区净宽达到 {self.wide.width} 时可用常规布局。"
        )
        if self.compact.width < self.wide.width:
            return (
                widths
                + f"达到 {self.compact.width} 时可用窄窗布局。再窄时改用顺序阅读。"
            )
        return (
            widths
            + f"现有窄窗布局需要 {self.compact.width}，没有节省宽度。暂用顺序阅读，重新考虑并排区域。"
        )

    def notes(self, plain, windows):
        yield self.describe()
        yield f"区域间隔 {self.gap}。只算内容区可用宽度，扣除导航、内边距和占位滚动条。字体、字号或内容变化后重新量取。"
        if windows:
            yield "按容器实际宽度换布局。以下坐标按 Grid 的行、列、跨行数、跨列数排列，起点从 0 计。"
        else:
            yield "外层使用 .scb-host，直接子容器用 .scb-areas。各区作为其直接子项，按合理的朗读和键盘顺序书写。"
        for i, (area, minimum) in enumerate(self.minimum.items(), 1):
            label = plain(area) if windows else f".scb-zone-{i}　{plain(area)}"
            layout = []
            for grid in self.active():
                box = grid.boxes.get(area)
                if not box:
                    layout.append(
                        grid.name + "另留返回入口"
                        if windows
                        else grid.name + "移至后续整行"
                    )
                elif windows:
                    y, x, b, r = box
                    layout.append(f"{grid.name} {y - 1},{x - 1},{b - y},{r - x}")
            yield "　".join([f"**{label}**　最小宽度 {minimum}", *layout])
        for grid in self.active():
            cause = "、".join(plain(a) for a in grid.limiting)
            yield f"{grid.name}用 {grid.columns} 个等宽列，先受「{cause}」限制。优先调整这些区域的并排关系，再考虑压缩间距。"

    def resources(self, *, scalar="x"):
        pairs = [("RegionGap", self.gap), ("WideFrom", self.wide.width)]
        if self.compact.width < self.wide.width:
            pairs.append(("CompactFrom", self.compact.width))
        for name, n in pairs:
            yield f'  <{scalar}:Double x:Key="Scb{name}">{n}</{scalar}:Double>'

    def css(self):
        # Only computed integers and ordinal IDs cross into generated CSS.
        lines = [
            "/* A single column preserves source order even without container queries. */",
            ".scb-host { container: scb-host / inline-size; }",
            ".scb-areas {",
            "  display: grid;",
            "  grid-template-columns: minmax(0, 1fr);",
            f"  gap: {self.gap}px;",
            "}",
            ".scb-areas > * { min-inline-size: 0; }",
        ]
        for grid in self.active():
            lines.extend(
                [
                    f"@container scb-host (min-width: {grid.width}px) {{",
                    f"  .scb-areas {{ grid-template-columns: repeat({grid.columns}, minmax(0, 1fr)); }}",
                ]
            )
            for i, area in enumerate(self.minimum, 1):
                box = grid.boxes.get(area)
                loc = " / ".join(map(str, box)) if box else "auto / 1 / auto / -1"
                lines.append(f"  .scb-areas > .scb-zone-{i} {{ grid-area: {loc}; }}")
            lines.append("}")
        return "\n".join(lines) + "\n"


def derive(visual):
    """Optional, opt-in geometry. Do not infer minima from a wireframe's example pixels."""
    if "fit" not in visual:
        return None
    fit = visual["fit"]
    need(
        isinstance(fit, dict) and set(fit) == {"minimum", "gap"},
        "fit 需提供 minimum 和区域间隔 gap",
    )
    gap, widths = fit["gap"], fit["minimum"]
    need(
        type(gap) is int
        and gap >= 0
        and isinstance(widths, dict)
        and all(type(w) is int and w > 0 for w in widths.values()),
        "区域间隔用非负整数，各区最小宽度用正整数",
    )
    choice, options = visual.get("choice"), visual.get("options")
    need(
        isinstance(options, list)
        and type(choice) is int
        and 1 <= choice <= len(options)
        and isinstance(options[choice - 1], dict),
        "先选定布局再按实测宽度试排",
    )
    option = options[choice - 1]
    wide, compact = tracks(option.get("grid")), tracks(option.get("compact"))
    ordered = dict.fromkeys(a for rows in (wide, compact) for row in rows for a in row)
    need(set(ordered) == set(widths), "minimum 须完整对应选定常规和窄窗布局中的区域")
    minimum = {area: widths[area] for area in ordered}
    return Responsive(
        gap,
        minimum,
        measure("常规", wide, minimum, gap),
        measure("窄窗", compact, minimum, gap),
    )
