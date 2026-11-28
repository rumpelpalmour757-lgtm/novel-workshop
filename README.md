# <img src="docs/images/logo.svg" alt="" width="38" height="38"> 小说写作工坊

用你惯用的 AI 写中文小说。你可以从一个念头搭大纲，拿一段旧稿磨对白，也可以让几位编辑接力写完整本书。不同版本各自留稿，只有你采纳的正文才进入本书事实账。

**[下载便携单文件](https://github.com/rumpelpalmour757-lgtm/novel-workshop/releases/download/r5.60/portable-novel-workshop.md)** · **[下载完整包 r5.60](https://github.com/rumpelpalmour757-lgtm/novel-workshop/releases/download/r5.60/novel-workshop-commercial-r5.60.zip)** · **[看开书到完本的循环图](docs/images/longform-team-workflow.svg)**

## 下载与安装

- **在聊天窗口里用。** 把便携 Markdown 文件上传到对话，再贴入你的构想或原稿。普通写作只需要能读文件的 AI。
- **在 Codex 或 Claude Code 里用。** 解压完整包，在解压目录用 Python 3.9 或更新版本运行安装器。装到 Codex 用 `python install.py`，装到 Claude Code 用 `python install.py --dest "~/.claude/skills"`。已安装的用户见[升级与回退](docs/usage.md#升级与回退)。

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

<details>
<summary>在首页展开整书循环图</summary>

![整书循环图，含单章五步、下一章、卷末核实与全书交付](docs/images/longform-team-workflow.svg)

</details>

## 模块

| 你想做什么 | 从哪里开始 |
| --- | --- |
| 搭大纲、写新章、修改已有稿件 | [详细用法与示例请求](docs/usage.md) |
| 挑一种叙述风格，或给聊天窗口配改稿指令 | [83 张风格卡](docs/style-cards.md) · [两张可复制的指令卡](docs/chat-cards.md) |
| 逐阶段确认新章，或积累认可的改法 | [章节门、学习循环、示范记忆与对白检查](docs/modules.md) |
| 在本地看稿、核对人物状态、检查修订差异 | [工作台、检查工具与平台限制](docs/tools.md) |
| 找历史版本、校验下载或查看测试范围 | [版本、下载与验证记录](docs/versions.md) |

[反馈问题](https://github.com/rumpelpalmour757-lgtm/novel-workshop/issues) · [MIT 许可](LICENSE) · [第三方组件与致谢](THIRD-PARTY-NOTICES.md)
