# 可选部分

- [小说自动循环](#小说自动循环)：一个 AI 从开书自动写到完本，给 GPT、Gemini、反重力用。
- 风格包：在 `style-packs/`，怎样用见 [风格包](../skills/novel-workshop/references/style-packs.md)。
- [TypeSafe／Jev 开发扩展](#可选开发扩展typesafejev)：给开发辅助工具的人用。

## 小说自动循环

[`novel-auto-loop/`](novel-auto-loop/SKILL.md) 把[长篇团队流程](https://github.com/rumpelpalmour757-lgtm/novel-workshop/blob/main/docs/longform-team-workflow.md)的单章五步（V1 初稿、V2 补现场、V3 磨对白、V4 只读审校、定稿入账）交给一个 AI 自己走完，不用人在几个 AI 之间传稿。它自成一套，不需要装主包，也不读写主包的事实账和交付记录。

- **怎样装、怎样开始**：见[小说自动循环的用法](https://github.com/rumpelpalmour757-lgtm/novel-workshop/blob/main/docs/auto-loop.md)。
- **和主流程不一样的地方**：作者拍板那一步由 AI 代做，所以稿子只叫“自动定稿”；V4 多半是写稿的同一个 AI 自查，不算独立审稿。
- 要逐阶段自己确认的，照旧用主包，不用这个。

## 可选开发扩展：TypeSafe／Jev

这个目录供开发小说辅助工具的人使用。`typesafe-ai` 提供结构化判断、提取、排序等工作流的开发指导，不负责生成小说正文。

普通创作只需主包里的小说写作工坊。只有需要开发这些功能时，才把 `typesafe-ai` 目录导入目标环境，或在根目录运行安装器并加 `--include-dev`。

真正接入时，需要依据 TypeSafe 当前文档确认服务可用性、账户、接口与费用；本包没有密钥、API 额度或已开通的服务。安装不会调用 API 或安装 SDK。

技能入口：[SKILL.md](typesafe-ai/SKILL.md)。许可证：[LICENSE](typesafe-ai/LICENSE)。这个扩展按它自己的 MIT 许可，版权人 TypeSafe AI，不算进本包版权人的版权声明；见 [第三方组件与许可范围](../THIRD-PARTY-NOTICES.md)。
