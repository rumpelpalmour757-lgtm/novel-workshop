# 小说写作工坊｜完整包

这是发布页上的完整包（ZIP）里的说明。仓库首页那份 README 链到仓库里的 `docs/`、`demo/`，这两个目录不在包里，所以包里换成这一份：下面的相对链接都指向包里有的文件，仓库里的页面用完整网址。版本号见包根目录 [PACKAGE-MANIFEST.json](PACKAGE-MANIFEST.json) 的 `version`：那里写的是发布标签（如 `r5.64`）；发布说明和版本页写的版本号在前面多一个日期（如 `2026-12-05-r5.64`），指的是同一版。

## 两种用法

- **只在聊天里用。** 上传 [portable-novel-workshop.md](portable-novel-workshop.md)（聊天核心版单文件）；要挑风格卡时另附 [portable-style-cards-directions.md](portable-style-cards-directions.md)（只有方向，不含示例）。聊天核心版只内嵌一部分说明页，开头写着嵌了哪些、没嵌哪些。要全部说明页的，用同一版发布页上的附件 `portable-novel-workshop-full.md`（完整版单文件，较大，不在这个 ZIP 里）。整章或多章任务，先把 [交付门卡](skills/novel-workshop/assets/delivery-gate-card.md) 全文贴进项目指令或对话开头，再上传单文件。单文件不执行脚本；平台没有运行脚本时，程序检查要写成 UNTESTED，不能写成 GREEN。
- **装进支持技能文件夹的本地宿主。** 按宿主的方式导入 [skills/novel-workshop/](skills/novel-workshop/) 和 [skills/darwin-novel-workshop/](skills/darwin-novel-workshop/) 两个完整目录，保留内部文件与层级；有 Python 3.9 或更新版本的，也可以用安装器 `install.py`。安装、升级、退回旧版、到哪里取回备份里的记录，见 [QUICKSTART.md](QUICKSTART.md)。不要仅凭“上传成功”判断技能已经被读取：导入以后在新对话里先让它确认能读到说明。

## 包里有什么

| 文件或目录 | 是什么 |
| --- | --- |
| [skills/novel-workshop/](skills/novel-workshop/) | 写作技能，入口是 [SKILL.md](skills/novel-workshop/SKILL.md)，最高依据是 [工坊宪法](skills/novel-workshop/CONSTITUTION.md) |
| [skills/darwin-novel-workshop/](skills/darwin-novel-workshop/) | 维护扩展：改工坊本身时用，写小说用不到 |
| [optional/style-packs/](optional/style-packs/) | 两个可选风格包，加 `--include-style-packs` 才装；怎样用见 [风格包](skills/novel-workshop/references/style-packs.md) |
| [optional/](optional/README.md) | 另有一个可选的第三方开发扩展，加 `--include-dev` 才装 |
| [install.py](install.py) | 安装器，用法见 [QUICKSTART.md](QUICKSTART.md) |
| [portable-novel-workshop.md](portable-novel-workshop.md)、[portable-style-cards-directions.md](portable-style-cards-directions.md) | 聊天用的两份单文件 |
| [PACKAGE-MANIFEST.json](PACKAGE-MANIFEST.json) | 包里每个文件的 SHA-256，安装器照它核对 |
| [LICENSE](LICENSE)、[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) | 本工坊按 MIT 许可发布（版权人 Celeste）；第三方组件各按自己的许可 |

完整包不带 `tests/`：整套回归测试在仓库的 `tests/` 下，在仓库根目录运行 `python -I -B tests/run_tests.py`。测试只说明脚本照说明工作、条文还在，不说明写得更好。

## 仓库里的页面

- [详细用法与示例请求](https://github.com/rumpelpalmour757-lgtm/novel-workshop/blob/main/docs/usage.md)
- [四个可选模块](https://github.com/rumpelpalmour757-lgtm/novel-workshop/blob/main/docs/modules.md)
- [本地工作台与检查工具](https://github.com/rumpelpalmour757-lgtm/novel-workshop/blob/main/docs/tools.md)
- [版本、下载与验证记录](https://github.com/rumpelpalmour757-lgtm/novel-workshop/blob/main/docs/versions.md)，各版发布说明在 [docs/releases/](https://github.com/rumpelpalmour757-lgtm/novel-workshop/tree/main/docs/releases)
- [反馈问题](https://github.com/rumpelpalmour757-lgtm/novel-workshop/issues)
