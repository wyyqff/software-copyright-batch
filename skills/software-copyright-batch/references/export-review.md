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
