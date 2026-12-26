# 小说自动循环：一个 AI 从开书写到完本

[← 返回首页](../README.md)

把[长篇团队流程](longform-team-workflow.md)的单章五步交给一个 AI 自己走：V1 初稿 → V2 补现场 → V3 磨对白 → V4 只读查硬伤 → 定稿入账，再写下一章，直到全书核对。你给构想，最后看稿。

技能在 [`optional/novel-auto-loop/`](../optional/novel-auto-loop/SKILL.md)。要压缩包和单文件版，在仓库根目录运行 `python tools/build_auto_loop.py`，两个文件出在 `dist/`。

## 装在哪

下面照各家官方说明写（2026-12-26 查）。三家的软件里都没有实际跑过。

| 用什么 | 怎样装 | 能不能一直跑 |
| --- | --- | --- |
| **反重力（Antigravity）** | 把 `novel-auto-loop` 文件夹放进项目的 `.agents/skills/`，或者 `~/.gemini/config/skills/`（所有项目都能用）。[官方说明](https://antigravity.google/docs/skills/) | 能。用 [`/goal`](https://antigravity.google/docs/commands/goal/)，它跑到目标达成才停；要你批准命令时仍会停下来问 |
| **ChatGPT 桌面版、Codex** | 放进项目的 `.agents/skills/`，或者用户目录的 `.agents/skills/`。[官方说明](https://learn.chatgpt.com/docs/build-skills) | 能。用 [`/goal`](https://learn.chatgpt.com/docs/long-running-work)，或者在设置里打开 Persistent mode |
| **Gemini 应用（网页）** | “自定义” → “技能” → “创建” → “上传”，传压缩包。[官方说明](https://support.google.com/gemini/answer/17094296?hl=en) | 一次跑一段。官方没有写有“跑到完成”的命令；停了就说“继续” |
| **只有聊天窗口**（包括不能单独上传技能的 ChatGPT 网页版） | 传单文件版 | 一次几章，靠进度卡接 |

## 开始

反重力、ChatGPT 桌面版、Codex 里新开一个空文件夹当项目，然后发：

```text
/goal 用 novel-auto-loop 技能写一本新书，跑到脚本显示【全书写完】为止，中间不要停下来问我。
30 章，每章 2500 字，10 章一卷。构想：……
```

Gemini 应用里输入 `/` 选中这个技能，发同一段话，去掉开头的 `/goal`。

- 有你自己写的文字，放进书目录的 `样本/`，V1 和 V3 会学它的写法。
- 要固定风格，存成 `设定/风格.md`。都市高武可以直接用 [`urban-martial-style-engines/prompts/`](../optional/style-packs/urban-martial-style-engines/prompts/) 里的一份配方。
- 先跑三章看看：把“跑到【全书写完】为止”换成“先写到第 3 章”。满意了说“接着写到第 30 章”。

## 你什么时候要管

- **看稿**：定稿在 `正文/`，合订在 `全书_自动稿.md`。要改就改 `正文/` 里的，它下次会认出来，照你改的重新记账；合订的那份是自动合出来的，改了会被换掉（旧的收在 `过程/存底/`）。
- **它停下来问**：一章返工两轮还有硬伤才会停。
- **额度或对话到头**：让它“打个进度包”。包里有书也有技能，换到另一个 AI 只传这一个文件，说“解压，照先读我.md 接着写，写到第几章”。

## 和你手工那套比，变了什么

次序和每一步交什么都没变。放到一个 AI 上，有三处不得不变：

1. **拍板由 AI 代做。** 所以稿子记成“自动定稿”。你明说认可哪几章，它才记“作者定稿”。
2. **V4 多半是自己查自己。** 能另开子代理的会另开；开不了的照实标“同一个AI自查”，不算独立审稿。
3. **版本不靠人传，靠文件传。** 脚本管次序，没过关的不让进下一步。

## 脚本能查什么，查不了什么

能查：每版是不是完整的一章，字数，有没有整段重复，V4 引的原句在不在，说改的改了没有，新事实和旧账打不打架，开着的伏笔有没有交代。

查不了：好不好看，对白像不像人，AI 有没有真的重读材料。这些要你读了定。它也不能绕过各家的用量上限。
