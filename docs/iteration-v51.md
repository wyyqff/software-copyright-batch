# V5.1　从接收人的操作反查软件

如果文件能导出，对方却看不到后半段，问题出在哪一步？这次把检查前移到选题和界面，再核对下载的真实字节。

## 先验证一个小反例

先问接收工具会保留、忽略还是重新解释哪些关系。把同一笔小样交给两种读法，两者结果相同时，回头检查这项功能是否值得做。例如笔尖抬起再落下，两段之间应当断开。对方按单条曲线读取时会多画一笔。把“格式是否正确”和“接收人是否会看到多出的一笔”拆开判断。

参考 [GPX 1.1 的轨迹段定义](https://www.topografix.com/GPX/1/1/) 和 [OsmAnd 的分段选择](https://osmand.net/docs/user/navigation/setup/gpx-navigation/)。真实工具的选项、版本及导入路径都可能影响结果。讨论某种读法的后果时要标出模拟条件，不能据此给特定设备判定故障。见[功能设计](../skills/software-copyright-batch/references/capabilities.md)。

## 让图形中的差异看得见

- 在[布局样片](../skills/software-copyright-batch/references/visual-plan.md)的 `views` 中使用 `kind: "path"`。每行放唯一标识、横纵坐标和可选段号，顺序和比例保持一致。改布局或点选对象时，核对相邻面板是否仍指向它。不要放真实地点。
- 自动取景要给工具栏和端点标记留空间。用一条向角落延伸的折线切换宽窄窗口，在已有图里找最后一点。可操作的按钮仍然可能盖住它。成功反馈跟随操作区域，切页后再找一次是否残留。[画布与浮层检查](../skills/software-copyright-batch/references/design-review.md)
- 需要带设计说明的离线网页，采图时增加 `--design`。标题校验复用最终交付规则。入口不一致时不会启动浏览器或用待处理标记覆盖原有回执。原回执只能说明上一次采集的版本。

```powershell
python -B scripts/flow.py probe $W --id alpha --design
```

## 验证交接物

使用 [GPX 与 ZIP 下载规则](../skills/software-copyright-batch/references/export-review.md)核对实际文件。先检查段数、段内点数、断口两端坐标，再看航点、时间、高程和禁止携带的字段。总点数相同也可能换序。ZIP 成员须与预期清单一致，按成员读取并限制大小。归档不落地解压。

三种证据分开记录。结构检查能发现丢段、错序锚点或夹带字段。接收模拟说明在一种读法下用户会遇到什么。目标软件实测只说明所测版本与设置的行为。任何一项都不能承诺匿名或登记成功。

版本沿用既有计划格式，普通网页仍可直接 `probe`。续做用 `next` 查看涉及的证据，旧归档只查历史回执。回退可使用 [V5.0 备份](https://github.com/wyyqff/software-copyright-batch/tree/backup/v5-before-v51)。
