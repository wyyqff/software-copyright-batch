# 登记前分流

先辨认本次要办理的事项，再看能否如实作出本件声明。单独报告技术验收、材料缺口与登记限制。登记证书是登记事项的初步证明，[著作权的产生并不以登记为前提](https://www.ccopyright.com.cn/index.php?optionid=1087&page=2)。不得据分流结果判断著作权归属、登记成败或申请是否已撤回。

助手按获准查看的证据提取脱敏事实，未知留空，不要求用户写 JSON。下列字段只供内部核对，不等于官方表单或法定附件清单。凭据核过才记 `true`。不要传入姓名、证件号、签章页图片、原合同、登记号或流水号等。模块不联网、不保存输入、不代签、不提交。

## 调用示例

在 Skill 目录运行 `python scripts/flow.py screen --planned` 可预判一句方向的风险。已有脱敏记录时运行 `python scripts/flow.py screen --record <记录文件>`。`assess` 按项目读取可选的 `plans/<id>/registration.json`。也可在 `scripts` 目录直接测试以下函数。

```python
from registration import evaluate

evaluate()  # 信息不足
evaluate({"planned": True})  # 预计会生成，尚未制作
evaluate({"action": "correction", "notice": "2026-12-01"}, today="2026-12-31")
evaluate({"action": "transfer", "proof": True})  # 尚未分清证书目标
evaluate(
    {
        "action": "transfer",
        "business": "R21",
        "party": "transferor",
        "agent": False,
        "proof": True,
        "registered": False,
    }
)  # 只核合同登记
evaluate(
    origin={"code": "human", "docs": "generated", "form": "unknown"},
    edition={"kind": "new"},
)  # 人工代码仍需单查文档、申请材料
```

`conflict` 表示与已核声明、公开样式或业务范围有冲突风险，或记录相互矛盾。先读 `warnings` 区分实际冲突与预判，再逐项核 `missing`。`unknown` 表示仍有缺项。`review` 只表示可以按提示人工复核。三种结果均有 `never_submit: true`。冲突和缺项不妨碍已授权的工程工作。

## R11 软件著作权登记

`action` 默认 `register`。2027-01-01 复核了[国家版权局登记办法](https://www.ncac.gov.cn/xxfb/flfg/bmgz/202410/t20241015_869486.html)、中国版权保护中心公开公告、[填表说明](https://www.ccopyright.com.cn/index.php?optionid=1081)、[所需文件](https://www.ccopyright.com.cn/index.php?optionid=1080)、申请须知及下方协会对照和湖南省答复。未登录申请系统，未见本件表单和签章页。每批先查公告和指南变化，逐件核对当期表单和签章整页。记录来源、日期、适用业务和未核项。未见实页时留空，不推定其他业务声明相同。

### 先核承诺和制作事实

中心 [2026-03-15 公告](https://www.ccopyright.com.cn/index.php?optionid=999&method=view&optionid=999&auto_id=1524)明确新版申请表自发布之日起施行，正文未列 AI 声明原文或具体字数。[深圳市软件行业协会转发对照](https://www.ssia.org.cn/page52?article_id=2588)所列签章页涉及人的独立开发及未使用 AI 编写代码、撰写文档或生成登记申请材料的声明。以本件当期签章页为准。**即便代码全部手写，仅生成手册或申请材料也要单独提示冲突风险。** 改名、人工复读或删除文字不会改变制作经过。事实与本件承诺冲突时保留内部成果、列明原因，停止正式签署和申报建议。

代码补全、排错等辅助情形边界不明时留存使用记录，向国家登记机构核实。[湖南省工信厅 2026-11-18 答复](https://hunan.gov.cn/hnszf/hdjl/wxszsjh/xjgs/202612/t20261216_1110143998.html)说明省级部门无权预先认定合规。单位申请另查内部制度，例如[江苏大学 2026-03-24 通知](https://zscq.ujs.edu.cn/info/1201/16131.htm)中的承诺和防止相似作品重复申报要求限校内。

### 成稿时最容易混淆的几项

| 核对项 | 操作 |
|---|---|
| 名称与版本 | [填表说明](https://www.ccopyright.com.cn/index.php?optionid=1081)要求全称简明、明确、合法合规，未列统一强制后缀。无简称留空，勿填“无”或重复全称。工具另按忽略空格、大小写和全半角拦截重复。`V1.0` 和 `1.0` 是格式示例，勿因首次登记改版本。逐份比较表、程序、手册、截图和页眉，有无 V 以表中为准。[中心问答](https://www.ccopyright.com.cn/index.php?optionid=1087&page=2)说明独立开发且享有著作权时通常允许同名或近名。仍按本 Skill 要求避开雷同选题。 |
| 字数与内容 | [协会对照表](https://www.ssia.org.cn/page52?article_id=2588)列主要功能由旧版 200 字以内调整为 500–1300 字。内部按非空白字符计算。环境、目的、行业各 ≤50，编程语言 ≤120，技术特点 1–100 为[工具模板](commands.md)的检查值。中心公开说明要求精简完整，未逐项列出这些数字，登录页的实时限制和计数方式待核。不要为凑字数或约 40 项产品目标堆砌功能。 |
| 源程序与文档 | 依[登记办法第 9–12 条](https://www.ncac.gov.cn/xxfb/flfg/bmgz/202410/t20241015_869486.html)和[中心要求](https://www.ccopyright.com.cn/index.php?optionid=1080)，申请表、鉴别材料及相应证明分开核。一般交存取源程序和一种文档，分别按前后各连续 30 页，不足 60 页的那一项交全部。除特定情况外，程序每页至少 50 行、文档至少 30 行。例外交存另查第 12 条。源程序量填软件总行数或总条数，交存页数另算。 |
| 实物和签章 | 对照[常见补正实例](https://help.aliyun.com/zh/copyright-and-patent-service/software-copyright-registration/support/amendments-of-software-copyright-registration)检查代码是否只见框架、操作是否止于登录、图文是否同版、首尾是否缺页，具体按本件通知。[中心申请须知第 4、10 项](https://www.ccopyright.com.cn/index.php?optionid=1057)要求上传申请文件用 PDF。由当事人在线打印确认签章页，保持原内容、格式和打印比例，签章后上传扫描件。内部填表参考和交接 ZIP 均不能替代这一步。 |

### 记录已核实的事实

| 字段 | 取值和范围 |
|---|---|
| `origin`、`edition` | `assurance.json` 的同名关键字参数优先于临时记录，来源矛盾仍提示核实。`code/docs/form` 逐项为 `generated/human/assisted/unknown`。仅辅助且口径不明保留 `assisted`，生成后复核仍属 `generated`。 |
| `page` | 已核本次整页且含对应未使用 AI 声明才填 `no_ai`。未见实页留空，样式不同填 `other`。后两种情形若有生成事实或计划，`conflict` 只就公开样式提示风险。不能作相反承诺。 |
| `rights`、`proof` | 主要权属依据为 `independent/employment/joint/commission/task/transfer/succession`，对应独立、职务、合作、委托、国家机关下达任务、受让、承受或继承。争议用 `disputed`。`proof` 只记录相应依据是否核实。 |
| `agent`、`authorization` | 自办填 `agent: false`，委托代理填 `agent: true`，另核授权范围、权限和期限。委托代理与委托开发分开。 |
| `completed`、`publication` | 该版本全部固定日和著作权人首次公之于众日，用 YYYY-MM-DD。核对销售、网上发布、为销售目的展示等，已发表核地点 `place_checked`，确未发表用 `unpublished`。勿按打包时间猜填。 |
| 修改与继受 | 新作 `edition.kind=new`，修改版 `upgrade` 核前版 `previous` 和改进说明列表 `changes`。修改他人软件核 `third_party` 和许可 `permission`。修改或继受还要核原软件是否登记 `registered`，已登记查原号、原证及历次变更或补充证明 `certificate`。 |

按[填表说明](https://www.ccopyright.com.cn/index.php?optionid=1081)和[所需文件](https://www.ccopyright.com.cn/index.php?optionid=1080)另核申请人资格、身份证明、权项范围、签章、鉴别材料和附件。申请修改版登记时，前版已登记的核原证照片或扫描件。已登记软件发生权利继受时核原证及历次变更或补充证明原件寄回要求，电子证处理另向中心核实。不要把 R44 的电子证规则类推到继受登记。

按[权属问答](https://www.ccopyright.com.cn/index.php?optionid=1087&page=3)核职务开发目标、职责或单位投入并承担责任的事实。委托开发无书面合同或归属约定不明时，著作权由受托人享有，不能仅凭付款认定。合作开发先看协议及可否分割。协商不一致时依[登记办法第八条](https://www.ncac.gov.cn/xxfb/flfg/bmgz/202410/t20241015_869486.html)核不损害其他权利人利益并注明其他权利人的申请方式。权利归属判断与提交证明的要求分别核实。

## 受让与合同登记

`action=transfer` 先核[证书目标和申请人](https://www.ccopyright.com.cn/index.php?optionid=1057)。`business` 未明确时保留两条路线。

- `R11` 核受让方取得的软件著作权，`party=transferee`，继续做上述 R11 检查。直接用 `register` 和 `rights=transfer` 时同样核受让方身份。
- `R21` 只登记转让合同，申请人 `party` 可为转让方 `transferor` 或受让方 `transferee`。`proof` 核合同中的软件名称、版本、权项、地域及生效日期。
- `action=license` 只核 R21 [专有许可合同](https://www.ccopyright.com.cn/index.php?optionid=1098)。核 `exclusive`、许可人 `licensor` 或被许可人 `licensee`，`proof` 核名称、版本、权项、地域和专有许可期限。

R21 按[合同填表说明](https://www.ccopyright.com.cn/index.php?optionid=1093)与[所需文件](https://www.ccopyright.com.cn/index.php?optionid=1092)核 `agent`、`registered`。涉及既往登记时核 `certificate`，包括原证扫描件或原电子证书 PDF。

## 已登记事项的变更或补充

R41 依[变更范围](https://www.ccopyright.com.cn/index.php?optionid=1099)、[申请人及办理方式](https://www.ccopyright.com.cn/index.php?optionid=1109)和[证明要求](https://www.ccopyright.com.cn/index.php?optionid=1108)核 `registered`、`certificate` 和 `same_software`，确认本次权利主体、软件功能和性能不变。不能借变更转移权利或修改既有日期。功能或性能有重要改进可[按需另行登记](https://www.ccopyright.com.cn/index.php?optionid=1087)。

如填 `business` 则填目标业务 `R41`。只在本次涉及权利转移时才以 `rights=transfer/succession` 标明。若工程记录显示曾升级，核实本次要变更的正是已经登记的该升级版后才记 `edition_registered: true`，并继续核对有无新变化。

| `action` | 怎么核 |
|---|---|
| `prefix` | 比较 `previous` 与 `version`，只核增删前缀 V，如 1.0 与 V1.0。 |
| `rename` | `field=software` 核全称或简称。`field=holder` 核同一著作权人或合同当事人的姓名或名称变更，`proof` 核更名证明。 |
| `publish` | 原登记时未发表 `previously_unpublished`，登记后首次发表才补充 `publication` 和地点 `place_checked`。 |

## 在办申请与已完成登记

各业务均核本件签章页，来源记录矛盾仍保留。若在办 R11 补正涉及重新签章，另按 `register` 复核该页。遇到[经办人转述的“建议填写 R43”](https://github.com/Fokkyp/SoftwareCopyright-Skill/issues/34#issuecomment-8177146966)，先按[中心申请须知第 6 项](https://www.ccopyright.com.cn/index.php?optionid=1057)查用户中心的消息原文和“我的登记 → 软件登记”原流水号详情。仅凭建议不能认定申请已撤回、登记机构已决定不予登记或已发出补正通知，也不据此起算补正期限。

- `correction` 依[补正须知](https://www.ccopyright.com.cn/index.php?optionid=1057)和[登记办法第 21、22、31、33 条](https://www.ncac.gov.cn/xxfb/flfg/bmgz/202410/t20241015_869486.html)，以通知发出日 `notice` 为起点，首日不计。第 30 日只作核对点。届满日遇法定节假日顺至节后首个工作日。不可抗力等正当理由延误可在障碍消除后 30 日内请求顺延。区分表格逾期未补正的不予登记情形与其他材料逾期未补正视为撤回。对照站内通知、原副本和流水号详情核实。
- 拟办 [R43 批准前撤回](https://www.ccopyright.com.cn/index.php?optionid=1121)时用 `action=withdraw`，`business` 填原申请 R11、R21 或 R41。核 `approved`、原申请人 `original_applicant`、理由及[共有时共同申请人签章](https://www.ccopyright.com.cn/index.php?optionid=1135)。切勿在线试填。填报撤回后即使未上传签章页或删除撤回申请，原流水号也无法继续办理。
- `revoke` 和 `cancel` 先核 `registered` 和原业务 `business`，对象限 R11 或 R21 的登记。前者按 [R42](https://www.ccopyright.com.cn/index.php?optionid=1118) 用 `decision` 核利害关系及最终司法判决或著作权行政处罚决定。后者按 [R44](https://www.ccopyright.com.cn/index.php?optionid=1140) 用 `holder` 核登记人资格，并核撤销理由及既往变更或补充证明。
- `withdraw` 和 `cancel` 都要核是否共有 `shared`。共有时用 `co_signed` 分别核共同申请人签章或共同登记人同意撤销并签章。R44 的 `certificate_type` 分 `paper`、`electronic`、`lost_paper`。核[纸质原件寄回、电子证无需邮寄](https://www.ccopyright.com.cn/index.php?optionid=1137)。纸证遗失核签章说明 `loss_statement`，电子证可[重新下载](https://www.ccopyright.com.cn/index.php?optionid=1142)。

无法辨明时用 `action=other`，另查[中心业务指南](https://www.ccopyright.com.cn/index.php?optionid=1030)。
