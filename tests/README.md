# 回归测试

这里是工坊的整套回归测试，r5.62 从 r5.60 的发布包里拿回来（r5.61 的仓库和发布包里都没有了）。只用 Python 标准库；装了 PyYAML、Pillow 的环境多跑几项，没装的照写明的原因跳过。

```text
python -I -B tests/run_tests.py                         # 在仓库根目录跑整套
python -I -B tests/run_tests.py --package-root <解压后的发布包>   # 拿同一套测试查一个发布包
```

`run_tests.py` 把本目录的 `test_*.py`、技能目录自带的 `skills/novel-workshop/tests/`、对白声纹的 `scripts/dialogue_lint/tests/` 各跑一遍，不重复。CI（`.github/workflows/ci.yml`）配了 Linux 和 Windows 两支跑这一条，构建以后再拿它 `--package-root` 查刚构建的包；r5.62 这一套在 CI 上还没有跑过，未验证。私人禁用词那一项要有仓库外的禁用词清单（见 `tools/private_terms.py`），没有清单时跳过并写明没查。`regression-cases.json` 是回归库：作者实际改稿时报过的失败类型，用新编的中性材料重写，每条指向守着它的测试。

测试只核脚本照写明的做法跑、页面上该有的话在不在，不评价文学质量，也不说明哪一版写得更好。

## r5.62 拿回来时改了什么

r5.60 的测试指向 r5.61 的仓库有 188 项失败（另有 4 项是 r5.62 这一轮自己带出来的）。按原因分四类处理，每处都在测试里留了 `r5.62:` 注释。

### 1. 文件挪了位置：改测试里的路径

- 两个风格包从 `skills/novel-workshop/assets/style-packs/` 挪到了 `optional/style-packs/`，`export_portable.py` 也不再列风格包的文件清单。`test_r547_style_packs.py` 的 `Packaging` 改成核新布局：包不在技能目录里、不在销售清单上，单文件不展开风格包、写明包在哪；`test_r555_package.py` 跟着改。
- r5.60 的单文件在 r5.61 里对应 `export_portable.py --portable-profile full`；默认的聊天核心版只嵌一部分页。核“单文件里有某一页”的几项（`run_tests.py` 的 `Package`、`test_r526`、`test_r533_material_first`、`test_r549_portable`、`test_r554_teacher_review`、`test_r555_editorial_judgment`、`test_r547_style_packs`）改成导出 full 再查。默认版该嵌哪些页，是另一件事，这里没有定。

### 2. r5.61 删掉的根目录文件

r5.61 删了包根目录的 `CHANGELOG.md`、`VERIFICATION.md`、`MERGE-VERIFICATION.md`、`LICENSE-NOTICES.md`、`QUICKSTART.md`、`USAGE.md`、`EXAMPLES.md`，`README.md` 换成了仓库首页（没有“本版”一节，也没有版本行），`SKILL.md` 也不再写版本行。

**纯历史的检查删掉了**（共 63 项）。它们核的是各版变更日志、核验记录里那一版写了什么、版本号在各页是否一致、README 是否把旧版列进“历次版本”。这些文件和版本行都不在了，检查没有对象：

- `test_r557_package.py`、`test_r558_package.py`、`test_r560_package.py` 整个删掉（里面只剩这类检查）；
- `test_r555_package.py`：`Pages` 里核 r5.55 记录和合并核验记录的两项；
- `test_r556_package.py`：`Version` 里两项和整个 `ReleaseNotes`；
- `test_r559_package.py`：`Version` 里四项和整个 `ReleaseNotes`；
- `test_r520_review_repairs.py`：`ReadmeKeepsToTheEntrance`（README 已是仓库首页）；
- `test_r556_rules.py`：`test_the_readme_current_section_is_this_release`；
- `test_r557_rules.py`：`TheExamplesTitle`。

各版说过什么，仓库的 `docs/releases/` 和提交历史里还查得到。

**讲用法的检查留着，等页面回来再跑。** `QUICKSTART.md`、`USAGE.md`、`EXAMPLES.md` 里的升级、退回、整包上传、取回备份、找图示例这些说明，r5.61 删掉以后包里没有了（仓库的 `docs/usage.md` 只有一部分，而且不进包）。核这些说法的地方没有删，改成“包根目录有这一页才核”：页面一回来，检查自己恢复。现在不跑的有：

- `test_r556_rules.py`：`test_upgrade_rollback_upload_and_export` 后半、`test_rolling_back_to_r555_and_to_earlier_releases_is_told_apart` 前半、`test_the_hand_upload_pages_warn_about_a_package_with_its_own_records`、`test_the_root_pages_say_where_it_is_and_how_it_survives_an_upgrade`；
- `test_r560_records.py`：`QUICKSTART.md` 有“可选：使用本地安装脚本”一节；
- `test_r58_review_repairs.py`：`ManualRollbackRestoresOnlyWhatWasBackedUp.test_the_instructions_say_so`；
- `test_r535_starter.py`：`test_the_quick_start`、`test_the_examples`；
- `test_r520_repeated_words.py`、`test_r525_windows.py`、`test_r527_legacy_digests.py`、`test_r558_point_edit.py`、`test_r560_style_cards.py` 里核 `USAGE.md` 的几句；
- `test_r555_package.py`、`test_r559_technique_library.py` 里核 `CHANGELOG.md`、`LICENSE-NOTICES.md` 的几句。

技能页里还指着 `QUICKSTART.md` 的那几句（比如 `references/author-preferences.md`“升级、退回、换包和导出”）测试照旧核着，没有改。

r5.62 后来放回了一页精简的 `QUICKSTART.md`（仓库根目录和包根目录同一份，只讲安装、升级、退回、取回备份），上面列的核 `QUICKSTART.md` 的几项又跑起来了：`test_r556_rules.py` 那四项（`test_the_hand_upload_pages_warn_about_a_package_with_its_own_records` 原先还要 `EXAMPLES.md`，复核以后改成只核 `QUICKSTART.md`）、`test_r560_records.py`、`test_r58_review_repairs.py`（复核以后改成只核 `QUICKSTART.md`“想回到旧版”那一段的手动回退步骤，不再要 `CHANGELOG.md`；README 里“手动回退只换备份目录里有的技能”那一句 r5.61 起没有了，不再核）。精简版不再有“第一次用”那一节，`test_r535_starter.py` 的 `test_the_quick_start` 改成：没有这一节时核它指到 `docs/usage.md`。

`USAGE.md`、`EXAMPLES.md`、`CHANGELOG.md` 作者定了不放回，核它们的检查不会再跑。复核以前这几项是页面不在就 `return`，计在“通过”里；现在整项只核这几页的，页面不在时 `skipTest` 并写明原因，算在“跳过”里（`test_r58_review_repairs`、`test_r556_rules` 里改指 `QUICKSTART.md` 的除外）：`test_r558_point_edit.py` 核 `USAGE.md` 的一项、`test_r555_package.py` 核 `CHANGELOG.md` 的一项、`test_r535_starter.py` 的 `test_the_examples`。一项里只有几句核这几页、别的照常核的（`test_r520_repeated_words.py`、`test_r525_windows.py`、`test_r527_legacy_digests.py`、`test_r560_style_cards.py`、`test_r559_technique_library.py`），那几句不跑，这一项照常计通过。

### 3. 作者认可的三个文件：改哈希和说法

作者认可 r5.61 对 `workflow_guard.py`、`project_state.py`、`install.py` 的改动（`retract` 命令、原生 Windows 支持、安装器新选项）。

- 锁哈希的两处（`test_r554_dialogue.py` 的 `PINNED_FILES_SHA256`、`test_r560_technique_pipeline.py` 的 `UNCHANGED_SHA256`）换成 r5.61 的值，和 `test_r562_locks.py` 一致；这两处 CRLF 按 LF 算。`test_r562_locks.py` 复核以后改成按原始字节算、并核没有 CRLF：交付门按原始字节绑定五个脚本，CRLF 的一份会让对方记下的记录显示 STALE，锁也要看得出来。
- `test_r557_rules.py` 原来守着“`workflow_guard.py` 还没有收回采纳的命令”，改成 `test_the_locked_section_and_retract_say_the_same`：用合成任务跑 `retract`，核上锁节第 5 条的新说法和脚本的实际行为一致。上锁节这一句是作者同意改的。
- `test_r559_maintenance.py`：登记表里 quality-loop 那一条仍是 r5.58 的哈希（`constitution-rules.json` 不改），现在的文字由 `test_r562_locks.py` 锁；`test_r560_technique_pipeline.py` 的整节哈希换成改句以后的值。
- `test_portability.py`：r5.60 的 `project_state.py` 在没有 `fcntl` 的环境里拒跑，演示脚本跟着报 `unsupported_platform`；r5.61 加了 Windows 分支，这一项改成核模拟的 msvcrt 下演示能跑完。只在模拟环境里跑过，没有在 Windows 真机上验证。
- `test_r553_chapter_flow.py`、`test_r527_legacy_digests.py`：跟着 Windows 支持改了页面上的说法（见下）。

### 4. 真问题：改页面和代码

- `SKILL.md`：r5.61 把它从约 48KB 压到约 8KB，节名“可选模块：默认关着”改了（8 处链接断了），路由表、各级必读和十来句别处引用的话整个包里都找不到了。r5.62 以 r5.60 的 `SKILL.md` 为底，补进 r5.61 新加的东西（三段按需加载、`l1-checklist.md`、`drafting-vs-audit.md`、`nw_cli.py`、补现场与分轨速查卡、风格包外置），默认教师照 r5.61 的新说法（从档案读、没写的当次问作者，不写具体模型），去掉版本行。
- 技法卡：r5.61 把模板从约 28KB 压到 4KB，另写了一页指南，压的时候丢了二十来句边界说明（卡和模块谁为准、候选卡至少填哪几栏、只收窄改卡怎样算、交稿时说明用了哪张……）。r5.62 把 `assets/technique-card-template.md` 换回 r5.60 那一份，`references/technique-card-guide.md` 只留“什么时候读模板哪一节”的索引，不另写一份规矩。
- 默认教师：作者认可 r5.61 的方向（公开文件不写工具名、模型名）。`test_r556_rules.py` 的 `TheDefaultTeacher` 改成核新说法，并核没有一页把包内默认写回去；旧测试里的模型名去掉了。复核发现改写时顺手丢了几条跟模型名无关的规则（交初稿时说过的默认不算作者说了用它、说不清的写未知、宿主自己审的不冒充教师、登记过的回传不追改），已补回；“默认教师”段落数的下限原先从 8 降到 3，现在只数技能页、下限 7（技能页现有 7 段），删掉任何一段都会报。
- 单文件开头：r5.61 删了 r5.49 的两样说明（纯聊天不执行脚本、不冒称程序检查；聊天里怎样用风格包、什么时候要换引擎），补回来，风格包的位置改成 `optional/style-packs/`。导出说明里那一行同样补回。两张卡（交付门卡、改稿卡）挪到单文件里 `SKILL.md` 前面，`SKILL.md` 变长以后仍在文件开头附近。
- 保真转换：`l1-checklist.md` 自己用粗体又写了一遍定义，改成只指向 `editing.md`“先定范围”。
- `THIRD-PARTY-NOTICES.md`：许可文件的第二个路径补成完整的包内路径。
- `export_portable.py` 的销售清单漏了 `tests/test_r561_workflow_and_cli.py`（发布构建照样打进包），补上。
- `execution.md`：r5.61 删掉了“r5.24 在作者的 Windows 电脑上跑过一次、r5.25 以后没有重跑”这句，补回，并写明 r5.61 改过的 Windows 分支没有在 Windows 真机上跑过。`chapter-confirmation.md` 同样注明。
- 学习记录：r5.61 的 `learning_loop.py` 把记录里的 JSON 写成缩进的，r5.58 的事件回放出来字节不再一样，读的时候打印的存储版本（记录字节的哈希）也跟着变了。记的内容没有变：`test_r559_learning_loop.py` 改成核解析后的内容和 r5.58 一样、打印的内容除存储版本外一样。这是 r5.61 的不兼容变化，要写进发布说明。

### 这一轮自己带出来的

- `test_r525_windows.py` 要求测试写文件一律用字节，`test_public_repo_gate.py`、`test_r562_locks.py` 里的 `write_text` 和追加模式改了。
- 仓库加了 `.gitattributes`，文本文件在各平台都按 LF 检出，Windows 上检出的脚本和发布包逐字节相同（交付门按 sha256 绑定五个脚本，测试也锁着文件哈希）。例外：三个 Windows 启动脚本 `open-workbench*.cmd` 和 `optional/typesafe-ai/` 的 `LICENSE`、`SKILL.md` 按 CRLF 检出，和 r5.60 的字节相同（r5.61 把它们改成了 LF）。CI 的 Windows 一支没有在这一轮跑过，未验证。

## 拿去查发布包

拿同一套测试 `--package-root` 查本机构建的发布包时，起初有 2 项不过，r5.62 后来都修了：

- `run_tests.py` 的 `Package.test_manifest_and_internal_links`：包里的 `README.md` 原是仓库首页那份，链到包里没有的 `docs/`、`demo/`。现在打包时放的是包内专用的 `tools/package/README.md`。
- `test_r556_package.py` 的 `test_the_package_ships_no_records_and_the_single_file_expands_none`：默认的聊天核心版单文件不嵌作者改法累计那一页，里面本来就没有两份空白格式。测试改成：没嵌这一页时，核单文件开头把它列在“没有内嵌”里；嵌了的（完整版），照旧核空白格式在代码块里。两种都核没有一份记录单独出现。

最近一次（2026-12-03，复核以后，Linux，Python 3.13，配了仓库外的禁用词清单）：在仓库的一份干净克隆上跑 2127 项，跳过 14 项，其余全过；`--package-root` 查同一提交构建的 r5.62 候选包（解到只读目录）2127 项，跳过 9 项，其余全过。CI 上还没有跑过这一套（含查包那一步），未验证。跳过的是条件检查和只核已删页面（`USAGE.md`、`EXAMPLES.md`、`CHANGELOG.md`）的几项。

## r5.62 新加的测试

- `test_r562_locks.py`：作者认可的几个文件和上锁的六节按哈希锁住（原始字节）；`install.py` 锁在修好风格包以后的字节。文件锁、节锁和合成任务跟着 `--package-root` 查包里的文件，`Docs` 一组只读仓库的 `docs/`。
- `test_r562_style_packs.py`：安装器不再丢风格包（r5.60 布局的旧版升级、装后再装、带不带 `--include-style-packs` 升级、本版上装了改过的风格包再加 `--include-style-packs`、`--upgrade --include-style-packs --dry-run` 的预览和真运行一致、r5.61 上丢了风格包的要 `--upgrade --include-style-packs` 才取回）。跟着 `--package-root` 用包里的 `install.py`。旧版是合成的：当前技能目录改一行，再照 r5.60 那样把风格包放进技能目录。
- `test_r562_package_pages.py`：`QUICKSTART.md` 回来了、它和包内 README 的相对链接在仓库和包里都打得开；聊天核心版单文件开头列出的内嵌页和实际内嵌的一致，指向没嵌的页的地方注明“本文件未内嵌”；完整版单文件嵌了全部说明页，构建脚本和发布工作流把它当附件。
- `test_r562_release_tools.py`：发布工作流不覆盖已发布的版本、标签不指向这次构建的提交时停下、只从 main 发且该提交的 CI 通过了才发、`.assets` 里点名的别的提交也要在 main 上且 CI 通过、发布前拿整套测试查要发的包、没有禁用词清单不构建、发布页上的相对链接改成指向这次提交的完整网址；CI 的多行步骤用 bash 并 `set -e`（Windows 默认的 pwsh 只看最后一条命令）、CI 也查刚构建的包（只核工作流的写法，没有在 GitHub 上实际派发过）；`build_release.py` 只打包 git 跟踪的文件；`nw_cli.py scan-chapter` 的台词数和 `dialogue_lines.py` 一致；文档里的平台说法照 CI 写，风格包写“2 个（共 204 个文件）”。
- `test_public_repo_gate.py`（复核以后）：仓库里没有禁用词哈希清单、放在仓库里的清单被拒；规范化以后只留字母和数字，词中间夹分隔符、零宽字符也查得出；GBK、UTF-16 文本照扫；没有清单时 `scan --require` 和 `build_release.py --require-private-terms` 都停下并说明没查。
- `test_r562_version.py`：版本号照 r5.61 改版本号的那几处都改成 r5.62（首页徽章和下载链接、展示页、`docs/tools.md`、`docs/usage.md` 的适用版本、`docs/versions.md`），发布工作流要发的 `docs/releases/r5.62.md` 标题不带“草稿”，r5.61 的发布说明原文不改。

这几项只核文件、页面和安装器的行为，不说明写得更好。Windows、macOS 上没有跑，未验证。

