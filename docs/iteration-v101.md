# V10.1 · 从实际动作核查效率和界面

## 逐件工作不能借下次摊薄

用户收到不同文件，分别处理再分别交出结果。有反复处理的原文，却没有每周或每月的证据。此时用[逐件记录](../skills/software-copyright-batch/references/demand.md)，保留触发、逐件动作和各自结果。每位报告者都要有自己的证据。汇总同批文件、重试同一次失败、分段迁移、同一张表逐行处理均不满足。

短名单生成 `first_file`，选题与成品用同一组首件成本。举例说，手工十步，软件内部六步，一次配置三步，只省一步。承诺至少省三步就不能立项。后续周转频率未知时只能按一次算。已有同题工具仍然优先，近期国内当事人证据与来源独立性要求保留。非逐件历史记录沿用原算法。

## 同名、同值和同一句标题

- **列表。** 最醒目的文字应能区分候选。把重复的名称降一级，先显示区别；跨页保留短标识，检查导出后接收人还能否分辨。
- **输入。** 路径中的转义字符、编号前缀、没有显示的字段可能制造误命中。用一个短编号和它的长前缀反例，共同检验筛选后的数量及对象。
- **采图。** [查图工具](../skills/software-copyright-batch/references/native-index.md)能读 WPF 位图尺寸，排除完全落在画布外的控件，部分越界标为待看。采集端仍应处理列表裁剪和遮挡。
- **布局。** `window-fit --offscreen` 只接受 WPF 表并校验输出 DPI 与比例。桌面和离屏资料分开。界面贴靠的实际效果仍要查看宽、窄原图。参考 [WPF 布局](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/advanced/layout)与 [RenderTargetBitmap](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/graphics-multimedia/how-to-create-a-bitmap-from-a-visual)。
- **结果。** [四次读数对照](../skills/software-copyright-batch/references/windows-offscreen.md#先看改变过的值)提示固定表头、控制项缺失、拒绝丢值和受保护项改变。输出只含序号、表行、变化模式和提示。需在原图核数字与对应关系，并从接收端读回文件。

```powershell
$flow = 'skills/software-copyright-batch/scripts/flow.py'
python -B $flow window-fit $wide $narrow --offscreen --scale 150 150 --track main result
python -B $flow transition $before $after $denied $corrected --offscreen --change main result --keep neighbor
```

将示例字段换成应用里稳定的 AutomationId。这里的 150 对应 144 DPI 位图。若证据是系统采集表，去掉 `--offscreen`，填写真实显示缩放。工具不操作桌面，也不填审批结论。详见[平台评审](../skills/software-copyright-batch/references/platform-review.md)。

## 发布范围

通用规则、脚本、文档及合成反例进入本版。软件源码、样本、截图和申请文稿保存在独立的本地工作区，均不随版本公开。[回退分支](https://github.com/wyyqff/software-copyright-batch/tree/backup/v10.0-before-v10.1)保留 V10.0。
