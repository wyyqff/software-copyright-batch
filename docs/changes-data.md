# 实际操作与数据交接的 20 项改进

[回放器](../skills/software-copyright-batch/scripts/replay.py)使用 [Playwright 输入操作](https://playwright.dev/python/docs/input)和[下载事件](https://playwright.dev/python/docs/downloads)。[格式检查器](../skills/software-copyright-batch/scripts/export_checks.py)按 [Python CSV](https://docs.python.org/3/library/csv.html) 和 [JSON](https://docs.python.org/3/library/json.html) 逐项解析。每个窗口单独保存少量样本，结束后丢弃。只在受信任的软件和测试数据上运行。

在仓库根设置 `$env:SCB_TEST_CHROME='1'` 后运行 `python -m unittest discover -s tests -p test_exports.py -v`。下表最后一列对应[反例和端到端测试](../tests/test_exports.py)。一次测试可包含多个独立输入。另见[实际配置](../skills/software-copyright-batch/references/export-review.md)。

| 编号 | 容易漏掉的错误 | 已实现的改进 | 复验方法 |
| --- | --- | --- | --- |
| D01 | 导出的文件名相同后缀却给错业务对象 | 对照用户最终收到的完整文件名 | `test_real_roundtrip` 改成错误文件名 |
| D02 | 带引号的备注内逗号或换行被拆开 | 按 CSV 语法读取，识别引号损坏 | `test_csv` 备注换行、破损引号 |
| D03 | 表头缺失或重名导致取错列 | 排除空列名和重名列 | `test_csv` 两个 a 列 |
| D04 | 新版字段换序使旧流程错位 | 精确核对列名与列序 | `test_csv` 交换编号和备注 |
| D05 | 只导出第一页 | 校验实际数据行数，排除标题行 | `test_csv` 输入两行却预期一行 |
| D06 | 某行尾列丢失，导入后错位 | 对每条记录核对字段数 | `test_csv` 截去末列 |
| D07 | 全文出现目标数值，却在另一行或列 | 支持指定数据行和列名，缺行也报错 | `test_csv` 指定错误备注和不存在的行 |
| D08 | 导出目标需要制表符或分号 | 可选分隔符，拒绝含糊配置 | `test_csv` 制表符样本 |
| D09 | 备份尾部被截断，或出现非有限数值 | 严格解析完整 JSON，检查数值溢出 | `test_json` 半个对象、NaN、1e999 |
| D10 | 同名字段覆盖上一个值 | 在嵌套对象层检测重复键 | `test_json` 两个 r |
| D11 | 读到版本号却缺少真实业务记录 | 校验 JSON 对象的必需键 | `test_json` 缺少 v |
| D12 | 少导客户或订单 | 独立检查 JSON 列表记录数 | `test_json` 空数组冒充一条记录 |
| D13 | 数组内路径错误或数值被写成布尔值 | 按路径定位，保留严格类型比较 | `test_json` 越界和 true 冒充 1 |
| D14 | 导出的是错误页，扩展名却为 SVG | 校验 XML、SVG 命名空间和根节点 | `test_svg` HTML 伪装和破损 XML |
| D15 | 图纸的物理尺寸、单位或视口变化 | 逐一核对 SVG 根属性 | `test_svg` 1cm 与 2cm |
| D16 | 部分绘图对象被遗漏 | 支持按 SVG 元素类型核计数量 | `test_svg` 一个 path 冒充两个 |
| D17 | 只导出不恢复，未发现备份不可用 | 命名下载并跨场景重新导入原始字节 | `test_real_roundtrip` 导出再导入 [42] |
| D18 | 测试坏文件时误读用户本机文件 | 仅接受内联文本或本次下载，禁止任意路径 | `test_roundtrip_isolation` 及 `test_real_roundtrip` |
| D19 | 旧样本串入下一窗口，超大备份挤占内存 | 按窗口隔离、禁止重名、限制结构化和回读样本 | `test_roundtrip_isolation` 空会话、同名及超限 |
| D20 | 按钮可见却禁用、输入只读、复选框未勾选 | 直接检查原生交互状态和属性 | `test_real_roundtrip` 四种浏览器断言 |

这些检查针对已定义的测试样本。导出内容仍需按领域规则独立复算，SVG 检查也不构成对任意图形文件的安全鉴定。
