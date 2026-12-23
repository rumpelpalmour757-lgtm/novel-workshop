# 三段按需加载纪律：起草态 / 审校改稿态 / 交稿记账态

核心原则来自工坊宪法 [CON-012](../CONSTITUTION.md)：**口吻从作者原文来，细节从现场素材来；边写边对着几十条禁令和流程条文写，写出来的是照章办事的文字。**

整章创作或大幅重写时，把任务严格切分为**阶段 A（起草）**、**阶段 B（审校改稿）**、**阶段 C（交稿记账）**三段，每段只加载当前真正需要的文档：

## 阶段 A：起草态（落笔前）—— 强制轻装

只保留写这一场/这一章真正需要的材料：
1. **声音样本**：作者自己写的原文两三段（[声音样本与现场素材卡](../assets/voice-material-card.md)）。
2. **现场素材**：这一场看得见、摸得到、听得到的东西与出处（同上；若作者交了参考图，按图记实际所见与借取边界）。
3. **分场节拍**：这一场的欲望、阻力、筹码、翻转或变化（[分场节拍卡](../assets/scene-beat-card.md)）。
4. **必需事实与前文接续**：本章工作卡（[正文与场景](drafting.md)“本章工作卡”），不把全书资料库一次灌入。
5. **最多 1–2 张方向提示**（按需）：选中的风格卡方向（`style_cards.py load`，默认不印示例和过量信号）或技法卡上半的“做法”栏。

**本阶段明确不加载**：
- 不加载 `prose-audit.md`、`chinese-punctuation.md`、`revision-passes.md`、`editing.md` 的修辞禁令。
- 不加载 `quality-loop.md`、`execution.md`、`chapter-confirmation.md`、`learning-loop.md`、`editorial-judgment.md` 的交付门和记账契约。
- 技法卡的“失效情境 / 用过头的样子 / 不可搬用”及风格卡过量信号留到写完以后再看。

## 阶段 B：审校改稿态（初稿写完或改已有稿时）—— 只读查改

初稿落定后，切换到审校轮次：
1. 若环境可执行脚本，先运行统一扫描入口定位线索：
   `python3 scripts/nw_cli.py scan-chapter <稿件> --deai [--original <原稿>] [--handoff]`
   （内部汇总 `prose_lint.py`、`punctuation_lint.py`、`dialogue_lines.py`、`chapter_stats.py`（字数和重复）与可选 `detail_check.py` / `fact_guard.py` / `check_chapter_handoff.py`）。
2. 按 [修改的五道工序](revision-passes.md) 查改，读 [模板腔复核](prose-audit.md)、[句式专项](sentence-craft.md)、[中文标点](chinese-punctuation.md) 与 [编辑](editing.md)。
3. 遇到具体动作接不上、空间遮挡或多种参考口径冲突的疑点时，按需只取 [补现场与分轨速查卡](../assets/scene-revision-card.md) 对应一项。
4. **本阶段仍不提前加载** `chapter-confirmation.md`、`learning-loop.md` 记账流水，避免边修句边算章节门状态。

## 阶段 C：交稿记账态（改完准备交付时）—— 状态、六维与门禁

文本定案后，再加载交付与入账文档：
1. 读 [质量循环](quality-loop.md)（六维结论与四项交付状态）与 [执行检查](execution.md)（按需运行 `nw_cli.py gate-status` / `workflow_guard.py`）。
2. 若作者开启了新章七阶段全流程或学习循环，再按需读 [每章七阶段与作者确认](chapter-confirmation.md)（对应：起草态=第 3–4 阶段；审校改稿态=第 5–6 阶段前部；交稿记账态=第 5–7 阶段状态落账）或 [learning-loop.md](learning-loop.md)。
3. 记录 `INPUT_READY / MECHANICAL / EDITORIAL / AUTHOR` 四项状态与表达检查记录，未测项照实标 `UNTESTED`。
