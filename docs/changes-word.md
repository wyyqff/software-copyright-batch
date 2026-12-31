# 最终 Word 核对稿的 20 项改进

代码和手册写出后还有打包、复制、缓存复用等环节。[封包复核器](../skills/software-copyright-batch/scripts/word_review.py)直接读最终 ZIP 里的 DOCX，沿[微软 WordprocessingML 文档结构](https://learn.microsoft.com/en-us/office/open-xml/word/structure-of-a-wordprocessingml-document)核对部件，并借鉴[文档检查器对隐私与隐藏内容的处理](https://support.microsoft.com/en-us/office/remove-hidden-data-and-personal-information-by-inspecting-documents-presentations-or-workbooks-356b7b5d-77af-44fe-a07f-9aa4d085966f)。适用于本项目 OfficeCLI 1.0.151 内部核对稿。参数来自本工具的排版方案，不能当作登记机关的通用要求。

`flow.py run` 和 `status` 对 word 与 native 模式都做比对。仓库根运行 `python -m unittest discover -s tests -p test_word_review.py -v` 可复现[部件级故障注入](../tests/test_word_review.py)。

| 编号 | 风险 | 已实现的复核 | 独立反例 |
| --- | --- | --- | --- |
| W01 | 大小写不同的同名部件让阅读器选错 | 对内部部件名做大小写归一后查重 | `test_privacy` 同时包含两个 header1 |
| W02 | 模板夹带旧项目的对象 | 查找嵌入对象、宏和 ActiveX 部件 | `test_privacy` 插入 object.bin 或 VBA |
| W03 | 文档保留批注或协作者信息 | 检查批注与人员部件 | `test_privacy` 插入 comments.xml |
| W04 | 文档属性仍显示上一个软件名 | 对照核实过的全称和版本 | `test_privacy` 替换属性标题 |
| W05 | 作者属性意外出现本机账号 | 核对创建者与最后修改者 | `test_privacy` 用示例人名替换工具名 |
| W06 | 第三方插件写入业务自定义字段 | 核对自定义属性白名单 | `test_privacy` 新增 Customer |
| W07 | 图片或模板依赖外部网络 | 检查外部关系和外部 URI | `test_references` 换成远程地址 |
| W08 | 文档引用已删除内容 | 解析关系路径，核对目标存在性和标识唯一性 | `test_references` 指向不存在的页眉或复用 ID |
| W09 | 首页正常，后续节的设置不同 | 检查本模板应有的独立节数 | `test_print` 额外插入节 |
| W10 | 存在页眉文件但没有挂到正文 | 由正文引用追踪生效的页眉 | `test_references` 错误关系 ID |
| W11 | 页眉写错版本或核对稿标记丢失 | 核对可见页眉的名称、版本和内部标记 | `test_print` 修改页眉文字 |
| W12 | 每一页都印成第 1 页 | 要求页眉具有动态 PAGE 域指令 | `test_print` 换成固定数字 |
| W13 | 后卷从 1 重新编号 | 按源码分卷清单核对起始页 | `test_print` 后卷 31 改成 1 |
| W14 | 用错纸型导致裁切 | 复核纵向 A4 纸面宽高 | `test_print` 缩小纸宽 |
| W15 | 版心被改变导致换行和多页 | 对照核页模板复核四边页边距 | `test_print` 修改左边距 |
| W16 | 删除过的段落仍在修订记录中 | 检查正文和页眉的插入、删除、移动修订 | `test_privacy` 插入修订标志 |
| W17 | 文字在编辑器和打印时表现不同 | 排查隐藏文字标记 | `test_privacy` 设为隐藏 |
| W18 | 前后卷互换或打包时混入别版手册 | 对照实际运行源码选段与手册逐段对齐，校验多余正文 | `test_content_and_images` 改动源码、正文或增加空页段落 |
| W19 | 手册配图在错误段落或被替换 | 按段追踪嵌图关系，比较实测图字节摘要 | `test_content_and_images` 删除图像引用或换图 |
| W20 | 图像越过版心或留下不可见旧图 | 检查显示尺寸，核对媒体与实际引用集合 | `test_content_and_images` 超宽图片及 `test_privacy` 旧图 |

该检查不能替代 Word 的真实分页、逐页目检或对原版正式文件的复核。
