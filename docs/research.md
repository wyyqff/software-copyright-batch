# 同类项目考察与实现取舍

调研记录按链接中的 Git 提交固定。16 个仓库均核对了说明和 GitHub 许可元数据，其中 8 个还查看了相关实现。未对它们进行安装测试，以下是阅读结果和本仓库的取舍，不作通过率排名。许可一列仅记录 GitHub 的 SPDX 识别结果，未识别不等于允许复制。复用代码前应核对对应提交的许可证、文件头、贡献历史和上游来源。本仓库没有打包这些项目的源码、模板、徽标或样例。

| 阅读位置 | 许可标识 | 查阅范围 | 对本工具的影响 |
|---|---|---|---|
| [Fokkyp/SoftwareCopyright-Skill](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/ae8575086fc5bc3370328d93452c20903a2cce5a/software-copyright-materials/scripts/extract_code_material.py) | AGPL-3.0 | 说明与源码 | 看完整文件选取、出处和分页。独立实现基于选取清单的分卷，修正末页偏短的问题。 |
| [diyanqi/copyGen](https://github.com/diyanqi/copyGen/blob/3859cf7a93e02d399f2677e028183872548b3014/README.md) | 未识别 | 说明 | README 保留通用框架启动说明。不能从项目名或框架猜测软件功能。 |
| [soultoolman/pyerz](https://github.com/soultoolman/pyerz/blob/03311ce81dda7cba69f2eb0f0bf9c2c5a282a297/pyerz/pyerz.py) | MIT | 说明与源码 | 看源文件发现、注释和文档写入。保留原注释，按真实调用顺序选材。 |
| [duhbbx/miaozhu](https://github.com/duhbbx/miaozhu/blob/92a2f14534e1b3ce585cce3f5336e3c4cc2e0da0/README.md) | Apache-2.0 | 说明 | 参考成套下载体验。排除凭名称生成替代源码的做法。 |
| [yh4922/code_copyright_gen](https://github.com/yh4922/code_copyright_gen/blob/fd998c8322cb4a9f1da656da03f3e33a939a825d/README.md) | MIT | 说明 | 看文件夹出文档这一类入口。多行注释容易误删，程序保留原文。 |
| [Gloridust/eSoftCopyright](https://github.com/Gloridust/eSoftCopyright/blob/0673bb0ee0ab278d7fc50d96cc2cc068b345e080/README.md) | 未识别 | 说明 | 看网页操作和步骤展示。选择本机工具，避免上传业务代码。 |
| [IvanCodesDev/software-certificate-skill](https://github.com/IvanCodesDev/software-certificate-skill/blob/ee7d4636f35210767adc0b5689f8678c68e6f7e6/scripts/capture_web_screenshots.py) | MIT | 说明与源码 | 看实机截图计划、就绪条件、空白检查。另核对了 product_verify.py 的图文检查方式。 |
| [SCDR/sc-codehandler](https://github.com/SCDR/sc-codehandler/blob/49f6d2ea7d5540a1d33acd1383b4731e9a70511e/src/file_handler.py) | 未识别 | 说明与源码 | 看前后读取源码思路。这里在显示宽度折行后再取首尾。 |
| [zephms/ccopyright-software-copyright-application](https://github.com/zephms/ccopyright-software-copyright-application/blob/4a3f170b2a7b9d416200455e192b2fa44dd32490/README.md) | 未识别 | 说明 | 梳理交接时常见疑问。历史模板不作为当前政策依据。 |
| [CharlieJiang/SourceCodeDocxGenerator](https://github.com/CharlieJiang/SourceCodeDocxGenerator/blob/e2ca57aecfdb91b513bdcebbdf05a96b8d6f26ef/README.md) | 未识别 | 说明 | 参考忽略目录和多类文件纳入方式。扫描保留未知文本候选。 |
| [suling-fun/software-copyright-materials-skill](https://github.com/suling-fun/software-copyright-materials-skill/blob/6c9e6e72d8afce7aaccc9831ccd645a6ae2ccb16/scripts/verify_materials.py) | MIT | 说明与源码 | 看文档验证、占位字段检查。采用分模式标识、回读与结构检查。 |
| [CatCatUncle/ruanzhu-kit](https://github.com/CatCatUncle/ruanzhu-kit/blob/13cef6c8307b4a3d324677930abe923ee7224e76/lib/paginate.mjs) | MIT | 说明与源码 | 看中英文行宽差异、按折行计量。另阅读 verify.mjs 的实际页数检查思路。 |
| [na57/chinese-copyright-application-skill](https://github.com/na57/chinese-copyright-application-skill/blob/ae8007f84cdd652762d346ffc1bb3a76c0965446/scripts/generate_copyright_docs.py) | 未识别 | 说明与源码 | 看从项目发现到多文档输出。行业、操作和技术说明由助手核对真实项目。 |
| [Rodert/copyright-forge-skill](https://github.com/Rodert/copyright-forge-skill/blob/12ccf65b2a3b653cc08ad54805e33472d2073738/README.md) | Apache-2.0 | 说明 | 参考功能证据与统一事实来源。每章必须关联运行源码。 |
| [wangling-miao/generate-cn-software-copyright](https://github.com/wangling-miao/generate-cn-software-copyright/blob/e72e63726e662c66921ae004aca5cef382ee7ef8/scripts/validate_materials.py) | MIT | 说明与源码 | 看截图、程序、文档分别验证的思路。使用 ZIP 与本地检查记录分离。 |
| [zsszhp/SoftCopy](https://github.com/zsszhp/SoftCopy/blob/e8714e1baac3fbd9e8a932c7fa2cc47156ee7fe5/README.md) | MIT | 说明 | 参考跨平台分层设计。底稿可单独生成，Word 和实测分页有明确的环境要求。 |

## 四个容易踩的坑

- [pyerz #4](https://github.com/soultoolman/pyerz/issues/4) 涉及入口顺序及注释保留。[code_copyright_gen #1](https://github.com/yh4922/code_copyright_gen/issues/1) 反馈注释过滤。这里显式维护顺序，仅在排版时去空行，交接源码保留原字节。
- [Fokkyp #44](https://github.com/Fokkyp/SoftwareCopyright-Skill/issues/44) 提醒需要关注上游许可。化用方法时避免把相似仓库的宽松标签当作全部上游文件的再许可。开发者如另行集成，需评估衍生、分发和联网服务义务。
- [Fokkyp #47](https://github.com/Fokkyp/SoftwareCopyright-Skill/issues/47) 与 [miaozhu #2](https://github.com/duhbbx/miaozhu/issues/2) 体现申报真实性方面的疑问。讨论帖不代表登记机构意见。原始开发记录和材料制作情况应准确保留，软件不提供隐瞒参与情况或绕过审核的功能。
- [ruanzhu-kit 的核页实现](https://github.com/CatCatUncle/ruanzhu-kit/blob/13cef6c8307b4a3d324677930abe923ee7224e76/lib/verify.mjs) 和 [IvanCodesDev 的独立检查](https://github.com/IvanCodesDev/software-certificate-skill/blob/ee7d4636f35210767adc0b5689f8678c68e6f7e6/scripts/product_verify.py) 都值得对照。在本机复验中，源文件行数、折行后行数和 Word 页数是三个不同的量，最后一页要单独检查。

## 实际调用的项目

直接通过命令调用 [OfficeCLI](https://github.com/iOfficeAI/OfficeCLI/releases/tag/v1.0.151) 生成和校验 Word 文件。用 [Pillow](https://github.com/python-pillow/Pillow) 校验截图。需要采集浏览器页面时才加载 [Playwright Python](https://github.com/microsoft/playwright-python)。压缩包使用 [Python zipfile](https://docs.python.org/3/library/zipfile.html)，按显式清单写入。依赖单独安装，未随本仓库分发。
