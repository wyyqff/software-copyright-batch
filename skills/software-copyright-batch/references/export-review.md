# 业务输出如何验收

先根据独立算例写预期，后运行软件。检查导出结果至少覆盖业务方向中的关键值、完整性和恢复。只有项目实际具备的格式才测。对金额按实际取整规则核对，对位置注意坐标原点和单位。示例中的数据均为虚构。

## 文件检查

下面是 `scenes.json` 中 `steps` 的示例。选择器要换成应用实际控件。如导出会关闭菜单，下一次操作前应补上重新打开步骤。

```json
[
  {
    "action": "download", "selector": "#exportCsv", "suffix": ".csv",
    "verify": {
      "format": "csv", "columns": ["序号", "件数"], "rows": 2,
      "cells": [{"row": 2, "column": "件数", "value": "18"}]
    }
  },
  {
    "action": "download", "selector": "#blueprint", "suffix": ".svg",
    "verify": {
      "format": "svg", "attributes": {"width":"420mm", "viewBox":"0 0 420 297"},
      "elements": {"rect": 15}
    }
  },
  {
    "action": "download", "selector": "#backup", "suffix": ".json",
    "filename": "方案.json", "save_as": "saved",
    "verify": {
      "format":"json", "required":["v","items"],
      "expect":[{"path":["items",0,"quantity"],"value":18}]
    }
  },
  {"action": "fill", "selector": "#qty", "value": "77"},
  {"action": "upload", "selector": "#file", "from_download": "saved"},
  {"action": "wait", "selector": "#restored"},
  {"action": "wait", "selector": "#restored", "state": "hidden"}
]
```

- `verify`、`save_as`、`filename` 都可选。保留原来的 `contains` 文本检查。结构化样本以 UTF-8 读取，允许 BOM。CSV 的 row 从数据第 1 行起，值按文本精确检查。`delimiter` 支持逗号、分号、制表符。JSON 的数组下标从 0 开始，顶层数组可指定 `length`。SVG 按实际元素核对，背景或装饰也要计数。
- `save_as` 只接受字母、数字、短横线和下划线，最多 32 字符。同一窗口内可跨场景引用，切换尺寸则清空。单份结构化检查、内联样本及同一窗口留存的下载总量各限 16 MiB，超出时另做专项性能测试。`upload` 只接收上述下载或受审查的内联文本，例如 `{"action":"upload","selector":"#file","name":"bad.json","text":"{"}`。不可填写本机路径。测试环境与真实客户资料隔离。
- 改动原数据后再恢复备份，核对受影响的明细、单位和汇总。失败样本要检查已有数据没有被覆盖。`wait` 默认等待可见，还可等待 hidden、attached、detached。临时通知可以先等出现再等消失，避免覆盖手册截图。
- `checks` 每个对象仅有一个期望。用 `{"selector":"#qty","value":"18"}` 验证恢复，用 `{"selector":"#submit","enabled":false}` 验证失败保护。`editable` 和 `checked` 也用布尔值。检查选中标签可用 `{"selector":"#sheet","attribute":{"name":"aria-selected","value":"true"}}`。断言数量按 checks 列表统计，不把文件内部的额外复核计入。

## 独立交付与合订的真实恢复

跨场景使用同一 `save_as`。从业务结果出发分为三步。

1. 导出前核对清晰的结果字段，如 `#qty` 的 `value`。若切换到导出面板会卸载字段，先显式校对该字段。导出必须有实质内容检查。
2. 在后续场景实际改变状态，显式检查同一字段的不同结果。不能只按 Tab。记录这幅图供核验。
3. 单独上传前一份备份，检查同一个字段恢复成导出时的完整内容。上传前必须仍是改动值。手工填回、先撤销、只检查导入提示或用 112 冒充 12 均不足以成立。

**V4 随包样例。** 每个 `sample` 使用自己的 `save_as`。例如导出时六箱共 12 件，改成九箱后先在另一次观察中核对 `#total` 的完整 `text` 为“18 件”。下一场景只上传对应样例并正常确认，核对 `#total` 的 `text` 恢复为“12 件”，在恢复结果断言标明该流程真实的 `feature`。只要已有实测结果可用就复用，导出和改动可在同一场景连续做。

`probe` 与解压复测自动从上述断言选出与导出原值相符的业务字段，对照导出时、改动后、上传前和恢复后的实际值。上传时保持该字段可读取。恢复场景只允许一次上传，不填数、不改选项，上传后如需键盘确认只用 Enter、Space、Tab、Shift+Tab 或 Escape。另看该场景的点击是否真的在确认导入，不能用其他按钮还原。若包含多项受影响的明细和小计，另加相应断言。自动核对一个字段不能证明全部数据无误。

**可选合订。** 把恢复图的断言写入[合订依据](bundle.md)。首次合订和 `verify-bundle --replay` 还会复测已声明的恢复过程。V3 普通回放沿用原规则，不能由上传动作推断恢复有效。

只将已核实可随包交接的虚构 JSON 作为试用样例。在 `download` 上附 `"sample":{"name":"装箱示例.json","instruction":"从备份页选择导入，核对件数。"}`，设置 `save_as` 和 `verify.format=json`，用非空 `expect` 比对业务值，并在同一轮从该槽位真正恢复。最终重放按接收人拿到的文件名和内容上传包内样例，同时检查本轮新导出结果。解压后按交付指南再次确认入口与导入步骤。示例另查个人数据和密钥，禁止加入真实客户资料。

## 先分清分享、复核和再编辑

- **分享副本**按接收方能否使用、哪些内容绝不能带出去核对。若必须清除内部标识或隐藏位置，不能为了回到原编辑状态再把它塞进扩展字段。
- **核对当前版本**时，沿用一次导出和下一次改动，重新选择旧件。若设计要求拒绝，核对明确结论和未被覆盖的当前值。允许历史版本对照时，明确显示两份资料的版本和差异。
- **承诺可再编辑**时，读回同一份文件后再改中间一项。看相邻位置是否仍能单独编辑、保留项有没有跟着变。只在承诺了这一能力的原稿或备份上做。

[Wanderer 的修复讨论](https://github.com/open-wanderer/wanderer/pull/1370)展示了两种用途的冲突。连续段合并有助于交接，重新导入却可能丢掉中间编辑点。维护者在仍能保留这些点的条件下处理接续。这是对该项目具体情形的处理。不可由此推断另一款接收软件会跨过缺口画线。不同用途冲突时，保留可编辑的本地原稿，另交符合要求的副本。

## GPX 轨迹与分段文件

先在小型虚构轨迹上标记应保留的点和应分开的段。分别检查单文件和拆分包。即使总点数相同，分段错误或两个同长度文件装反也可能改变用途。优先抽查每个断点两侧的坐标。

```json
[
  {
    "action": "download", "selector": "#single", "suffix": ".gpx",
    "verify": {
      "format": "gpx", "tracks": 1, "segments": [2, 3],
      "waypoints": 0, "times": 0, "elevations": 5,
      "forbidden": ["metadata", "name", "desc", "extensions"],
      "anchors": [
        {"segment": 1, "point": 2, "lat": "0.5", "lon": "-0.001"},
        {"segment": 2, "point": 1, "lat": "0.5", "lon": "0.004"}
      ]
    }
  },
  {
    "action": "download", "selector": "#split", "suffix": ".zip",
    "verify": {
      "format": "gpx-zip", "tracks": 1, "waypoints": 0, "times": 0,
      "forbidden": ["metadata", "name", "desc", "extensions"],
      "files": {
        "A.gpx": {
          "segments": [2], "elevations": 2,
          "anchors": [{"segment": 1, "point": 2, "lat": "0.5", "lon": "-0.001"}]
        },
        "B.gpx": {
          "segments": [3], "elevations": 3,
          "anchors": [{"segment": 1, "point": 1, "lat": "0.5", "lon": "0.004"}]
        }
      }
    }
  }
]
```

- 每份文件必须写 `segments`，按文档顺序列出各段正整数点数，跨轨迹连续编号。可选 `anchors` 的段号和段内点号均从 1 起，经纬度填十进制字符串，按数值精确比对。纬度范围为 [−90, 90]，经度范围为 [−180, 180)。
- 若筛选后应只剩一个匿名航点，用两个虚构航点作对照。例如应保留纬度 0.6、经度 0.2 的位置，剔除纬度 0.6、经度 0.3 的位置。先用 `waypoints` 核对每份数量，再独立查看副本的 `wpt` 经纬度，确认留下的是前者。若仅首份允许带航点，包级写 `"waypoints":0`，首份覆盖为 `"waypoints":1`。当前 `anchors` 只核对轨迹点，数量相同仍可能留错航点。
- `tracks`、`waypoints`、`times`、`elevations` 分别精确核对标准轨迹、航点、时间和高程元素数。时间包括元数据和航点时间，高程包括航点高程。`forbidden` 检查元素和属性的本地名，忽略大小写及命名空间前缀。禁用字段无法排除注释、自由文本或坐标泄露，另行核查敏感内容。
- `files` 必须列全包内文件名。顶层数量约束对每份文件分别生效，成员可覆盖数量约束，禁用名单取并集。ZIP 在内存中逐份读取，仅接受根目录下 1 至 128 份无加密、无注释的普通 GPX 文件，采用存储或 Deflate，中央目录最多 256 KiB。下载量和解压总量各限 16 MiB。ZIP 使用 `verify`，不做 `contains` 文本比对。`sample` 随包试用仍只支持 JSON。
- 按 [GPX 1.1 规范](https://www.topografix.com/GPX/1/1/index.htm) 的轨迹子集处理，要求 UTF-8 XML 1.0、标准命名空间、版本和非空 creator。不接受空轨迹、空段、路线、DTD、外部实体或处理指令。遵循 Python 对 [XML 解析](https://docs.python.org/3/library/xml.html#xml-security) 与 [ZIP 解压](https://docs.python.org/3/library/zipfile.html#decompression-pitfalls) 的安全建议，限制解析深度和文件规模。结构检查不涵盖完整 XSD 和接收端行为。若接收端会合并或忽略分段，另用目标程序核对实际读到的结果。

## 其他导出

- PNG 示例为 `{"format":"png","size":[400,320],"min_colors":3,"opaque":true,"tile":[40,32]}`。按实际用途选择是否检查全不透明和周期平铺，不能用文件名代替像素验证。
- INI 和采用同类分节语法的 WIF 可以用 `{"format":"ini","fields":{"WIF":{"Version":"1.1"}},"sizes":{"WEAVING":3}}`。段名和键值区分大小写，另在兼容程序核对语义，结构检查不能代表设备兼容。
