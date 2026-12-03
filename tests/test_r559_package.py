#!/usr/bin/env python3
"""r5.59: the version is the same everywhere, and the release notes say what this release did.

r5.58 pinned its version in test_r558_package.py; from r5.59 on that file checks that the r5.58 entries stay in the
changelog and the verification notes as history, and the current version is pinned here, the same way.

The release notes are checked for what they must cover: where the release comes from (the author uploaded the Cangjie
skill, the claude-skills collection, Scrapling and BJM v1.8 and asked the coordinator what the workshop could use; the
coordinator wrote a plan; the author read it and decided: the items put to him as the coordinator suggested, section 3
as written; the visual pipeline without Scrapling, its gaps closed with the standard library and a page reader of its
own; three items from BJM; the two AI side panels of the workbench removed; all given in the coordinator's words, not
quoted); what each part changed (the technique card, self-correction for dialogue and scenes, the locked sections and
the dialogue and scene anchors, the three BJM items, the visual pipeline, the workbench); what the coordinator decided
on the way, item by item, with the note that the author can change it; where the work differs from the plan's text;
the incompatible changes; the fixes; what did not change (the five bound scripts, the delivery gate card, the
constitution's text, the style cards); how to upgrade; and what was not verified. The test counts the notes give are
checked against the test files. The README must stay under its byte budget; QUICKSTART must no longer tell anyone to
set up either side panel.

The paired scenario tests and the writing anchors had no result at first: the notes said "结果待补" for them, and for
the upgrade and packaging sections, which a later step fills in. When they have results, these checks change, the way
test_r558_package.py changed in r5.58. They did so once in r5.59: the first batch of the paired scenario tests and the
anchors ran; on the two stage-4 questions r5.58 was judged right four times out of four and this version partly right
four times out of four, all four for taking the new exception at stage 4, and the author chose to narrow it. So the
section on the paired scenario tests no longer says only "结果待补": it gives the first batch (how it was done, what
happened on the way, the table, the anchors, what did worse and why, the narrowing) and pins "第二批（收窄以后的重测）
结果待补" for the retest on new questions; the release notes gain "对照测试以后改的", and the maker's decision item 3
says its "先留着、不登记" is withdrawn (the number of items stays 19). The upgrade and packaging sections still said
"结果待补" then.

They changed a second time in r5.59, when everything that was still to come had come. The narrowed sentence went
through three rounds of wording fixes; the retest then ran on that text (7 new scenarios, each answered twice with
r5.58 and twice with this version: r5.58 right 8, partly right 5, wrong 1; this version right 14); the author decided
that the other weak spots of the first batch are recorded as they are, with no rule changed in this release; the
author read the whole locked sentence next to the r5.58 sentence and approved it on 2026-11-20; the upgrade and
rollback rehearsals and the packaging were done. So the sections on the paired scenario tests, the upgrade and the
packaging no longer wait for a result, and the checks that held "结果待补", "发布以前还要请作者看过" and "这几处还没定" in
place are turned round: those phrases must be gone, and the figures must be there. A check of the kind "no result yet,
so the section may not hold figures" cannot hold once there are results; in its place the table of the second batch is
counted against the totals the notes give, and the notes must say what the figures do not show (the grading points
follow this version's text, r5.58 has no such exception, so the gap on those scenarios does not show that r5.58 is
worse; one model set the questions, answered and graded; none of it shows better writing).

Two checkers then went over the notes of that step, and a few statements were made exact; the checks gained the phrases
that hold them in place. The third round of wording fixes did not go the way of the first two (implementer, two
reviewers, fixer): one reviewer of the second round and its fixer gave the same wording, the coordinator put it in, the
suites ran, and nobody reviewed that text again; "每一轮都是实现人改" said otherwise and is gone. Every answering
instance of the second batch read its own question file, which lies outside its package, so the notes no longer say
that none read a file outside the package. The masking in the second batch was not complete (most answers of this
version name the exception that only this version has), and the notes say so. The fallback fixed at the narrowing
(withdraw the whole exception if the retest still shows stage 4 taken into it) is worded the same way in both pages.
The README gave only the retest, which went well for this version; it now also says that the first batch had other
spots worse than r5.58 and that no rule was changed for them. The private-material check was run again after the
packaging, so the sentence that it was still to be run is gone. The number of files the notes give for the ZIP is
checked against the manifest (its entries and the manifest itself).

They changed a third time in r5.59, before packaging. Nobody had read the final wording of the locked sentence word by
word after the third round of fixes, and the notes said so ("这一版条文没有再请两位核对人核一遍"); they also said that
each of the 11 situations walked through the chapter gate had one way to act when the final text is read word by word
("照最后的条文逐字读，各只有一种做法"), which nobody had checked on the final text. Two checkers then read the final
sentence against 21 situations, one of them walking the chapter gate on synthetic material. In 19 both found one way
to act. In one (the author hands a text back at stage 6 and only asks whether it will do) there are two ways in, and
they end in the same place. In one (a chapter that goes to the teacher, the revision awaiting confirmation, the author
bringing back a late batch of teacher comments together with his own revised text) two sentences point opposite ways,
the two checkers judged it differently, and the gate lets both ways through. The sentence is locked and the author had
approved it before this was found, so it was not changed: the notes record that situation as a known issue of this
release, say which way this release goes, and leave the wording to the next release. The checks that held the two old
sentences in place hold the new ones, and the old ones must be gone; the counts the notes give must add up (21
situations: the 11 and 10 more; 19 and the other two); both pages must name the known issue; and a phrase that claims
there is no ambiguity ("没有歧义") may not appear. The release ZIP was built again after this step, and the notes say
so. The record of the author's approval is kept in the maintenance notes, and the notes say that too.

The author's own replies of 2026-11-19 and 2026-11-20 are kept in the maintenance notes, outside the package, and no
page may quote them. That is checked in the maintenance environment, against those notes, not here. A first version of
this file held fingerprints of the replies (length, CRC-32 of the first letters, SHA-256); the replies are short, and
the release review matched one of them by guessing in under a second, so a fingerprint would let anyone confirm a
guess at the author's words. These tests only check that the notes say what they must; they do not show that the
workshop corrects itself better, that the technique card is more useful, or that anything writes better.

r5.60: the current version is pinned in test_r560_package.py now, the same way. The tests here that pinned r5.59 as the
current version (on the five pages, in the manifest, in the newest changelog and verification entries, in README's
version line and "本版" section, in SKILL.md's version line, and QUICKSTART's sentence on delivery records naming r5.58
last) check instead that the r5.59 entries stay where they were, below the newer ones, with what they said, that README
lists r5.59 among the earlier releases (the line gives the condition of the exception: once the first draft is
confirmed, and for a chapter that goes to the teacher once the teacher's result is back), and that QUICKSTART's
sentence still names r5.58. Each looks its entry up by the heading and fails when the heading is missing, so a renamed
or dropped entry does not pass by finding nothing. The count of files in the ZIP that the r5.59 notes give is r5.59's
own (605: its manifest listed 604), not the current manifest's. The registry note keeps the r5.59 sentence it ended
with; one r5.60 sentence follows it now (r5.60 added one sentence to step 2 of the locked section of
author-preferences.md, and the author approved it on 2026-11-26; test_r560_package.py pins that one). The checks of
what the r5.59 entries say are unchanged.
"""
import json
import os
from pathlib import Path
import re
import sys
import unittest

sys.dont_write_bytecode = True  # never leave __pycache__ inside the package under test
ROOT = Path(os.environ.get("NW_PACKAGE_ROOT", Path(__file__).resolve().parents[1]))
SKILL = ROOT / "skills" / "novel-workshop"
VERSION = "2026-11-19-r5.59"
TITLE = "小说写作工坊 r5.59"
PREVIOUS = "2026-11-16-r5.58"
PAGES = ("README.md", "QUICKSTART.md", "USAGE.md", "EXAMPLES.md", "skills/novel-workshop/SKILL.md")
WHAT = ("技法卡模板换成完整的一张卡；对白和场景的自我纠错（出了问题先归因、整理一次交作者定、作者划掉的不再提、"
        "作者在审稿阶段交回自己改过的稿子不重开初稿、作者改过的节拍卡留成示范）；维护时保护作者权限的几节原文上锁、"
        "加了对白和场景的写作对照例（标了不许加台词的，查得出新加台词）；视觉链路补上跳转、robots.txt、同站间隔几处漏洞，"
        "加了自带读页；"
        "写作台删掉两个 AI 侧栏")
README_LINE = "版本：小说写作工坊 r5.59（`2026-11-19-r5.59`）。在 r5.58 上做几件事：" + WHAT + "。"
SKILL_LINE = "小说写作工坊 r5.59（`2026-11-19-r5.59`）。在 r5.58 上做几件事：" + WHAT + "。"
BOUND_SCRIPTS = ("`workflow_guard.py`", "`punctuation_lint.py`", "`prose_lint.py`", "`fact_guard.py`", "`project_state.py`")
README_BUDGET = 24000  # bytes; test_r554_dialogue.py and test_r520_review_repairs.py hold the same budget

def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def newest_entry(text):
    """The text of the first '## ' section of a changelog-like page, heading included."""
    parts = re.split(r"(?m)^(?=## )", text)
    return parts[1] if len(parts) > 1 else ""


def entry_for(text, version):
    """The '## ' section of a changelog-like page whose heading starts with version, heading included ("" if none)."""
    return next((part for part in re.split(r"(?m)^(?=## )", text)[1:] if part.startswith("## " + version)), "")


def part(text, heading):
    """From a '### ' heading to the next '### ' heading ("" if the heading is missing)."""
    start = text.find("\n### " + heading)
    if start < 0:
        return ""
    end = text.find("\n### ", start + 1)
    return text[start:] if end < 0 else text[start:end]


def version_line(page):
    """The line of a page that states its version."""
    return next((line for line in read(page).splitlines() if "`" + VERSION + "`" in line), "")


class Version(unittest.TestCase):
    # r5.62: Version.test_the_r559_records_stay_as_history removed; see tests/README.md.

    # r5.62: Version.test_the_r559_headings_do_not_call_it_a_candidate removed; see tests/README.md.

    # r5.62: Version.test_the_readme_lists_r559_among_the_earlier_releases removed; see tests/README.md.

    def test_no_page_tells_anyone_to_set_up_a_side_panel(self):
        # r5.62: r5.61 removed QUICKSTART.md and made README.md the repository's front page; the pages a user reads to
        # set things up are README.md and docs/usage.md (repository) and the skill pages (package).
        pages = {"README.md": read("README.md")}
        if (ROOT / "docs" / "usage.md").is_file():
            pages["docs/usage.md"] = read("docs/usage.md")
        for name, text in pages.items():
            for phrase in ("Google AI 订阅", "官方 ACP 程序", "acp-check.mjs", "check-acp.cmd", "可选接 Gemini", "“改稿建议”"):
                self.assertNotIn(phrase, text, (name, phrase))
        self.assertIn("\n## r5.59 起没有 AI 侧栏\n", read("skills/novel-workshop/references/local-workbench.md"))

    # r5.62: Version.test_quickstart_says_delivery_records_carry_over_from_r558 removed; see tests/README.md.


# r5.62: ReleaseNotes removed; see tests/README.md.


if __name__ == "__main__":
    unittest.main()
