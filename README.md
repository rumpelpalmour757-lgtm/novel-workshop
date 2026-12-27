<p align="center">
  <img src="docs/images/logo.svg" alt="" width="84" height="84">
</p>

<h1 align="center">小说写作工坊</h1>

<p align="center"><strong>用你惯用的 AI 写中文小说。从开书大纲、章节初稿到对白修订与跨章核实，每一版有迹可查，最后由作者定稿。</strong></p>

<p align="center">
  <a href="#下载与安装">快速开始</a> ·
  <a href="#交互展示台">交互展示台</a> ·
  <a href="#流程总览">整书流程</a> ·
  <a href="#本地工作台预览">本地工作台</a> ·
  <a href="docs/style-cards.md">风格卡库</a> ·
  <a href="#同系列公开项目">同系列项目</a> ·
  <a href="LICENSE">许可</a>
</p>

<p align="center">
  <a href="docs/versions.md"><img alt="版本 r5.66" src="docs/images/home/badge-version.svg" width="91" height="26"></a>
  <a href="docs/style-cards.md"><img alt="风格卡 83 张" src="docs/images/home/badge-cards.svg" width="101" height="26"></a>
  <a href="docs/tools.md"><img alt="脚本需要 Python 3.9+" src="docs/images/home/badge-python.svg" width="129" height="26"></a>
  <a href="LICENSE"><img alt="许可 MIT" src="docs/images/home/badge-license.svg" width="79" height="26"></a>
</p>

<p align="center">
  <a href="https://rumpelpalmour757-lgtm.github.io/novel-workshop/"><img src="docs/images/home/cta-showcase.svg" width="151" height="38" alt="打开交互展示台（GitHub Pages）"></a>
  <a href="https://github.com/rumpelpalmour757-lgtm/novel-workshop/releases/latest/download/portable-novel-workshop.md"><img src="docs/images/home/portable.svg" width="148" height="38" alt="下载便携版 Markdown"></a>
  <a href="https://github.com/rumpelpalmour757-lgtm/novel-workshop/releases/latest"><img src="docs/images/home/package.svg" width="150" height="38" alt="下载完整包 ZIP（打开最新发布页）"></a>
  <a href="demo/README.md"><img src="docs/images/home/examples.svg" width="138" height="38" alt="查看写作样例"></a>
</p>

<p align="center">
  <sub>两个下载按钮给的是最新已发布的版本。完整包 ZIP 在打开的发布页最下面的 Assets（附件）里，文件名以 novel-workshop-commercial- 开头。仓库里的说明和文件可能比已发布的版本新，各版区别见<a href="docs/versions.md">版本记录</a>。</sub>
</p>

![从开书到完本的循环图：开书三步定方向，单章五步完成 V1 初稿、V2 补现场、V3 磨对白、V4 只读审校与作者定稿入账，卷末核实与全书交付](docs/images/longform-team-workflow.svg)

## 交互展示台

无需安装环境，可直接打开 [线上交互展示台（GitHub Pages）](https://rumpelpalmour757-lgtm.github.io/novel-workshop/)，或下载仓库后离线双击 [docs/index.html](docs/index.html)（零外部依赖、支持明暗双主题）：

- **整书与单章循环**：按步骤浏览开书三步、单章 V1–V4/定稿入账与卷末收束的分工职责。
- **真实改稿逐句对照**：并排查看 `demo/` 里的原稿、去 AI 味修订稿与逐句变化说明。
- **83 张风格卡与起手请求生成器**：按四层上限预览经典组合，一键复制首条改稿或选卡请求。

## 下载与安装

- **在聊天窗口里用。** 上传聊天核心版单文件 [portable-novel-workshop.md](portable-novel-workshop.md)（约 400 KB，只内嵌一部分说明页，开头列着嵌了哪些；要全部说明页的，用发布页上的附件 `portable-novel-workshop-full.md`，r5.62 起），需要选风格卡时另附纯方向索引 [portable-style-cards-directions.md](portable-style-cards-directions.md)（不含示例与过量信号），再贴入构想或原稿。
- **在支持技能文件夹的本地宿主里用。** 下载仓库源码或解压 Release 完整包后，用 Python 3.9+ 运行安装器（只在 Linux 上实测过，Windows、macOS 真机上未验证）：
  - `python install.py --status`（只读地查看已检测到的宿主技能目录里装的版本）
  - `python install.py`（装入默认的宿主技能目录，见 `python install.py --help`）或 `python install.py --dest "你的宿主的技能目录"`
  - `python install.py --all-detected --upgrade`（一次同步全部已检测宿主；如需装入外置题材风格包，追加 `--include-style-packs`）。安装、升级、退回旧版见 [QUICKSTART.md](QUICKSTART.md)，更多说明见[详细用法](docs/usage.md#升级与回退)。
- **常用只读核查统一入口：** `python skills/novel-workshop/scripts/nw_cli.py scan-chapter 稿件.md --deai --handoff`（也可看[本地工作台与检查工具](docs/tools.md)）。

### 安装后的第一条请求

把下面这段和你的原稿一起发给 AI，就能先试一次对白修改。

> 请按小说写作工坊的方法改下面这段对白。保留两个人各自知道的事，也保留最后谈成的条件。请把原句和改句并排给我，我来选。
>
> 〈在这里贴原稿〉

看一个改稿样例。原稿里丁穗说“对上了，一分不差。”修订时她说“对上了”，又补了一句“撕坏的那张也记了。”把两版逐句并排，就能看出少了哪句话、又多给了读者什么信息。[看逐句对照](demo/03-before-after/changes.txt) · [浏览全部样例](demo/README.md)

## 流程总览

只改一段文字时，直接交原稿和要求。多人或多个 AI 合写长篇时，可以按书启用下面这套流程。

1. **开书定方向。** 查同类榜单、拆样章，作者选定方向后，编剧排全书大纲与首卷卷纲。
2. **单章写完一圈。** 群内主笔写 V1 初稿，群外编辑补现场成 V2，再磨对白与节奏成 V3。群内审校交 V4 只读问题单，作者选稿定稿，事实账登记变化，交给下一章。
3. **卷末到完本。** 卷末核对哪些承诺已经兑现、哪些伏笔带入下一卷。最后一卷收束后，作者确认结局与开放项，交付岗整理全书定稿。

各岗位由作者指定，可以交给不同的模型或真人。[查看团队分工和交接模板](docs/longform-team-workflow.md)

## 模块

| 你想做什么 | 从哪里开始 |
| --- | --- |
| 搭大纲、写新章、修改已有稿件 | [详细用法与示例请求](docs/usage.md) · [补现场与分轨速查卡](docs/scene-revision-card.md) |
| 挑一种叙述风格，或给聊天窗口配改稿指令 | [83 张风格卡](docs/style-cards.md) · [两张可复制的指令卡](docs/chat-cards.md) |
| 让 GPT、Gemini 或反重力一个 AI 从开书自动写到完本 | [小说自动循环](docs/auto-loop.md) |
| 逐阶段确认新章，或积累认可的改法 | [章节门、学习循环、示范记忆与对白检查](docs/modules.md) |
| 在本地看稿、核对人物状态、检查修订差异 | [工作台、检查工具与平台限制](docs/tools.md) |
| 找历史版本、校验下载或查看测试范围 | [版本、下载与验证记录](docs/versions.md) |

## 本地工作台预览

解压完整包后可在本地启动只读/审阅工作台，左侧查看分章与任务看板，右侧阅读稿件、核对人物事实账与修订差异（启动方式与平台限制见 [docs/tools.md](docs/tools.md)）：

![小说写作工坊本地工作台界面预览：左侧分章与看板导航，右侧稿件阅读、差异比对与事实状态核查](docs/images/workbench-preview.png)

## 同系列公开项目

- [BJM 通用迁移包](https://github.com/rumpelpalmour757-lgtm/bjm-portable)（[展示台](https://rumpelpalmour757-lgtm.github.io/bjm-portable/)）：可随项目迁移的通用 AI 智能体交付、核对与恢复工作流。
- [AI 协作宪法](https://github.com/rumpelpalmour757-lgtm/rule-conflict-constitution)（[展示台](https://rumpelpalmour757-lgtm.github.io/rule-conflict-constitution/)）：改编自本工坊宪法 NWC-1.7 通用部分的七层优先顺序与五步冲突裁决规范。
- [跨平台网络隐私与本机环境工具包](https://github.com/rumpelpalmour757-lgtm/cross-platform-privacy-environment-kit)（[展示台](https://rumpelpalmour757-lgtm.github.io/cross-platform-privacy-environment-kit/)）：只读环境体检、跨端路由生成、Windows 防泄漏护盾与离线交互工作台。

[反馈问题](https://github.com/rumpelpalmour757-lgtm/novel-workshop/issues) · [MIT 许可](LICENSE)（版权人 Celeste） · [第三方组件与致谢](THIRD-PARTY-NOTICES.md)
