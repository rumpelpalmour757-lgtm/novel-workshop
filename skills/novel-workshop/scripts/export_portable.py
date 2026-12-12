#!/usr/bin/env python3
"""Export a complete skill installer or portable package using only Python 3."""

import argparse
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import sys
import tempfile
from urllib.parse import unquote, urlsplit
import zipfile


PROJECT_PREFIX = "assets/project-packs/"
# r5.56: the author's correction records sit in the skill folder again, beside the project packs. They are private like
# the projects: a personal export carries them only with --include-projects, a sale export never does, and the single
# file never expands them. They need no project index (an author may keep records and no project files). They are
# the workshop's notes for the user and go byte for byte: their links are not checked (r5.56 review), unlike the
# links in project files, which must still point into the export.
AUTHOR_RECORDS = PROJECT_PREFIX + "_author/"
PROJECT_LINK_HINT = ("a link in a file under " + PROJECT_PREFIX + " must point to a file that goes into the export; "
                     "write the path in backticks instead of a link, or remove the link, then export again")
SOURCE_NOTES = "assets/third-party/SOURCE-NOTES.md"
GATE_CARD = "assets/delivery-gate-card.md"
# r5.48: the revision card follows the gate card at the top of the single file: in a chat with no scripts it is the
# whole procedure for a de-AI, tightening or immediacy revision, and a long upload is often read from the top.
REVISION_CARD = "assets/revision-card.md"
# r5.55: the package's MIT licence sits in the skill folder too, so every export carries it.
REQUIRED_METADATA = (
    "LICENSE",
    "agents/openai.yaml",
    "assets/icon.svg",
    SOURCE_NOTES,
    "assets/third-party/oh-story-LICENSE.txt",
)
# The visual-materials command line imports its package; the package files ship with it (r5.35).
VISUAL_PACKAGE = (
    "scripts/visual_materials/__init__.py",
    "scripts/visual_materials/adopt.py",
    "scripts/visual_materials/collect.py",
    "scripts/visual_materials/common.py",
    "scripts/visual_materials/dedupe.py",
    "scripts/visual_materials/doctor.py",
    "scripts/visual_materials/providers/__init__.py",
    "scripts/visual_materials/providers/openverse.py",
    "scripts/visual_materials/providers/searxng.py",
    "scripts/visual_materials/rank.py",
    "scripts/visual_materials/review.py",
    "scripts/visual_materials/search.py",
    "scripts/visual_materials/selection.py",
    "scripts/visual_materials/static_reader.py",
    "scripts/visual_materials/verify.py",
)
# Style packs are externalized under optional/style-packs/ (r5.61); use install.py --include-style-packs when desired.
STYLE_PACK_GUIDE = "references/style-packs.md"
STYLE_PACK_PREFIX = "assets/style-packs/"
CHAT_CORE_EXCLUDED_REFS = frozenset({
    "references/execution.md",
    "references/visual-materials.md",
    "references/local-workbench.md",
    "references/file-delivery.md",
    "references/state-storage.md",
    "references/skill-evaluation.md",
    "references/dialogue-lint.md",
    "references/learning-loop.md",
    "references/demonstration-learning.md",
    "references/chapter-confirmation.md",
    "references/editorial-judgment.md",
    "references/market-research.md",
    "references/deconstruction-library.md",
    "references/cover-design.md",
    "references/style-packs.md",
    "references/manuscript-import.md",
    "references/project-bootstrap.md",
    "references/projects.md",
    "references/adversarial-review.md",
    "references/teacher-review.md",
    "references/coaching.md",
    "references/serial-example.md",
    "references/technique-card-guide.md",
    "references/nonlinear-timeline.md",
    "references/parallel-timelines.md",
    "references/serial-production.md",
    "references/short-production.md",
    "references/short-fiction.md",
    "references/progression.md",
    "references/genre-library.md",
    "references/planning.md",
    "references/reference-study.md",
    "references/author-preferences.md",
    "references/continuity.md",
    "references/voice.md",
    "references/quality-loop.md",
    "references/inspiration-library.md",
    "references/style-cards.md",
    "references/characters.md",
    "references/pacing.md",
    "references/chinese-punctuation.md",
})
CHAT_CORE_ASSET_ALLOW = frozenset({
    "assets/scene-beat-card.md",
    "assets/voice-material-card.md",
    "assets/technique-card-template.md",
    "assets/sentence-dialogue-checklist.md",
})
# This is an explicit content profile, not a glob or a claim about sale rights.
# Add a path only after reviewing that file for generic, non-project content.
# r5.55: the tests that came into the skill folder with the merged candidate are listed below after such a review;
# in scripts/dialogue_lint/tests/test_genre_config.py a phrase that might have come from a manuscript and the
# speaker's name were replaced with newly written ones first. tests/test_r555_package.py compares this list with
# the folder.
SALE_FILES = frozenset({
    "LICENSE",
    "tests/test_chapter_gate.py",
    "tests/test_demonstration_memory.py",
    "tests/test_learning_loop.py",
    "tests/test_r554_cross_paragraph_speaker.py",
    "tests/test_r561_windows_and_compact.py",
    "tests/test_r561_workflow_and_cli.py",  # r5.62: shipped by the release build, missing from this list
    "scripts/dialogue_lint/tests/test_attribution_boundaries.py",
    "scripts/dialogue_lint/tests/test_core.py",
    "scripts/dialogue_lint/tests/test_genre_config.py",
    "scripts/dialogue_lint/tests/test_genre_detectors.py",
    "scripts/dialogue_lint/tests/test_installed_integration.py",
    "scripts/dialogue_lint/tests/test_lint_apply_scope.py",
    "scripts/dialogue_lint/tests/test_lint_quote_styles.py",
    "scripts/dialogue_lint/tests/test_lint_review_fixes.py",
    "scripts/dialogue_lint/tests/test_lint_startup.py",
    "scripts/dialogue_lint/tests/test_lint_voice_numbers.py",
    "scripts/dialogue_lint/tests/test_narrative_xian.py",
    "scripts/dialogue_lint/tests/test_patch_guard.py",
    "scripts/dialogue_lint/tests/test_system_brackets.py",
    "references/demonstration-learning.md",
    "scripts/demonstration_memory.py",
    "references/learning-loop.md",
    "scripts/learning_loop.py",
    "references/chapter-confirmation.md",
    "scripts/chapter_gate.py",
    "assets/demonstration-case-template.json",
    "references/editorial-judgment.md",
    "assets/editorial-judgment-template.json",
    "SKILL.md",
    "CONSTITUTION.md",
    "assets/constitution-rules.json",
    "agents/openai.yaml",
    "assets/dashboard/app.js",
    "assets/dashboard/index.html",
    "assets/dashboard/styles.css",
    "assets/dashboard/tokens.css",
    "assets/delivery-gate-card.md",
    "assets/revision-card.md",
    "assets/scene-revision-card.md",
    "assets/icon.svg",
    "assets/fact-ledger-template.json",
    "assets/fact-claims-template.json",
    "assets/chapter-stats-rules-template.json",
    "assets/investigation-table.md",  # r5.51: optional investigation table (CORE), not in the default flow
    "assets/editorial-review-template.json",
    "assets/project-template.md",
    "assets/punctuation-rules-template.json",
    "assets/rule-conflicts-template.json",
    "assets/story-state-template.md",
    "assets/serial-handoff-template.md",
    "assets/reference-source-template.md",
    "assets/sentence-dialogue-checklist.md",
    "assets/nonlinear-timeline-template.md",
    "assets/parallel-timelines-template.md",
    "assets/scene-beat-card.md",
    "assets/voice-material-card.md",
    "assets/inspiration-library-template.json",
    "assets/visual-materials-config.example.json",
    "assets/technique-card-template.md",
    "assets/third-party/INTEGRATION-NOTES.md",
    "assets/third-party/SOURCE-NOTES.md",
    "assets/third-party/oh-story-0.8.4-LICENSE.txt",
    "assets/third-party/oh-story-LICENSE.txt",
    "assets/voice-card-template.md",
    "assets/style-cards/cards.json",
    "references/adversarial-review.md",
    "references/author-preferences.md",
    "references/teacher-review.md",
    "references/characters.md",
    "references/chinese-punctuation.md",
    "references/coaching.md",
    "references/continuity.md",
    "references/cover-design.md",
    "references/deconstruction-library.md",
    "references/drafting.md",
    "references/drafting-vs-audit.md",
    "references/l1-checklist.md",
    "references/technique-card-guide.md",
    "references/dialogue-craft.md",
    "references/dialogue-lint.md",
    "assets/dialogue-lint-config.example.json",
    "scripts/dialogue_lint/run_lint.py",
    "scripts/dialogue_lint/dialogue_core.py",
    "scripts/dialogue_lint/voice_lint.py",
    "scripts/dialogue_lint/dialogue_antipatterns.py",
    "scripts/dialogue_lint/patch_guard.py",
    "scripts/dialogue_lint/genre_profiles.py",
    "scripts/dialogue_lint/system_brackets.py",
    "references/sentence-craft.md",
    "references/stakes.md",
    "references/style-cards.md",
    STYLE_PACK_GUIDE,
    "references/scene-dramaturgy.md",
    "references/revision-passes.md",
    "references/inspiration-library.md",
    "references/visual-materials.md",
    "references/nonlinear-timeline.md",
    "references/parallel-timelines.md",
    "references/editing.md",
    "references/execution.md",
    "references/file-delivery.md",
    "references/genre-library.md",
    "references/local-workbench.md",
    "references/manuscript-import.md",
    "references/market-research.md",
    "references/pacing.md",
    "references/planning.md",
    "references/progression.md",
    "references/project-bootstrap.md",
    "references/projects.md",
    "references/prose-audit.md",
    "references/quality-loop.md",
    "references/reference-study.md",
    "references/serial-production.md",
    "references/serial-example.md",
    "references/short-fiction.md",
    "references/short-production.md",
    "references/skill-evaluation.md",
    "references/state-storage.md",
    "references/voice.md",
    "scripts/export_portable.py",
    "scripts/fact_guard.py",
    # r5.59: the Gemini and Google AI (ACP) side panels were removed from the workbench, with their scripts and launchers.
    "scripts/oh-story/build_chapter_index.py",
    "scripts/oh-story/dashboard-server.mjs",
    "scripts/oh-story/inspect_existing_assets.py",
    "scripts/oh-story/open-workbench-demo.cmd",
    "scripts/oh-story/open-workbench-demo.command",
    "scripts/oh-story/open-workbench-edit.cmd",
    "scripts/oh-story/open-workbench-edit.command",
    "scripts/oh-story/open-workbench.cmd",
    "scripts/oh-story/open-workbench.command",
    "scripts/oh-story/render_relation_chart.py",
    "scripts/oh-story/workbench.mjs",
    "scripts/_platform_io.py",
    "scripts/project_state.py",
    "scripts/state_precheck.py",
    "scripts/chapter_state.py",
    "scripts/chapter_stats.py",
    "scripts/prose_lint.py",
    "scripts/dialogue_lines.py",
    "scripts/detail_check.py",
    "scripts/inspiration_library.py",
    "scripts/inspiration_write.py",
    "scripts/style_cards.py",
    "scripts/visual_materials_cli.py",
    *VISUAL_PACKAGE,
    "scripts/punctuation_lint.py",
    "scripts/rule_register.py",
    "scripts/workflow_guard.py",
    "scripts/delivery_manifest.py",
    "scripts/workflow_demo.py",
    "scripts/nw_cli.py",
    "scripts/check_chapter_handoff.py",
})
EXCLUDED_PARTS = frozenset({
    ".git", ".hg", ".svn", "__pycache__", ".pytest_cache", ".mypy_cache",
    ".ruff_cache", ".cache", ".tox", ".venv", "venv", "node_modules",
})
# Resource links use inline Markdown or reference definitions; paths containing
# spaces use <angle brackets>. Code examples do not declare file dependencies.
INLINE_LINK = re.compile(
    r'!?\[([^\]\n]+)\]\(\s*(?:<([^>\n]+)>|([^\s)]+))'
    r'(?:\s+(?:"[^"\n]*"|\'[^\'\n]*\'))?\s*\)'
)
REFERENCE_DEF = re.compile(
    r'^ {0,3}\[([^\]\n]+)\]:\s*(?:<([^>\n]+)>|(\S+)).*$', re.MULTILINE
)
FRONTMATTER = re.compile(r"\A---\r?\n.*?\r?\n---(?:\r?\n|\Z)", re.DOTALL)

# The opening of the single file. r5.49 adds the last two sentences (style packs and project packs stay out; how to
# use a pack in a chat) and the search line: the rules say "AI 味" and "AI 腔", users also type the other forms, and a plain text
# search only finds the spelling it is given.
# r5.62: r5.61's first sentence said the core writing, revision, punctuation and delivery rules were all expanded and
# nothing else needed reading, but the chat-core file leaves out chinese-punctuation.md and some thirty other pages.
# The opening now says which profile this is and lists what is embedded and what is not (portable_intro); this part
# follows it unchanged.
PORTABLE_INTRO = (
    "具体项目由用户另行提供。"
    "纯聊天模式不执行脚本，不冒称程序检查或自动存档。"
    "风格卡方向索引见同包 `portable-style-cards-directions.md`（只含方向，不含示例和过量信号，避免照抄污染）。"
    # r5.62: r5.61 cut the r5.49 sentences on how to use a style pack in a chat; they are back, with the r5.61 folder.
    "风格包和任何一本书的项目包都不展开在本文件里。"
    "要用风格包，把包里 prompts/ 文件夹中对应的提示词文件整份贴进来：都市高武引擎库照配方用，挑一份 01—10 号配方，它已经带着这个配方要用的引擎，不用另贴引擎文件；实感引擎按“内核＋弹药包”挑一份；两个包同用时，实感引擎那边改用 07_与都市高武同用.md，和引擎库那一份一起贴。本书的主角模板和配方里写的不一样、要换引擎时，不贴配方，改贴 00_底座与目录.md 和选中引擎的 yaml 文件（编号_*.yaml，最多三个）。两个包在完整包的 optional/style-packs/ 下。"
    "末尾的上游许可仅用于保留版权与许可通知，不是写作指令。"
    "许可：本工坊按 MIT 许可发布，Copyright (c) 2026 Celeste，许可全文见技能目录和完整包根目录里的 LICENSE；"
    "第三方组件各按自己的 MIT 许可，见完整包根目录的 THIRD-PARTY-NOTICES.md，本文件末尾附 Oh Story 的版权与许可通知。"
    "单独转发本文件时，请把 LICENSE 一起带上。"
)
PORTABLE_SEARCH_LINE = (
    "同一件事有几种写法：AI味、AI 味、AI腔、AI 腔、模板腔、套话、去AI味、像AI写的。"
    "按文字搜改稿规则时，这几种都搜一遍；规则主要在后文的改稿卡（revision-card.md）和模板腔复核（prose-audit.md）。"
    "照规则找出的句子只是要重读的地方，不是定论；没找出来，也不说明文字没有 AI 味。"
    "改稿前先看改稿卡第 1 条：定范围，再分出逐字锁定的原句、要保住的事实和可以调整的表达；"
    "动作在哪儿断、对白谁在说，改稿卡第 4 条各有一句，和后文的编辑、句式、对白、模板腔复核是同一套说法。"
)


FULL_PORTABLE_NAME = "portable-novel-workshop-full.md"
NOT_EMBEDDED = "本文件未内嵌"


def portable_intro(portable_profile, embedded, left_out):
    """The first paragraph of the single file: which profile, what is embedded, what is not and where to read it."""
    if portable_profile == "full":
        head = ("本文件是完整版单文件：内嵌技能目录里的全部说明页、模板和 assets 下的 JSON（风格包和项目包除外），"
                "后文按来源文件名标记，共 %d 份。请使用内嵌内容，无需另读这些文件。脚本不在本文件里。" % len(embedded))
        return head + PORTABLE_INTRO
    head = ("本文件是聊天核心版单文件，只内嵌下面列出的 %d 份，后文按来源文件名标记；这几份请使用内嵌内容，无需另读。"
            "内嵌的：%s。"
            "没有内嵌的说明页和模板有 %d 份：%s。"
            "后文提到这些页时注明“" + NOT_EMBEDDED + "”。要用它们，上传同一版发布页上的完整版单文件 `"
            + FULL_PORTABLE_NAME + "`，或在完整包的 `skills/novel-workshop/` 下按同名文件读；"
            "两样都没有时，照实告诉作者那一页没有读到，不凭页名猜它写了什么。"
            "其中整章任务必读的中文标点（references/chinese-punctuation.md）和质量循环（references/quality-loop.md）也没有内嵌："
            "本文件里只有别的页提到它们的几句（比如交付门卡、改稿卡里的要求），不是它们的全文。"
            "本地工具文档、脚本与原始 JSON 不在本文件里。") % (
        len(embedded), "、".join(embedded), len(left_out), "、".join(left_out))
    return head + PORTABLE_INTRO


GUIDE = """# 小说写作工坊：迁移说明

这份包将通用方法与具体作品资料分开，可用于新作品或新的 AI 会话。

## 本次导出

- 内容模式：`{mode}`。
- 附带作品资料：{project_status}。
- 文件夹版包含 {core_count} 个通用文件，并保留安装界面、图标、方法、模板、脚本与来源许可资料。

`personal` 默认沿相对链接收集通用资源；作品资料和作者改法累计（`assets/project-packs/_author/`）仅在明确使用 `--include-projects` 时附带。`sale` 仅选择导出器中逐项列明的通用文件，禁止附带项目；新增依赖若不在白名单内会报错，需要人工审查后更新白名单。

此模式只控制打包内容，不是权利认证或可售承诺。本工坊按 MIT 许可发布，全文见 [LICENSE](novel-workshop/LICENSE)；Oh Story 的 MIT 许可见 [oh-story-LICENSE.txt](novel-workshop/assets/third-party/oh-story-LICENSE.txt)；各样材料的来源和几项没有核过的细节见 [SOURCE-NOTES.md](novel-workshop/assets/third-party/SOURCE-NOTES.md)。参考截图未附使用条款，不随包分发。导出命令只生成本地文件，不发布或上架。

## 选择用法

| 目标环境 | 使用方法 |
| --- | --- |
| 支持文件夹式 Skills | 使用 novel-workshop 文件夹，保留内部相对位置，按目标环境支持的方式导入。 |
| 只有聊天、项目指令或附件输入 | 提供 `portable-novel-workshop.md`（聊天核心版），需要风格卡时另附 `portable-style-cards-directions.md`（纯方向索引，不含示例与过量信号），以及当前任务、项目资料与原稿。可选风格包位于完整包的 `optional/style-packs/`，单文件不展开；聊天时要用哪个配方，就把包里 `prompts/` 下对应的那一份提示词整份贴进对话（它已经带着这个配方的引擎，不用另贴引擎文件；要换引擎，改贴 00_底座与目录.md 和选中引擎的 yaml），见 `novel-workshop/references/style-packs.md`“纯聊天和单独使用”。 |
| 换一本小说 | 使用新作品的档案、文风卡和原稿，按题材选择相关方法。 |
| 换AI或会话继续同一作品 | 携带项目档案、文风卡（如有）、状态记录、最新及相关原文，从未完成处接续。 |

## 包含的内容

- `novel-workshop/`：完整文件夹式技能，内部相对位置保持一致。
- `portable-novel-workshop.md`：展开的聊天核心版写作指令，适合直接上传或复制；写作不依赖脚本、网络和特定账户。
- `portable-style-cards-directions.md`：83 张风格卡的纯方向索引（无示例、无过量信号），按需作为第二附件上传。
- `README.md`：本说明及本次归档清单。

附带作品时，项目入口位于 `novel-workshop/assets/project-packs/index.md`。项目是可选资料，只有选定作品时才读取；它们不展开到通用单文件中。

## 开始与恢复

提供材料后可说：“按小说写作工坊处理。本轮润色，保留情节、人物动机和信息顺序，只交正文。”也可指定只分析、续写、设计卷纲或检查衔接。

需要长期跟踪时说：“为这部作品开启持续维护，草稿与已采纳状态分开记录。”只需开启一次；新会话仍需带上记录和相关原稿。

起草、核查和修订可由一个AI顺序完成。多代理不是使用条件；自查不能声称独立验证。检查过程默认留在内部，不附在小说正文后。

有 Python 时可按 references/execution.md 使用 workflow_guard.py 检查明确条件、保存修订额度和恢复点。程序只核对已声明的条件，文笔、张力和人物逻辑仍需审稿；纯聊天版保留相同方法与文本交接，不宣称程序检查已执行。恢复时携带原任务状态，避免重复计数。

prose_lint.py 只提示重复段落、遗留占位和项目指定表达；punctuation_lint.py 只定位标点格式错误和句子切碎等复核线索；fact_guard.py 只比对声明过的事实主张与已采纳事实账；rule_register.py 只核对规则文件的冲突登记表自己说的话对不对得上。结果都不是AI来源检测或文笔裁决。整章及以上的交付按 references/quality-loop.md 写四项状态，未执行的检查写 UNTESTED。作者偏好按范围携带，小说事实只随具体项目走。

多人或多代理维护项目状态时，按 references/state-storage.md 使用 project_state.py 的读版本、条件保存与冲突合并。仅在支持的本地文件环境且各写入方遵循同一协议时有效；纯聊天、绕过脚本或跨机器同步不具备该保证。升级方法按 references/skill-evaluation.md 做旧新同题匿名对照；导出文档按 references/file-delivery.md 检查实际最后版本。

## 更新后重新导出

文件夹版中，在 novel-workshop 目录运行：

```bash
python3 scripts/export_portable.py /目标目录/novel-workshop-portable.zip
python3 scripts/export_portable.py /目标目录/novel-workshop-sale.zip --mode sale
python3 scripts/export_portable.py /目标目录/novel-workshop-install.zip --format install
```

默认 `--mode personal --format portable`。需要附带项目时加 `--include-projects`，不可与 `--mode sale` 同用。`--format install` 只生成 `novel-workshop/` 技能目录；两种格式均保留完整界面与打包元数据。新增资源须以相对 Markdown 链接接入主文件或参考文件；个人模式沿链接收集，可售候选模式另受固定白名单约束。缺失引用或越界路径会报错并保留旧包；导出成功时更新指定 ZIP。纯聊天单文件不包含可执行脚本，重新导出请使用文件夹版。

安装入口取决于目标环境。迁移的是方法与资料，不是原对话记忆，也不保证不同模型产生相同文笔。

## 归档文件清单

{inventory}
"""


def outside_fences(text):
    """The lines of text that are not inside fenced code blocks."""
    lines = []
    fence = None
    for line in text.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if marker:
            token = marker.group(1)
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = None
            continue
        if fence is None:
            lines.append(line)
    return lines


def prose_only(text):
    """Ignore fenced and inline code when discovering resource links."""
    return re.sub(r"(`+).*?\1", "", "\n".join(outside_fences(text)))


def module_title(text):
    """A Markdown module's own title: its first level-one heading outside code, or None."""
    frontmatter = FRONTMATTER.match(text)
    for line in outside_fences(text[frontmatter.end():] if frontmatter else text):
        heading = re.match(r"^ {0,3}#[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$", line)
        if heading:
            return heading.group(1)
    return None


def module_titles(core):
    """Title of every Markdown file in core, keyed by its path in the skill."""
    titles = {}
    for relative, data in core.items():
        if PurePosixPath(relative).suffix.lower() == ".md":
            title = module_title(data.decode("utf-8"))
            if title:
                titles[relative] = title
    return titles


def link_targets(text):
    text = prose_only(text)
    for pattern in (INLINE_LINK, REFERENCE_DEF):
        for match in pattern.finditer(text):
            yield match.group(2) or match.group(3)


def local_target(relative, target):
    """Resolve a local file link without allowing it to leave the package."""
    url = urlsplit(target)
    if url.scheme or url.netloc:
        if url.scheme == "file":
            raise ValueError(f"Use a relative resource link in {relative}: {target}")
        return None
    if not url.path:
        return None
    path = unquote(url.path)
    if "\\" in path or path.startswith("/"):
        raise ValueError(f"Resource path must be relative in {relative}: {target}")
    joined = posixpath.normpath(str(PurePosixPath(relative).parent / path))
    if joined == ".." or joined.startswith("../"):
        raise ValueError(f"Resource escapes package in {relative}: {target}")
    return joined


def excluded_path(relative):
    path = PurePosixPath(relative)
    return (bool(EXCLUDED_PARTS.intersection(path.parts))
            or path.suffix.lower() in {".pyc", ".pyo"}
            or path.name in {".DS_Store", "Thumbs.db"})


def read_resource(root, relative, mode="personal"):
    if excluded_path(relative):
        raise ValueError(f"Cache or environment file cannot be packaged: {relative}")
    source = root / relative
    try:
        resolved = source.resolve().relative_to(root.resolve()).as_posix()
    except ValueError as exc:
        raise ValueError(f"Resource escapes skill directory: {relative}") from exc
    if excluded_path(resolved):
        raise ValueError(f"Resource resolves to an excluded file: {relative}")
    if mode == "sale" and resolved not in SALE_FILES:
        raise ValueError(f"Sale resource resolves outside the whitelist: {relative}")
    if not source.is_file():
        raise FileNotFoundError(f"Missing linked resource: {relative}")
    return source.read_bytes()


def resource_dependencies(relative, data):
    if PurePosixPath(relative).suffix.lower() == ".md":
        for target in link_targets(data.decode("utf-8")):
            linked = local_target(relative, target)
            if linked is not None:
                yield linked
    if relative == "scripts/learning_loop.py":
        yield from (
            "scripts/_platform_io.py",
            "scripts/chapter_gate.py",
            "scripts/demonstration_memory.py",
            "scripts/project_state.py",
        )
    if relative == "scripts/project_state.py":
        yield "scripts/_platform_io.py"
    if relative == "scripts/dialogue_lint/run_lint.py":
        yield from (
            "scripts/dialogue_lint/dialogue_core.py",
            "scripts/dialogue_lint/voice_lint.py",
            "scripts/dialogue_lint/dialogue_antipatterns.py",
            "scripts/dialogue_lint/patch_guard.py",
            "scripts/dialogue_lint/genre_profiles.py",
            "scripts/dialogue_lint/system_brackets.py",
        )
    if relative == "scripts/visual_materials_cli.py":
        yield from VISUAL_PACKAGE
    elif relative == "agents/openai.yaml":
        # The only file references in the agent interface are root-relative icons.
        for match in re.finditer(r"^\s*icon_(?:small|large):\s*(.+?)\s*$",
                                 data.decode("utf-8"), re.MULTILINE):
            target = match.group(1).strip()
            if target[:1] in {"'", '"'}:
                if len(target) < 2 or target[-1] != target[0]:
                    raise ValueError("Malformed icon path in agents/openai.yaml")
                target = target[1:-1]
            else:
                target = target.split(" #", 1)[0].rstrip()
            linked = local_target("SKILL.md", target)
            if linked is not None:
                yield linked


def collect_core(root, mode="personal"):
    """Follow personal dependencies or enforce the fixed sale content profile."""
    if mode not in {"personal", "sale"}:
        raise ValueError("mode must be personal or sale")
    resources = {}
    pending = sorted(SALE_FILES) if mode == "sale" else ["SKILL.md", *REQUIRED_METADATA]
    while pending:
        relative = pending.pop(0)
        if relative in resources:
            continue
        if relative.startswith(PROJECT_PREFIX):
            raise ValueError("Keep optional project links in the optional project index")
        if mode == "sale" and relative not in SALE_FILES:
            raise ValueError(f"Sale dependency is not in the whitelist: {relative}")
        data = read_resource(root, relative, mode)
        resources[relative] = data
        pending.extend(resource_dependencies(relative, data))
    return resources


def plain_links(text, relative="SKILL.md", titles=None, embedded=None):
    """Use labels for internal links whose Markdown is embedded below.

    r5.49: the single file marks each module by its file name, so a label that is neither the target's file name
    nor the target module's own title keeps the file name in parentheses: 质量循环（quality-loop.md）. relative is
    the file the text comes from (to resolve its links); titles maps skill paths to module titles (module_titles).
    r5.62: embedded, when given, is the set of skill paths the single file embeds; a link to a Markdown page outside
    it is marked "本文件未内嵌", so the chat-core file does not send the reader to a page it does not carry.
    """
    titles = titles or {}

    def is_external(target):
        url = urlsplit(target)
        return bool(url.scheme or url.netloc)

    def words(value):
        return " ".join(value.replace("`", "").split()).strip("*_ ").casefold()

    def named(label, target):
        path = unquote(urlsplit(target).path)
        name = PurePosixPath(path).name
        if not name or name in {".", ".."} or path.endswith("/"):
            return label  # an anchor in the same file, or a folder
        try:
            resolved = local_target(relative, target)
        except ValueError:
            resolved = None
        missing = (embedded is not None and resolved is not None and resolved.endswith(".md")
                   and resolved not in embedded)
        if name.casefold() in label.casefold():
            return label + ("（" + NOT_EMBEDDED + "）" if missing else "")  # a label that already names the file
        title = titles.get(resolved)
        if title is not None and words(label) == words(title) and not missing:
            return label  # the module's own title is searchable as it is
        return label + "（" + name + ("，" + NOT_EMBEDDED if missing else "") + "）"

    def replace_inline(match):
        target = match.group(2) or match.group(3)
        return match.group(0) if is_external(target) else named(match.group(1), target)

    definitions = {
        m.group(1).casefold(): m.group(2) or m.group(3)
        for m in REFERENCE_DEF.finditer(text)
    }

    def replace_reference(match):
        label = match.group(1)
        identifier = (match.group(2) or label).casefold()
        target = definitions.get(identifier)
        return named(label, target) if target and not is_external(target) else match.group(0)

    text = REFERENCE_DEF.sub(
        lambda m: m.group(0) if is_external(m.group(2) or m.group(3)) else "", text
    )
    text = INLINE_LINK.sub(replace_inline, text)
    return re.sub(r"\[([^\]\n]+)\](?:\[([^\]\n]*)\])?", replace_reference, text)


def validate_links(entries):
    for relative, data in entries.items():
        if PurePosixPath(relative).suffix.lower() != ".md" or relative.startswith("novel-workshop/" + AUTHOR_RECORDS):
            continue
        project = relative.startswith("novel-workshop/" + PROJECT_PREFIX)
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            if not project:
                raise
            raise ValueError(f"{relative} is not UTF-8 text (byte {exc.start}); save it as UTF-8, or move it out of "
                             f"{PROJECT_PREFIX}, then export again") from exc
        for target in link_targets(text):
            try:
                linked = local_target(relative, target)
            except ValueError as exc:
                if not project:
                    raise
                raise ValueError(f"{exc}; {PROJECT_LINK_HINT}") from exc
            if linked is not None and linked not in entries:
                raise FileNotFoundError(f"Broken archive link: {relative} -> {target}"
                                        + (f"; {PROJECT_LINK_HINT}" if project else ""))


def project_files(root):
    """The files under assets/project-packs/ an export with --include-projects carries (caches left out)."""
    projects = Path(root) / PROJECT_PREFIX
    found = []
    for source in sorted(projects.rglob("*")) if projects.is_dir() else []:
        if source.is_file():
            relative = source.relative_to(root).as_posix()
            if not excluded_path(relative):
                found.append(relative)
    return found


def render_style_cards_directions(cards_bytes):
    """Render pure-direction style card index (no examples, no overuse signals) for chat-only environments."""
    data = json.loads(cards_bytes.decode("utf-8"))
    layers = data.get("layers", {})
    cards = data.get("cards", [])
    layer_order = ("base", "voice", "device", "scene")
    lines = [
        "# 小说写作工坊：风格卡纯方向索引",
        "",
        "说明：仅包含适用场景与叙述/句法/取材方向；**不含示例句、示范段与过量信号**（防照抄污染），"
        "也**不作禁词表**。写一场前按需挑选（base/voice/device 各至多 1 张，scene 至多 2 张；"
        "有作者原文或本书文风卡时 base/voice 默认不挑）。",
        "",
    ]
    by_layer = {layer: [] for layer in layer_order}
    for card in cards:
        by_layer.setdefault(card.get("layer", "scene"), []).append(card)
    for layer in (*layer_order, *(k for k in by_layer if k not in layer_order)):
        group = by_layer.get(layer) or []
        if not group:
            continue
        label = layers.get(layer, layer)
        lines.extend([f"## {label}（{layer}，{len(group)} 张）", ""])
        for card in sorted(group, key=lambda c: c.get("id", "")):
            triggers = "；".join(card.get("scene_triggers") or [])
            conflicts = "、".join(card.get("conflicts_with") or [])
            clause = (card.get("syntax_metrics") or {}).get("avg_clause_length", "")
            head = f"### {card.get('name', '')} (`{card.get('id', '')}` · domain: {card.get('domain', '')})"
            lines.append(head)
            if triggers:
                lines.append(f"- 适用场景：{triggers}")
            if clause:
                lines.append(f"- 句子分句参考：{clause} 字")
            if conflicts:
                lines.append(f"- 不与同用：{conflicts}")
            sections = card.get("sections") or {}
            for key, title_ in (
                ("subtext_logic", "叙述逻辑"),
                ("lexical_map", "名词取材"),
                ("kinetic_verbs_text", "动作"),
                ("somatosensory", "感官"),
                ("syntax_rhythm", "句法节奏"),
            ):
                val = (sections.get(key) or "").strip()
                if val:
                    lines.append(f"- **{title_}**：{val}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def export(root, output, include_projects=False, mode="personal", format="portable", portable_profile="chat-core"):
    if mode not in {"personal", "sale"}:
        raise ValueError("mode must be personal or sale")
    if format not in {"portable", "install"}:
        raise ValueError("format must be portable or install")
    if portable_profile not in {"chat-core", "full"}:
        raise ValueError("portable_profile must be chat-core or full")
    if mode == "sale" and include_projects:
        raise ValueError("--include-projects cannot be combined with --mode sale")
    root, output = Path(root), Path(output)
    core = collect_core(root, mode)
    main = core["SKILL.md"].decode("utf-8")
    frontmatter = FRONTMATTER.match(main)
    if not frontmatter:
        raise ValueError("SKILL.md frontmatter is missing or incomplete")
    entries = {"novel-workshop/" + name: data for name, data in core.items()}
    project_status = "否"
    if include_projects:
        projects = root / PROJECT_PREFIX
        carried = project_files(root)
        if not carried:
            raise FileNotFoundError("--include-projects found no files in assets/project-packs/")
        records = [relative for relative in carried if relative.startswith(AUTHOR_RECORDS)]
        if len(records) < len(carried) and not (projects / "index.md").is_file():
            raise FileNotFoundError("--include-projects requires assets/project-packs/index.md "
                                    "(only the author's records in assets/project-packs/_author/ go without it)")
        for relative in carried:
            entries["novel-workshop/" + relative] = read_resource(root, relative)
        if not records:
            project_status = "是（仅文件夹版）"
        elif len(records) < len(carried):
            project_status = "是（仅文件夹版），含作者改法累计 `novel-workshop/" + AUTHOR_RECORDS + "`"
        else:
            project_status = "只带作者改法累计（仅文件夹版，`novel-workshop/" + AUTHOR_RECORDS + "`），没有作品资料"

    if format == "portable":
        titles = module_titles(core)
        # r5.62: decide first what goes in, so the opening can list it and links to pages left out can say so.
        order = [name for name in (GATE_CARD, REVISION_CARD, "SKILL.md") if name in core]
        for relative in sorted(core):
            suffix = PurePosixPath(relative).suffix.lower()
            if relative in {"SKILL.md", SOURCE_NOTES, GATE_CARD, REVISION_CARD, "assets/third-party/oh-story-LICENSE.txt"}:
                continue
            if relative.startswith(STYLE_PACK_PREFIX):
                continue  # the style packs stay in the folder version (see references/style-packs.md)
            if portable_profile == "chat-core":
                if relative in CHAT_CORE_EXCLUDED_REFS:
                    continue
                if relative.startswith("assets/") and relative not in CHAT_CORE_ASSET_ALLOW:
                    continue
                if suffix in {".md", ".txt"}:
                    order.append(relative)
            elif suffix in {".md", ".txt"} or (suffix == ".json" and relative.startswith("assets/")):
                order.append(relative)
        embedded = set(order) | ({SOURCE_NOTES} if portable_profile == "full" else set())
        left_out = sorted(r for r in core if r.endswith(".md") and r not in embedded
                          and not r.startswith(STYLE_PACK_PREFIX))
        single = [
            "# 小说写作工坊：便携单文件版",
            portable_intro(portable_profile, order, left_out),
            PORTABLE_SEARCH_LINE,
        ]
        # The gate card is short and must stay near the top of a long upload. r5.62: the two cards now come before
        # the entry (SKILL.md), so they stay near the top however long the entry is.
        for relative in order:
            data = main[frontmatter.end():].strip() if relative == "SKILL.md" else core[relative].decode("utf-8").strip()
            if relative.endswith(".json"):
                single.append("-----\n\n# 内嵌内容：" + relative + "\n\n```json\n" + data + "\n```")
            else:
                single.append("-----\n\n# 内嵌内容：" + relative + "\n\n" + plain_links(data, relative, titles, embedded))
        license_text = core["assets/third-party/oh-story-LICENSE.txt"].decode("utf-8").strip()
        single.append("-----\n\n# 上游版权与许可通知：Oh Story（assets/third-party/oh-story-LICENSE.txt）\n\n" + license_text)
        if portable_profile == "full":
            notes = plain_links(core[SOURCE_NOTES].decode("utf-8").strip(), SOURCE_NOTES, titles, embedded)
            single.append("-----\n\n# 来源记录（assets/third-party/SOURCE-NOTES.md，分发说明，不是写作指令）\n\n" + notes)
        else:
            single.append("-----\n\n# 来源记录提示\n\n完整第三方来源与许可核对记录见分发包内 `novel-workshop/assets/third-party/SOURCE-NOTES.md`。")
        entries["portable-novel-workshop.md"] = ("\n\n".join(single).rstrip() + "\n").encode("utf-8")
        if "assets/style-cards/cards.json" in core:
            entries["portable-style-cards-directions.md"] = render_style_cards_directions(
                core["assets/style-cards/cards.json"]
            ).encode("utf-8")
        inventory = "\n".join("- `" + name + "`" for name in sorted([*entries, "README.md"]))
        entries["README.md"] = GUIDE.format(
            mode=mode,
            project_status=project_status,
            core_count=len(core),
            inventory=inventory,
        ).encode("utf-8")

    validate_links(entries)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, prefix=".novel-export-", suffix=".zip", delete=False) as stream:
            temporary = Path(stream.name)
        with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for name, data in sorted(entries.items()):
                archive.writestr(name, data)
        with zipfile.ZipFile(temporary) as archive:
            error = archive.testzip()
            if error:
                raise ValueError("Archive integrity check failed: " + error)
            for name, data in entries.items():
                if archive.read(name) != data:
                    raise ValueError("Archive content mismatch: " + name)
        os.replace(temporary, output)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    return len(entries)


def utf8_stdio():
    """Messages are UTF-8 on every platform; a Windows pipe would otherwise use the local code page."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def main():
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--include-projects", action="store_true",
                        help="include assets/project-packs/: project files and the author's records in _author/ "
                             "(personal mode only; the records need no project index)")
    parser.add_argument("--mode", choices=("personal", "sale"), default="personal", help="content selection profile (default: personal)")
    parser.add_argument("--format", choices=("portable", "install"), default="portable", help="portable ZIP or clean folder installer ZIP (default: portable)")
    parser.add_argument("--portable-profile", choices=("chat-core", "full"), default="chat-core",
                        help="single-file content profile: slim chat-core (default) or legacy full dump")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".zip":
        parser.error("output must end in .zip")
    if args.mode == "sale" and args.include_projects:
        parser.error("--include-projects cannot be combined with --mode sale")
    root = Path(__file__).resolve().parents[1]
    try:
        count = export(root, args.output, args.include_projects, args.mode, args.format, args.portable_profile)
    except (OSError, ValueError) as error:
        # A message, not a traceback: it names the file and what to do (r5.56 review).
        print(f"Export stopped: {error}", file=sys.stderr)
        return 1
    print(f"Exported {count} files: {args.output}")
    left_out = [] if args.include_projects else project_files(root)
    if left_out:
        # Say so: someone moving to another environment would otherwise lose the author's records without noticing.
        records = sum(relative.startswith(AUTHOR_RECORDS) for relative in left_out)
        how = ("add --include-projects to include them" if args.mode == "personal"
               else "a sale export never includes them")
        print(f"Not included: {len(left_out)} file(s) in {PROJECT_PREFIX}, {records} of them the author's records in "
              f"{AUTHOR_RECORDS}; {how}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
