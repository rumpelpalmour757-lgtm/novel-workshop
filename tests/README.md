# 回归测试

这里是工坊的整套回归测试，r5.62 从 r5.60 的发布包里拿回来（r5.61 的仓库和发布包里都没有了）。只用 Python 标准库；装了 PyYAML、Pillow 的环境多跑几项，没装的照写明的原因跳过。

```text
python -I -B tests/run_tests.py                         # 在仓库根目录跑整套
python -I -B tests/run_tests.py --package-root <解压后的发布包>   # 拿同一套测试查一个发布包
```

`run_tests.py` 把本目录的 `test_*.py`、技能目录自带的 `skills/novel-workshop/tests/`、对白声纹的 `scripts/dialogue_lint/tests/` 各跑一遍，不重复。CI（`.github/workflows/ci.yml`）配了 Linux 和 Windows 两支跑这一条，构建以后再拿它 `--package-root` 查刚构建的包；r5.62 这一套在 CI 上还没有跑过，未验证。（r5.63 补，2026-12-04：这一句是 r5.62 发布前写的。2026-12-03，r5.62 合并进 `main` 的那个提交在 CI 的两支上都跑完了这一条和查包那一步，结果通过。r5.63 的改动和新加的测试先推送了一回（提交 `ed0efba`，PR #25），2026-12-04 在 CI 的两支上跑完了这一条和查包那一步所在的任务，结果通过；r5.63 作者定了以后做的那一处改动还没有在 CI 上跑过，未验证。）私人禁用词那一项要有仓库外的禁用词清单（见 `tools/private_terms.py`），没有清单时跳过并写明没查。`regression-cases.json` 是回归库：作者实际改稿时报过的失败类型，用新编的中性材料重写，每条指向守着它的测试。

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
- 仓库加了 `.gitattributes`，文本文件在各平台都按 LF 检出，Windows 上检出的脚本和发布包逐字节相同（交付门按 sha256 绑定五个脚本，测试也锁着文件哈希）。例外：三个 Windows 启动脚本 `open-workbench*.cmd` 和 `optional/typesafe-ai/` 的 `LICENSE`、`SKILL.md` 按 CRLF 检出，和 r5.60 的字节相同（r5.61 把它们改成了 LF）。CI 的 Windows 一支没有在这一轮跑过，未验证。（r5.63 补，2026-12-04：r5.62 合并进 `main` 以后，CI 的 `windows-latest` 一支在 2026-12-03 跑完了，结果通过；Windows 桌面真机仍然没有跑过。）

## 拿去查发布包

拿同一套测试 `--package-root` 查本机构建的发布包时，起初有 2 项不过，r5.62 后来都修了：

- `run_tests.py` 的 `Package.test_manifest_and_internal_links`：包里的 `README.md` 原是仓库首页那份，链到包里没有的 `docs/`、`demo/`。现在打包时放的是包内专用的 `tools/package/README.md`。
- `test_r556_package.py` 的 `test_the_package_ships_no_records_and_the_single_file_expands_none`：默认的聊天核心版单文件不嵌作者改法累计那一页，里面本来就没有两份空白格式。测试改成：没嵌这一页时，核单文件开头把它列在“没有内嵌”里；嵌了的（完整版），照旧核空白格式在代码块里。两种都核没有一份记录单独出现。

最近一次（2026-12-03，复核以后，Linux，Python 3.13，配了仓库外的禁用词清单）：在仓库的一份干净克隆上跑 2127 项，跳过 14 项，其余全过；`--package-root` 查同一提交构建的 r5.62 候选包（解到只读目录）2127 项，跳过 9 项，其余全过。CI 上还没有跑过这一套（含查包那一步），未验证。跳过的是条件检查和只核已删页面（`USAGE.md`、`EXAMPLES.md`、`CHANGELOG.md`）的几项。

r5.63 补（2026-12-04）：上面“CI 上还没有跑过”是 r5.62 发布前写的；2026-12-03，r5.62 合并进 `main` 的那个提交在 CI 的 `ubuntu-latest`、`windows-latest` 两支上都跑完了，结果通过。r5.63 的改动先提交、推送了一回（提交 `ed0efba`，PR #25），2026-12-04 在 CI 的 `ubuntu-latest`、`windows-latest` 两支上（Python 3.12）跑完了，结果通过。这以后作者又同意改 `chapter_gate.py` 一处，本机最近一次（2026-12-04，Linux，Python 3.13，配了仓库外的禁用词清单）是在提交 `ed0efba` 加上这一处改动的工作区上跑的，这一处还没有提交：2224 项，跳过 14 项，其余全过；`--package-root` 查本机从这份工作区构建的包 2224 项，跳过 8 项，其余全过。r5.63 作者定了以后做的这一处改动还没有在 CI 上跑过，Windows 一支未验证。（2026-12-05 补：含这一处改动的提交 `f1d1c65` 2026-12-04 推送以后，当天在 CI 的 `ubuntu-latest`、`windows-latest` 两支上（Python 3.12）跑完了，结果通过；这以后只补了这几句说明。）

## r5.62 新加的测试

- `test_r562_locks.py`：作者认可的几个文件和上锁的六节按哈希锁住（原始字节）；`install.py` 锁在修好风格包以后的字节。（r5.63：`chapter_gate.py` 经作者同意改了，它的锁挪到 `test_r563_locks.py`，这里仍然锁另外七个文件和六节。）文件锁、节锁和合成任务跟着 `--package-root` 查包里的文件，`Docs` 一组只读仓库的 `docs/`。
- `test_r562_style_packs.py`：安装器不再丢风格包（r5.60 布局的旧版升级、装后再装、带不带 `--include-style-packs` 升级、本版上装了改过的风格包再加 `--include-style-packs`、`--upgrade --include-style-packs --dry-run` 的预览和真运行一致、r5.61 上丢了风格包的要 `--upgrade --include-style-packs` 才取回）。跟着 `--package-root` 用包里的 `install.py`。旧版是合成的：当前技能目录改一行，再照 r5.60 那样把风格包放进技能目录。
- `test_r562_package_pages.py`：`QUICKSTART.md` 回来了、它和包内 README 的相对链接在仓库和包里都打得开；聊天核心版单文件开头列出的内嵌页和实际内嵌的一致，指向没嵌的页的地方注明“本文件未内嵌”；完整版单文件嵌了全部说明页，构建脚本和发布工作流把它当附件。
- `test_r562_release_tools.py`：发布工作流不覆盖已发布的版本、标签不指向这次构建的提交时停下、只从 main 发且该提交的 CI 通过了才发、`.assets` 里点名的别的提交也要在 main 上且 CI 通过、发布前拿整套测试查要发的包、没有禁用词清单不构建、发布页上的相对链接改成指向这次提交的完整网址；CI 的多行步骤用 bash 并 `set -e`（Windows 默认的 pwsh 只看最后一条命令）、CI 也查刚构建的包（只核工作流的写法，没有在 GitHub 上实际派发过）；`build_release.py` 只打包 git 跟踪的文件；`nw_cli.py scan-chapter` 的台词数和 `dialogue_lines.py` 一致；文档里的平台说法照 CI 写，风格包写“2 个（共 204 个文件）”。
- `test_public_repo_gate.py`（复核以后）：仓库里没有禁用词哈希清单、放在仓库里的清单被拒；规范化以后只留字母和数字，词中间夹分隔符、零宽字符也查得出；GBK、UTF-16 文本照扫；没有清单时 `scan --require` 和 `build_release.py --require-private-terms` 都停下并说明没查。
- `test_r562_version.py`：版本号照 r5.61 改版本号的那几处都改成 r5.62（首页徽章和下载链接、展示页、`docs/tools.md`、`docs/usage.md` 的适用版本、`docs/versions.md`），发布工作流要发的 `docs/releases/r5.62.md` 标题不带“草稿”，r5.61 的发布说明原文不改。（r5.63：核“当前版本号”的那几项挪到 `test_r563_version.py`，这里留下核 r5.62、r5.61 两份发布说明的。）

这几项只核文件、页面和安装器的行为，不说明写得更好。Windows、macOS 上没有跑，未验证。

## r5.63 新加的测试

r5.63 改了章节门 `chapter_gate.py`（上锁的文件，作者同意这一版改三处，后来又同意第四处）和学习记录脚本 `learning_loop.py`，都和记录压缩、归档以后放在记录旁边的外置文件有关。新加的测试一个主题一个文件；都按字节写文件，脚本跟着 `--package-root` 用包里的；Markdown 记录和纯 JSON 记录都测了，但不是每一种情形都在两种记录上各跑一遍。针对行为的那几项，拿 r5.62 的脚本跑是不过的。

- `test_r563_teacher_return_text.py`：教师回传的原文存成了外置文件、文件却丢了、被改了或者引用是手写的，`status` 在 `record_problems` 里写明、带 `text_unreadable`、照常退出；带这样一条回传新展示审稿方案的不收，什么都不写；丢失以前展示的审稿方案照样能确认，审稿确认以后丢的，后面照常走；只查当前作数的回传，放弃的旧初稿上的不报；重记回传以后问题消失、这一章能归档；带着问题的已定稿章不归档；不知道存储目录时不下判断；回传原文写成引用格式的不收，只是提到这种写法的照收；帮助文字里有这一句。复核以后加的一组：文件在那里却读不出的（系统拒绝读的文件，只在有这种文件的系统上跑；测试里模拟的读错误；内容和哈希对得上却不是文字；路径长得系统不收；原处换成了目录），`status` 照常退出并写明，回传可以重记，同一份记录里别的章照常归档。
- `test_r563_pointer_paths.py`：记录里的路径什么形状才用（一张表：绝对路径、`..`、盘符、反斜杠、空段、只有点和空格的段都不用），这一步在碰文件以前做（测试记下读过哪些路径，核存储目录外面的一个也没碰）；`learning_loop.py` 用同一条规则；归档记录不带归档文件 SHA-256 的读成无效记录；归档记录里路径不合形状的，那条路径一次不碰（指着的文件在、哈希也对，也不读），只按文件名到 `learning-history/` 里找：没有就报缺归档文件，同名但内容不对的、装着别的章或别的项目的不读，对得上的读，文件名自己不合形状的是无效记录（作者 2026-12-04 另同意的一处，原来一律是无效记录）；存储目录里的链接照旧跟着走（写明没有管）；r5.62 的脚本写出来的记录照常读。
- `test_r563_archive_names.py`：两个编号不是纯英文数字的章各有各的归档文件；纯英文数字的编号文件名照旧；只差大小写、只差别的字符的编号；分两次归档名字一样；装着别的章的文件不覆盖，嵌套极深、读不成归档的文件也不覆盖，命令不以 Python 报错结束（复核以后加的）；名字上已经有一个命名管道、一个目录或一个指向空处的链接的，不打开、不动它，命令不会一直等下去（第二轮复核以后加的，命名管道那一项只在有这种文件的系统上跑）；名字都被占了就停下、什么都不替换；r5.62 归档过的记录照常读，新归档的章不会盖掉它的文件。
- `test_r563_store_folders.py`：`compact --blobs-dir`、`archive-chapters --history-dir` 指到存储目录外面的被拒绝（`outside_store`）、什么都没写，名字和存储目录开头一样的旁边目录、经链接绕出去的也算外面；默认目录、存储目录里面的自定义目录、存储目录本身照常用；r5.62 把文件写到外面留下的记录，再压缩一次不管用，把文件放回存储目录才读得出。名字带冒号、反斜杠，或者整个名字只有点和空格的目录不收，提示里写明这一类原因。复核以后加的几组：选项的值以 `~` 开头的（`~`、`~/…`、`~名字`，系统里有没有这个用户都一样）照 r5.62 的读法当成叫这个名字的目录，不展开成主目录，不以 Python 报错结束；指的目录在一个绕圈的链接上的，以普通报错结束、什么都不写（Python 3.12 及以前解析这种路径会抛错，另有一项在哪个版本上都模拟这种抛错）；r5.62 用名字带冒号、反斜杠，或者整个名字只有点和空格的自定义目录写出的记录（照 r5.62 留下的样子手工摆出来的，Windows 上起不出这样的名字——照系统的命名规则推的，没有在 Windows 上试过，未验证——这一组在 Windows 上跳过），压缩过的章把文件放进 `learning-blobs/` 就读回来；归档过的章（Markdown、纯 JSON 记录各摆一遍）留在原处或只拷到记录旁边的报缺归档文件，按原名拷进 `learning-history/` 以后读得出，同名但内容不对的不读（包括 r5.62 头一回归档留在 `learning-history/` 里的旧文件：报哈希对不上，换成后来那一个才读得出），两章的归档文件在两个这样的目录里重名的，`learning-history/` 里放了哪一章的就只读得出哪一章，另一章报哈希对不上，先拷一章、重开重新定稿再归档、再拷另一章以后两章都读得出（第四处以后第二轮复核加的）；文件名不合形状的仍是无效记录；拷进去以后作者能重开这一章、重新确认、再归档到默认目录；文件没拷进去的时候同一份记录里别的章照常读、照常归档。归档章这一种原来钉的是“文件放到哪里都读成无效记录”，作者 2026-12-04 定了改，测试跟着改成现在这样。
- `test_r563_locks.py`：`chapter_gate.py` 锁在作者同意的 r5.63 字节（原始字节、没有 CRLF；加上第四处以后的那一份），以前的三个哈希留作历史；r5.62 的文件里有的顶层名字一个没少，多出来的只有四个新函数；它不在交付记录绑定的脚本里；`test_r562_locks.py` 仍然锁另外七个文件；版本页、发布说明、这一页都写着作者同意和哈希锁在哪里。
- `test_r563_skipped_checks.py`：构建工具写进包清单的产品名，是 `test_r556_rules.py` 里“商业包不带作者记录”那一项认的；在构建出来的包上这一项实际跑、不被跳过（仓库里没有包清单，照旧跳过）。CI 里跑整套测试和构建的三步都配了禁用词清单的 secret，查包那一步是其中一步（只核工作流的写法，没有在 GitHub 上实际跑过）。
- `test_r563_version.py`：版本号那几处都是 r5.63；`docs/releases/r5.63.md` 标题不带“草稿”、没有没填的数字、写了没修的和没验证的；r5.62 发布说明发布时的字节一个没动，后来的情况写在末尾带日期的补记里；写过“CI 上还没有跑过”“在 Windows 上没有跑过”的几处后面有带日期的 r5.63 补充；r5.63 要先拷文件才读得出的那种 r5.62 记录，各页都把三种目录名写全（第二轮复核以后加的），发布说明写了作者定的办法；展示页上版本号旁边的日期是这一版的（复核以后加的）。

夹具 `fixtures/r562-written-stores/`：拿 r5.62 的 `learning_loop.py` 实际写出来的两份合成记录（Markdown、纯 JSON 各一份，压缩过、归档过，用的是默认目录，其中一章的编号带空格），用来核“r5.62 用默认目录写出的记录在 r5.63 下照常读”。内容是新编的中性文字。r5.62 用名字带冒号、反斜杠，或者整个名字只有点和空格的自定义目录写出的记录在 r5.63 下要先把外置文件拷进默认目录才读得出（见[发布说明](../docs/releases/r5.63.md#这一版没有修的)），夹具里没有这一种：照系统的命名规则，Windows 不认这样的目录名，放进仓库以后在 Windows 上取不下来（没有在 Windows 上试过，未验证）。

这几项只核记录读不读得出、文件写到哪里、锁着的字节和页面上的说法，不说明写得更好。本机只在 Linux 上跑过（整套用 Python 3.13，这七个文件另用 Python 3.11、3.12 各跑了一遍：加第四处以前跑过一回，2026-12-04 第四处和跟着改的测试都改完以后又各跑了一遍，102 项全过）；CI 的 Windows 一支写这一句时跑过的是提交 `ed0efba`，这以后改的那一处后来也在 CI 的 Windows 一支上跑过了（提交 `f1d1c65`，2026-12-04，通过），真机未验证；macOS 未验证，大小写不分的文件系统没有试过。
