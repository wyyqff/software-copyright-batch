# 运行环境、恢复与交付的 20 项改进

以下风险发生在不同阶段。按产品目录、打包候选、已发布版本和上游材料分别验证。借鉴 [Playwright 多配置复验](https://playwright.dev/docs/test-projects)、[GitHub 同名产物并发覆盖案例](https://github.com/actions/upload-artifact/issues/506)、[Python 压缩包路径风险说明](https://docs.python.org/3/library/zipfile.html)及 [GOV.UK 提交前复查](https://design-system.service.gov.uk/patterns/check-answers/)。摘要记录便于核对版本，不提供[签名来源证明](https://docs.github.com/en/actions/concepts/security/artifact-attestations)。

| 编号 | 风险 | 解决方法 | 复验入口 |
| --- | --- | --- | --- |
| B01 | 装了浏览器但无法启动或点击 | 以无痕临时页面验证浏览器、点击和结果 | [doctor](../tests/test_doctor.py) `test_real_offline_replay` |
| B02 | OfficeCLI 版本看似可用，文档实际生成失败 | 固定解析工具版本并试建、回读样本文档 | `doctor.py --require word` |
| B03 | 机器能出文档但不能实测分页 | 桌面 Word 核页单独试跑，区分待核页及核页模式 | `test_failed_word_layout_can_still_make_word_copy` |
| B04 | 上游装错版本却执行了不匹配的脚本 | 探测技能名称、版本及关键脚本，不执行上游代码 | `test_json_exit_code_and_upstream_metadata_only` |
| B05 | 总分很高却依赖不可用的设备或无法检验结果 | 先排除明确不可行项，保留具体原因 | [流程测试](../tests/test_flow.py) `test_ranking_veto_and_template` |
| B06 | 规格的三条核心流程与实际测试对不上 | 要求规格与场景的流程集合相等 | `test_spec_and_scene_alignment` |
| B07 | 空断言、空选择器或全为不存在检查仍算验收通过 | 先验证测试计划，拒绝无结果的场景 | [计划测试](../tests/test_visual_rules.py) `test_invalid_assertions_rejected_before_browser` |
| B08 | 焦点跳转错误、控件被盖住或文字被裁切 | 回放真实键盘操作和可访问名称，检测祖先裁切与多点命中 | [浏览器测试](../tests/test_replay_real.py) `test_keyboard_label_and_layout_guards` |
| B09 | 只在小屏使用的文件漏打包 | ZIP 解压后重跑完整六组窗口 | `test_unpacked_narrow_screen_dependency` |
| B10 | 同一项目被多个进程同时发布 | 同项目操作使用操作系统级文件锁 | `test_writer_excludes_competing_publishers` |
| B11 | 候选包写入后还没更新缓存就中断 | 检查待完成记录和实际摘要后恢复候选包状态 | `test_crash_between_staging_and_state` |
| B12 | 成品替换后发布回执没有落盘 | 另存发布意图，识别已写入的目标和意外改动 | `test_crash_between_publish_and_receipt` |
| B13 | 解压复测时材料发生变化 | 对照复核、手册、场景和探测结果前后快照 | `test_change_during_unpack` |
| B14 | 成品用的是旧截图，工作台展示新截图 | 逐张对比实测摘要和包内原图 | `test_compare_archive_screens_against_probe` |
| B15 | 尚在构建就展示旧回执的下载入口 | 读取状态和生成报告条目时持有同项目锁 | `test_cannot_report_on_active_release` |
| B16 | 多项目混跑掩盖待处理项 | 中文工作台区分三种状态，严格退出码，只有通过者显示下载 | `test_dashboard_states_and_escaping` |
| B17 | 模板占位符和电脑个人目录被带给下一位 | 检查手册、表单、检查记录和启动文字 | [批处理测试](../tests/test_batch.py) `test_handoff_excludes_profile_and_template` |
| B18 | 上游生成失败却让旧文档关联到新资料 | 仅在原版相应步骤成功后绑定材料指纹 | [接口测试](../tests/test_bridge.py) `test_business_failure_cannot_rebind_previous_draft` |
| B19 | 上游正式文件缺卷、改动后又被覆盖 | 核对确认记录与所有预期输出，拒绝覆盖被修改的结果 | `test_final_receipt_checks_both_volumes_and_prevents_overwrite` |
| B20 | 旧诊断或上次失败仍显示没有问题 | 诊断记录绑定日期、规则、项目、场景及研究索引，失败或变化时不展示 | `test_diagnostics_never_reuse_stale_or_failed_results` |

复验命令见[本轮记录](iteration-v21.md)。文档诊断与回放检查均为内部工具，必须另行核实权利、开发事实和当期要求。
