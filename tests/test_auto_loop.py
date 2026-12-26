"""optional/novel-auto-loop: one AI runs the whole writing loop from task cards.

A stand-in writer answers every card with small valid files, so the tests cover the order of the steps, the gates and
resuming. They say nothing about how a model writes.
"""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unittest
import zipfile

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
PKG = Path(os.environ.get("NW_PACKAGE_ROOT") or ROOT).resolve()
SKILL = PKG / "optional" / "novel-auto-loop"
WORKSHOP_SCRIPTS = PKG / "skills" / "novel-workshop" / "scripts"


def load():
    spec = importlib.util.spec_from_file_location("novel_auto_loop", SKILL / "scripts" / "loop.py")
    module = importlib.util.module_from_spec(spec)
    path = list(sys.path)
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = path
    return module


loop = load()
CHECKS = {key: "对过第一场和第二场，没有对不上的" for key in loop.CHECKS}
RECHECKS = {key: "看过第二段前后，接得上" for key in loop.RECHECKS}
FILLER = "风从%s口灌进来，把%s上的灯吹得直晃，%s把手按在%s上，听见%s那头有人踩断了一根柴。"


def prose(n, tag, lines=6):
    out = ["# 第%d章 渡口" % n, "", "第%d章里阿槐把%d号木牌翻过来。" % (n, n)]
    words = "甲乙丙丁戊己庚辛壬癸"
    for i in range(lines):
        a, b = words[(n + i) % 10], words[(i * 3 + n) % 10]
        out += ["", FILLER % ("%s%d" % (a, n), "%s柜%d" % (b, i), "阿槐", "%s门%d" % (a, i), "%s%s%d" % (b, tag, i))]
    return "\n".join(out) + "\n"


class Harness(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve() / "渡口 一书"

    def run_loop(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = loop.main([str(a) for a in args])
        return code, out.getvalue() + err.getvalue()

    def init(self, chapters=3, per_volume=2, words=300, **extra):
        args = ["init", self.root, "--title", "渡口", "--idea", "武考前夜，阿槐丢了名额", "--chapters", chapters,
                "--per-volume", per_volume, "--words", words]
        for key, value in extra.items():
            args += ["--" + key, value]
        code, text = self.run_loop(*args)
        self.assertEqual(code, 0, text)
        return text

    def where(self):
        return loop.where(loop.Book(self.root))

    def put(self, rel, value):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)).encode("utf-8"))

    def facts(self, n, **change):
        value = {"facts": [{"entity": "木牌", "attribute": "翻到", "value": "%d号" % n,
                            "quote": "阿槐把%d号木牌翻过来" % n}],
                 "threads": [], "stop": "渡口，夜里"}
        if n > 1:
            value["facts"][0]["replaces"] = "%d号" % (n - 1)
        if n == 1:
            value["threads"] = [{"name": "谁踩断了柴", "action": "开", "what": "没看见人", "quote": "有人踩断了一根柴"}]
        value.update(change)
        return value

    def answer(self, step, at):
        """What a well-behaved writer would hand in for this step. Returns extra arguments for `done`."""
        part = "过程/第%03d章_" % (at or 0)
        if step in ("方向", "大纲"):
            self.put("设定/%s.md" % step, "阿槐要拿回名额，码头帮要这块牌子换钱。" * 25)
        elif step == "卷纲":
            first, last = loop.Book(self.root).volume_range(at)
            self.put("设定/卷纲_第%02d卷.md" % at, "承诺：名额回到阿槐手里。\n" * 25
                     + "\n".join("第%d章：阿槐翻牌。" % n for n in range(first, last + 1)))
        elif step == "初始事实":
            self.put("过程/初始事实.json", {"facts": [{"entity": "阿槐", "attribute": "境界", "value": "二品"}]})
        elif step == "章纲":
            self.put(part + "章纲.md", "目标：翻到木牌。选择：等天亮还是现在走。压住：柴是谁踩断的。" * 6)
        elif step in ("V1", "V2", "V3"):
            self.put(part + {"V1": "V1初稿.md", "V2": "V2场景.md", "V3": "V3范本.md"}[step], prose(at, step))
            return ["--note", "逐处看过，留着是渡口的声音"] if step == "V3" else []
        elif step == "V4":
            self.put(part + "V4核实单.json", {"reviewer": "同一个AI自查", "checks": CHECKS, "issues": []})
        elif step == "定稿":
            self.put(part + "处理.json", {"base": "V3", "decisions": []})
            return ["--use", "V3"]
        elif step == "复核":
            self.put(part + "复核.json", {"reviewer": "独立代理", "checks": RECHECKS, "issues": []})
        elif step == "入账":
            self.put(part + "事实.json", self.facts(at))
        elif step in ("卷末", "完本"):
            last = loop.Book(self.root).volume_range(at)[1] if step == "卷末" else 1
            self.put("过程/第%02d卷_卷末核对.json" % at if step == "卷末" else "过程/完本核对.json",
                     {"promises": [{"name": "翻牌", "status": "已兑现", "chapter": last,
                                    "quote": "阿槐把%d号木牌翻过来" % last}],
                      "threads": [{"name": "谁踩断了柴", "status": "需处理", "note": "还没揭"}]})
        return []

    def run_until(self, stop=None, limit=200):
        """Answer cards until `stop` (step, at) is the current one, or until the loop stops by itself."""
        seen = []
        for _ in range(limit):
            step, at = self.where()
            if (step, at) == stop or step in ("写完", "停", "本轮完"):
                return seen
            seen.append((step, at))
            code, text = self.run_loop("done", self.root, *self.answer(step, at))
            self.assertEqual(code, 0, "%s %s\n%s" % (step, at, text))
        self.fail("the loop did not end")

    def refuse(self, *args):
        before = (self.root / loop.STATE).read_bytes()
        code, text = self.run_loop("done", self.root, *args)
        self.assertEqual(code, 1, text)
        self.assertEqual((self.root / loop.STATE).read_bytes(), before, "a refused step must not move the state")
        return text


class WholeBook(Harness):
    def test_runs_from_the_idea_to_the_whole_book_in_the_set_order(self):
        self.init()
        seen = self.run_until()
        chapter = ["章纲", "V1", "V2", "V3", "V4", "定稿", "入账"]
        want = [("方向", 0), ("大纲", 0), ("卷纲", 1), ("初始事实", 0)]
        want += [(s, 1) for s in chapter] + [(s, 2) for s in chapter] + [("卷末", 1), ("卷纲", 2)]
        want += [(s, 3) for s in chapter] + [("完本", 0)]
        self.assertEqual(seen, want)
        whole = (self.root / "全书_自动稿.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"(?m)^## 第(\d)章", whole), ["1", "2", "3"])
        code, text = self.run_loop("next", self.root)
        self.assertEqual(code, 0)
        self.assertIn("【全书写完】", text)
        self.assertIn("作者还没认可", text)
        self.assertIn("谁踩断了柴", text)

    def test_every_card_names_a_method_page_that_exists_and_material_that_exists(self):
        self.init()
        for _ in range(80):
            step, at = self.where()
            if step == "写完":
                break
            _, card = self.run_loop("next", self.root)
            method = card.split("—— 方法 ——")[1].split("—— 方法完 ——")[0]
            self.assertGreater(len(method), 150, step)
            reads = re.search(r"读这些材料.*?：\n((?:  .+\n)+)", card).group(1)
            for line in map(str.strip, reads.splitlines()):
                self.assertTrue(Path(line.split("　（")[0]).exists(), "%s %s: %s" % (step, at, line))
            self.assertIn("done", card)
            self.run_loop("done", self.root, *self.answer(step, at))
        else:
            self.fail("the loop did not end")

    def test_stops_at_until_and_goes_on_when_told(self):
        self.init(chapters=5, per_volume=2, until=2)
        self.run_until()
        self.assertEqual(self.where()[0], "本轮完")
        self.assertIn("已到第 2 章", self.run_loop("next", self.root)[1])
        self.refuse()
        self.assertEqual(self.run_loop("set", self.root, "--until", 3)[0], 0)
        self.assertEqual(self.where(), ("卷纲", 2))
        self.run_until()
        self.assertEqual(loop.Book(self.root).done_chapters(), [1, 2, 3])

    def test_a_finished_book_can_get_more_chapters(self):
        self.init(chapters=3, per_volume=2)
        self.run_until()
        code, text = self.run_loop("set", self.root, "--chapters", 5)
        self.assertEqual(code, 2)
        self.assertIn("第4章", text)
        path = self.root / "设定" / "卷纲_第02卷.md"
        path.write_bytes((path.read_text(encoding="utf-8") + "\n第4章：过河。\n").encode("utf-8"))
        self.assertEqual(self.run_loop("set", self.root, "--chapters", 5)[0], 0)
        self.assertEqual(self.where(), ("章纲", 4))
        self.run_until()
        self.assertEqual(loop.Book(self.root).done_chapters(), [1, 2, 3, 4, 5])

    def test_a_book_ending_on_a_full_volume_can_get_more_chapters(self):
        for volume, first in ((2, ("卷纲", 2)), (1, ("卷纲", 3))):
            with self.subTest(per_volume=volume):
                self.root = self.root.with_name("书%d" % volume)
                self.init(chapters=2, per_volume=volume)
                self.run_until()
                self.assertEqual(self.run_loop("set", self.root, "--chapters", 3)[0], 0)
                if self.where()[0] == "卷末":
                    self.run_loop("done", self.root, *self.answer(*self.where()))
                self.assertEqual(self.where(), first)
                self.run_until()
                self.assertEqual(loop.Book(self.root).done_chapters(), [1, 2, 3])

    def test_a_one_volume_book_is_checked_once_at_the_end(self):
        self.init(chapters=2, per_volume=10)
        self.assertEqual(self.run_until()[-2:], [("入账", 2), ("完本", 0)])

    def test_the_packed_book_goes_on_somewhere_else(self):
        self.init()
        self.run_until(("V2", 2))
        self.assertEqual(self.run_loop("pack", self.root)[0], 0)
        other = Path(self.temp.name) / "另一个对话"
        with zipfile.ZipFile(self.root.parent / (self.root.name + "_进度包.zip")) as archive:
            archive.extractall(other)
        self.root = other / self.root.name
        self.assertIn(self.root.name, (other / "先读我.md").read_text(encoding="utf-8"))
        packed = {p.relative_to(other / SKILL.name) for p in (other / SKILL.name).rglob("*") if p.is_file()}
        self.assertEqual(packed, {p.relative_to(SKILL) for p in SKILL.rglob("*")
                                  if p.is_file() and "__pycache__" not in p.parts})
        self.assertEqual(self.where(), ("V2", 2))
        self.run_until()
        self.assertEqual(self.where()[0], "写完")


class Gates(Harness):
    def test_prose_that_leaves_text_out_or_talks_to_the_user_is_refused(self):
        self.init()
        self.run_until(("V2", 1))
        good = prose(1, "V2")
        for bad in ("（此处省略）", "（其余内容不变）", "……中间部分同V1……"):
            self.put("过程/第001章_V2场景.md", good + "\n" + bad + "\n")
            self.assertIn("省略", self.refuse(), bad)
        for bad in ("好的，以下是第一章的修改稿：\n\n" + good, good + "\n修改说明：补了站位。\n", "```\n" + good + "```\n"):
            self.put("过程/第001章_V2场景.md", bad)
            self.assertIn("不是正文", self.refuse(), bad[:20])
        self.put("过程/第001章_V2场景.md", good.replace("听见", "他说：“其余的我不要。”听见"))
        self.assertEqual(self.run_loop("done", self.root)[0], 0)

    def test_short_unchanged_and_shrunk_versions(self):
        self.init()
        self.run_until(("V1", 1))
        self.put("过程/第001章_V1初稿.md", prose(1, "V1", 2))
        self.assertIn("至少要 210 字", self.refuse("--note", "就这么短"))
        self.put("过程/第001章_V1初稿.md", prose(1, "V1", 8))
        self.assertEqual(self.run_loop("done", self.root)[0], 0)
        self.put("过程/第001章_V2场景.md", prose(1, "V1", 8))
        self.assertIn("一字不差", self.refuse())
        self.put("过程/第001章_V2场景.md", prose(1, "V2", 6))
        self.assertIn("短了", self.refuse())
        self.assertEqual(self.run_loop("done", self.root, "--note", "删了两处重复的脚步声")[0], 0)

    def test_a_chapter_far_over_the_target_has_to_be_explained(self):
        self.init()
        self.run_until(("V1", 1))
        self.put("过程/第001章_V1初稿.md", prose(1, "V1", 12))
        self.assertIn("超长", self.refuse())
        self.assertEqual(self.run_loop("done", self.root, "--note", "两场都是整场交锋")[0], 0)

    def test_v3_hits_have_to_be_looked_at_once(self):
        self.init()
        self.run_until(("V3", 1))
        self.put("过程/第001章_V3范本.md", prose(1, "V3") + "\n空气仿佛凝固了。\n")
        self.assertIn("空气仿佛凝固", self.refuse())
        self.assertEqual(self.run_loop("done", self.root, "--note", "留，是说书人的口气")[0], 0)

    def test_a_paragraph_copied_from_an_earlier_chapter_is_shown(self):
        self.init()
        self.run_until(("V1", 2))
        copied = prose(1, "V3").split("\n\n")[3]
        self.put("过程/第002章_V1初稿.md", prose(2, "V1") + "\n" + copied + "\n")
        self.assertIn("和第 1 章的一段一字不差", self.refuse())

    def test_the_review_has_to_quote_what_is_there(self):
        self.init()
        self.run_until(("V4", 1))
        issue = {"level": "硬伤", "quote": "阿槐把1号木牌翻过来", "source": "章纲", "source_quote": "等天亮还是现在走",
                 "problem": "没有等"}
        base = {"reviewer": "独立代理", "checks": CHECKS}
        for change, words in (({"quote": "阿槐哭了"}, "找不到"), ({"source_quote": "章纲里没有的话"}, "找不到"),
                              ({"source": "网上"}, "source"), ({"source": "第9章"}, "不存在"), ({"level": "严重"}, "level")):
            self.put("过程/第001章_V4核实单.json", dict(base, issues=[dict(issue, **change)]))
            self.assertIn(words, self.refuse())
        self.put("过程/第001章_V4核实单.json", dict(base, checks={**CHECKS, "知情越界": "无"}, issues=[]))
        self.assertIn("知情越界", self.refuse())
        self.put("过程/第001章_V4核实单.json", dict(base, reviewer="GPT", issues=[]))
        self.assertIn("reviewer", self.refuse())
        self.put("过程/第001章_V4核实单.json", "{\"issues\": [}")
        self.assertIn("JSON", self.refuse())

    def hard_issue(self, quote="阿槐把1号木牌翻过来", target="V4核实单", **extra):
        self.put("过程/第001章_%s.json" % target, {"reviewer": "同一个AI自查", "checks": {**CHECKS, **RECHECKS}, "issues": [dict(
            {"level": "硬伤", "quote": quote, "source": "章纲", "source_quote": "等天亮还是现在走", "problem": "翻早了"}, **extra)]})
        code, text = self.run_loop("done", self.root)
        self.assertIn(code, (0, 1), text)
        return text

    def decide(self, quote, action, reason="照章纲先等天亮", **extra):
        self.put("过程/第001章_处理.json", {"base": "V3", "decisions": [
            dict({"quote": quote, "action": action, "reason": reason}, **extra)]})

    def test_a_hard_issue_is_fixed_rechecked_and_only_then_entered(self):
        self.init()
        self.run_until(("V4", 1))
        self.hard_issue()
        self.put("过程/第001章_处理.json", {"decisions": []})
        self.assertIn("还没处理", self.refuse("--use", "V3"))
        self.decide("阿槐把1号木牌翻过来", "改")
        self.assertIn("不能整版照搬", self.refuse("--use", "V3"))
        self.put("正文/第001章_定稿.md", prose(1, "V3"))
        self.assertIn("原句还在", self.refuse())
        self.put("正文/第001章_定稿.md", prose(1, "V3").replace("把1号木牌翻过来", "等到天亮，才把1号木牌翻了面"))
        self.assertEqual(self.run_loop("done", self.root)[0], 0)
        self.assertEqual(self.where(), ("复核", 1))
        self.assertEqual(self.run_loop("done", self.root, *self.answer("复核", 1))[0], 0)
        self.assertEqual(self.where(), ("入账", 1))
        self.assertIn("找不到", self.refuse_with_facts(self.facts(1)))

    def refuse_with_facts(self, value, n=1):
        self.put("过程/第%03d章_事实.json" % n, value)
        return self.refuse()

    def test_keeping_a_hard_issue_needs_a_reason_and_is_shown_to_the_author(self):
        self.init()
        self.run_until(("V4", 1))
        self.hard_issue()
        self.decide("阿槐把1号木牌翻过来", "留", "好")
        self.assertIn("reason", self.refuse("--use", "V3"))
        self.decide("阿槐把1号木牌翻过来", "留", "他故意翻给人看，第三章揭")
        self.assertEqual(self.run_loop("done", self.root, "--use", "V3")[0], 0)
        self.assertEqual(self.where(), ("入账", 1))
        self.run_until(("章纲", 2))
        self.assertIn("有一处硬伤没改", self.run_loop("status", self.root)[1])

    def test_a_repair_beside_the_sentence_names_the_new_sentence(self):
        self.init()
        self.run_until(("V4", 1))
        self.hard_issue()
        self.decide("阿槐把1号木牌翻过来", "改", "在它后面补上等的那一场")
        self.put("正文/第001章_定稿.md", prose(1, "V3") + "\n她坐在石阶上等到天亮。\n")
        self.assertIn("added", self.refuse())
        for added, words in (("她走了", "找不到"), ("阿槐把1号木牌翻过来", "本来就有")):
            self.decide("阿槐把1号木牌翻过来", "改", added=added)
            self.assertIn(words, self.refuse())
        self.decide("阿槐把1号木牌翻过来", "改", added="她坐在石阶上等到天亮")
        self.assertEqual(self.run_loop("done", self.root)[0], 0)

    def test_two_failed_repairs_stop_the_loop_until_the_author_answers(self):
        self.init()
        self.run_until(("V4", 1))
        self.hard_issue()
        for turn in range(3):
            quote = "阿槐把1号木牌翻过来" if turn == 0 else "她等了%d回" % (turn - 1)
            self.decide(quote, "改")
            self.put("正文/第001章_定稿.md", prose(1, "V3").replace("阿槐把1号木牌翻过来", "她等了%d回" % turn))
            self.assertEqual(self.run_loop("done", self.root)[0], 0)
            self.assertFalse((self.root / "过程/第001章_复核.json").exists(), "an old check must not pass for a new one")
            text = self.hard_issue("她等了%d回" % turn, "复核")
        self.assertIn("【停下来等作者】", text)
        self.assertEqual(self.where()[0], "停")
        self.refuse()
        code, text = self.run_loop("resolve", self.root, "--said", "就这样，她是在骗掌柜")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.where(), ("定稿", 1))
        self.decide("她等了2回", "留", "作者说她是在骗掌柜")
        self.assertEqual(self.run_loop("done", self.root)[0], 0)
        self.hard_issue("她等了2回", "复核")
        self.assertEqual(self.where(), ("入账", 1))

    def test_facts_need_the_accepted_sentence_and_cannot_quietly_change_the_ledger(self):
        self.init()
        self.run_until(("入账", 2))
        value = self.facts(2)
        value["facts"][0]["quote"] = "阿槐突破到了三品"
        self.assertIn("找不到", self.refuse_with_facts(value, 2))
        value = self.facts(2)
        del value["facts"][0]["replaces"]
        text = self.refuse_with_facts(value, 2)
        self.assertIn("账上是“1号”", text)
        self.assertIn("没开过", self.refuse_with_facts(self.facts(2, threads=[
            {"name": "谁踩断柴", "action": "收", "what": "掌柜", "quote": "有人踩断了一根柴"}]), 2))
        self.assertIn("stop", self.refuse_with_facts(self.facts(2, stop=""), 2))
        self.assertIn("一条事实都没有", self.refuse_with_facts(self.facts(2, facts=[]), 2))
        self.put("过程/第002章_事实.json", self.facts(2))
        self.assertEqual(self.run_loop("done", self.root)[0], 0)
        self.assertIn("2号", self.run_loop("facts", self.root, "--names", "木牌")[1])

    def test_a_final_changed_after_it_was_handed_in_goes_back_to_the_check(self):
        self.init()
        self.run_until(("入账", 1))
        self.put("正文/第001章_定稿.md", prose(1, "V3") + "\n她又看了一眼河面。\n")
        self.put("过程/第001章_事实.json", self.facts(1))
        code, text = self.run_loop("done", self.root)
        self.assertEqual(code, 1)
        self.assertIn("复核", text)
        self.assertEqual(self.where(), ("复核", 1))
        self.run_until(("章纲", 2))

    def test_the_volume_check_covers_every_open_thread(self):
        self.init()
        self.run_until(("卷末", 1))
        self.answer("卷末", 1)
        path = self.root / "过程/第01卷_卷末核对.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        self.put("过程/第01卷_卷末核对.json", dict(value, threads=[]))
        self.assertIn("谁踩断了柴", self.refuse())
        value["promises"][0]["quote"] = "没写过的话"
        self.put("过程/第01卷_卷末核对.json", value)
        self.assertIn("找不到", self.refuse())


    def test_a_version_that_barely_differs_is_questioned(self):
        self.init()
        self.run_until(("V2", 1))
        self.put("过程/第001章_V2场景.md", prose(1, "V1") + "\n灯灭了。\n")
        self.assertIn("一字不差", self.refuse())
        self.assertEqual(self.run_loop("done", self.root, "--note", "两场的站位本来就写清楚了")[0], 0)

    def test_a_crowd_knowing_the_way_is_not_an_inner_declaration(self):
        path = Path(self.temp.name) / "稿.md"
        path.write_bytes(("送夜宵的都知道，线底下有个涵洞。\n\n他知道，这一步退不得。\n").encode("utf-8"))
        self.assertEqual([re.search(r"第 (\d) 行", hit).group(1) for hit in loop.lint_hits(path)], ["3"])


    def test_what_an_earlier_check_left_owing_is_asked_for_again_and_then_cleared(self):
        self.init()
        self.run_until(("卷末", 1))
        self.answer("卷末", 1)
        path = self.root / "过程/第01卷_卷末核对.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        value["promises"].append({"name": "掌柜的来历", "status": "需处理", "note": "前后两种说法"})
        self.put("过程/第01卷_卷末核对.json", value)
        self.assertEqual(self.run_loop("done", self.root)[0], 0)
        self.assertIn("掌柜的来历", self.run_loop("status", self.root)[1])
        self.run_until(("完本", 0))
        self.answer("完本", 0)
        self.assertIn("掌柜的来历", self.refuse())
        path = self.root / "过程/完本核对.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        value["promises"].append({"name": "掌柜的来历", "status": "有意留白", "note": "读者能自己猜"})
        self.put("过程/完本核对.json", value)
        self.assertEqual(self.run_loop("done", self.root)[0], 0)
        self.assertNotIn("掌柜的来历", self.run_loop("status", self.root)[1])


class Author(Harness):
    def test_an_edited_final_is_noticed_and_entered_again_without_being_undone(self):
        self.init()
        self.run_until(("V1", 2))
        path = self.root / "正文/第001章_定稿.md"
        edited = path.read_text(encoding="utf-8").replace("1号木牌", "9号木牌")
        path.write_bytes((edited).encode("utf-8"))
        code, card = self.run_loop("next", self.root)
        self.assertEqual((code, self.where()), (0, ("重核", 1)))
        self.assertIn("不要把正文改回去", card)
        self.assertIn("一字不差", self.refuse())
        self.assertIn("找不到", self.refuse("--note", "没看"))
        value = self.facts(1)
        value["facts"][0].update(value="9号", quote="阿槐把9号木牌翻过来")
        self.put("过程/第001章_事实.json", value)
        self.assertEqual(self.run_loop("done", self.root)[0], 0)
        self.assertEqual(self.where(), ("V1", 2))
        self.assertEqual(path.read_text(encoding="utf-8"), edited)
        self.assertIn("9号", (self.root / loop.LEDGER).read_text(encoding="utf-8"))

    def test_line_endings_and_a_bom_are_not_an_edit(self):
        self.init()
        self.run_until(("章纲", 2))
        path = self.root / "正文/第001章_定稿.md"
        path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(self.where(), ("章纲", 2))

    def test_only_the_authors_words_make_an_authors_final(self):
        self.init()
        self.run_until(("章纲", 3))
        self.assertIn("都是 AI 自动定的稿", self.run_loop("status", self.root)[1])
        self.assertEqual(self.run_loop("adopt", self.root, "--chapters", "1-3", "--said", "可以")[0], 2)
        self.assertEqual(self.run_loop("adopt", self.root, "--chapters", "1", "--said", " ")[0], 2)
        self.assertEqual(self.run_loop("adopt", self.root, "--chapters", "1-2", "--said", "前两章就这样定")[0], 0)
        self.assertIn("作者认可的：第1章、第2章", self.run_loop("status", self.root)[1])

    def test_a_book_is_never_started_over_another(self):
        self.init()
        before = (self.root / loop.STATE).read_bytes()
        code, _ = self.run_loop("init", self.root, "--title", "x", "--idea", "y", "--chapters", 1)
        self.assertEqual((code, (self.root / loop.STATE).read_bytes()), (2, before))


class ReviewFindings(Harness):
    """What an independent read of the first version found, each kept as a test."""

    def test_more_chapters_during_a_volume_check_skip_nothing(self):
        for chapters in (12, 7, 4):
            with self.subTest(chapters=chapters):
                self.root = self.root.with_name("书%d" % chapters)
                self.init(chapters=5 if chapters != 12 else 10, per_volume=2)
                self.run_until(("卷末", 1))
                self.assertEqual(self.run_loop("set", self.root, "--chapters", chapters)[0], 0)
                self.assertEqual(self.where(), ("卷末", 1))
                self.run_until()
                self.assertEqual(loop.Book(self.root).done_chapters(), list(range(1, chapters + 1)))

    def test_a_book_cut_to_what_is_written_can_finish(self):
        for stop in (("卷纲", 2), ("卷末", 1), ("章纲", 2)):
            with self.subTest(stop=stop):
                self.root = self.root.with_name("书%s" % stop[0])
                self.init(chapters=6, per_volume=2)
                self.run_until(stop)
                last = max(loop.Book(self.root).done_chapters())
                self.assertEqual(self.run_loop("set", self.root, "--chapters", last)[0], 0)
                self.assertEqual(self.where(), ("完本", 0))
                self.run_until()
                self.assertEqual(self.where()[0], "写完")

    def test_chapters_added_before_the_first_one_need_their_outline(self):
        self.init(chapters=3, per_volume=10)
        self.run_until(("初始事实", 0))
        code, text = self.run_loop("set", self.root, "--chapters", 5)
        self.assertEqual(code, 2)
        self.assertIn("第4章、第5章", text)

    def test_what_a_finished_book_still_owed_stays_owed_when_it_goes_on(self):
        self.init(chapters=2, per_volume=2)
        self.run_until(("完本", 0))
        self.answer("完本", 0)
        path = self.root / "过程/完本核对.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        value["promises"].append({"name": "掌柜的来历", "status": "需处理", "note": "没写"})
        self.put("过程/完本核对.json", value)
        self.assertEqual(self.run_loop("done", self.root)[0], 0)
        self.assertEqual(self.run_loop("set", self.root, "--chapters", 3)[0], 0)
        self.assertIn("掌柜的来历", self.run_loop("status", self.root)[1])
        self.run_loop("done", self.root, *self.answer(*self.where()))
        self.assertEqual(self.where(), ("卷末", 1))

    def test_an_edit_after_the_end_reaches_the_whole_book_and_an_edited_whole_book_is_kept(self):
        self.init(chapters=1)
        self.run_until()
        path, whole = self.root / "正文/第001章_定稿.md", self.root / "全书_自动稿.md"
        path.write_bytes((path.read_text(encoding="utf-8") + "\n天亮了，她才走。\n").encode("utf-8"))
        self.assertEqual(self.run_loop("done", self.root, "--note", "作者加了一句收尾")[0], 0)
        self.assertIn("天亮了，她才走", whole.read_text(encoding="utf-8"))
        whole.write_bytes("作者在这里改了".encode("utf-8"))
        self.run_loop("export", self.root)
        kept = [p.read_text(encoding="utf-8") for p in (self.root / "过程/存底").glob("全书*")]
        self.assertEqual(kept, ["作者在这里改了"])

    def test_starting_a_book_does_not_cover_the_authors_files(self):
        self.put("设定/构想.md", "作者自己的构想")
        args = ["init", self.root, "--title", "x", "--idea", "别的", "--chapters", 1]
        self.assertEqual(self.run_loop(*args)[0], 2)
        self.assertEqual((self.root / "设定/构想.md").read_text(encoding="utf-8"), "作者自己的构想")
        self.root = self.root.with_name("旧稿")
        self.put("正文/第001章_定稿.md", "旧稿")
        args[1] = self.root
        self.assertEqual(self.run_loop(*args)[0], 2)

    def test_the_summary_follows_an_author_edit_and_comes_back_when_deleted(self):
        self.init()
        self.run_until(("V1", 2))
        path = self.root / "正文/第001章_定稿.md"
        path.write_bytes(path.read_text(encoding="utf-8").replace("1号木牌", "9号木牌").encode("utf-8"))
        value = self.facts(1)
        value["facts"][0].update(value="9号", quote="阿槐把9号木牌翻过来")
        self.put("过程/第001章_事实.json", value)
        code, card = self.run_loop("done", self.root)
        self.assertEqual(code, 0)
        self.assertIn("翻到：9号", card)
        (self.root / "过程/第002章_事实摘要.md").unlink()
        self.assertIn("翻到：9号", self.run_loop("next", self.root)[1])

    def rework(self):
        """V4 finds one hard issue, it is fixed, and the check then finds a second one."""
        self.init()
        self.run_until(("V4", 1))
        first = {"level": "硬伤", "quote": "阿槐把1号木牌翻过来", "source": "章纲", "source_quote": "等天亮还是现在走", "problem": "早了"}
        self.put("过程/第001章_V4核实单.json", {"reviewer": "独立代理", "checks": CHECKS, "issues": [first]})
        self.run_loop("done", self.root)
        self.fixed = prose(1, "V3").replace("阿槐把1号木牌翻过来", "她等到天亮才翻")
        self.put("正文/第001章_定稿.md", self.fixed)
        self.first = {"quote": first["quote"], "action": "改", "reason": "先等到天亮"}
        self.put("过程/第001章_处理.json", {"decisions": [self.first]})
        self.assertEqual(self.run_loop("done", self.root)[0], 0)
        self.put("过程/第001章_复核.json", {"reviewer": "独立代理", "checks": RECHECKS,
                                        "issues": [dict(first, quote="她等到天亮才翻", problem="天还没亮")]})
        self.assertEqual(self.run_loop("done", self.root)[0], 0)
        self.assertEqual(self.where(), ("定稿", 1))

    def test_a_rework_cannot_go_back_to_v3_or_pass_an_old_sentence_as_new(self):
        self.rework()
        second = {"quote": "她等到天亮才翻", "action": "改", "reason": "退回去"}
        self.put("过程/第001章_处理.json", {"decisions": [self.first, second]})
        self.put("正文/第001章_定稿.md", prose(1, "V3"))
        self.assertIn("原句还在", self.refuse())
        self.put("正文/第001章_定稿.md", self.fixed)
        self.put("过程/第001章_处理.json", {"decisions": [self.first, dict(second, added="有人踩断了一根柴")]})
        self.assertIn("本来就有", self.refuse())

    def test_a_kept_hard_issue_stays_on_the_authors_list_through_a_rework(self):
        self.rework()
        second = {"quote": "她等到天亮才翻", "action": "留", "reason": "天亮是她骗人的话", "level": "建议"}
        self.put("过程/第001章_处理.json", {"decisions": [self.first, second]})
        self.assertEqual(self.run_loop("done", self.root)[0], 0)
        self.assertEqual(self.where(), ("入账", 1))
        value = self.facts(1)
        value["facts"][0]["quote"] = "她等到天亮才翻"
        self.put("过程/第001章_事实.json", value)
        self.assertEqual(self.run_loop("done", self.root)[0], 0)
        self.assertIn("骗人的话", self.run_loop("status", self.root)[1])

    def test_a_final_gutted_during_the_check_is_refused(self):
        self.rework()
        second = {"quote": "她等到天亮才翻", "action": "改", "reason": "改成天黑"}
        self.put("过程/第001章_处理.json", {"decisions": [self.first, second]})
        self.put("正文/第001章_定稿.md", self.fixed.replace("她等到天亮才翻", "她摸黑翻了"))
        self.assertEqual(self.run_loop("done", self.root)[0], 0)
        self.assertEqual(self.where(), ("复核", 1))
        self.answer("复核", 1)
        self.put("正文/第001章_定稿.md", "她摸黑翻了。\n\n（此处省略）\n")
        self.assertIn("省略", self.refuse())

    def test_a_missing_fact_file_is_named(self):
        self.init()
        self.run_until(("章纲", 2))
        (self.root / "过程/第001章_事实.json").unlink()
        code, text = self.run_loop("next", self.root)
        self.assertEqual(code, 1)
        self.assertIn("第001章_事实.json", text)

    def test_the_authors_cut_is_not_padded_back(self):
        self.init()
        self.run_until(("入账", 1))
        self.put("正文/第001章_定稿.md", prose(1, "V3", 1))
        self.put("过程/第001章_事实.json", self.facts(1))
        self.assertIn("不要补回去", self.refuse())
        code, text = self.run_loop("done", self.root, "--note", "作者删的")
        self.assertIn("复核", text)
        self.answer("复核", 1)
        self.assertEqual(self.run_loop("done", self.root, "--note", "作者删的")[0], 0)
        self.assertEqual(self.where(), ("入账", 1))

    def test_ordinary_sentences_are_not_taken_for_left_out_text(self):
        self.init()
        self.run_until(("V1", 1))
        self.put("过程/第001章_V1初稿.md", prose(1, "V1") + "\n后面的队形不变。\n\n下面是一枚公章。\n")
        self.assertIn("是正文，还是省略", self.refuse())
        self.assertEqual(self.run_loop("done", self.root, "--note", "队形那句是正文")[0], 0)

    def test_wrong_shapes_get_a_message_not_a_traceback(self):
        self.init()
        self.run_until(("初始事实", 0))
        for value in ({"facts": [{"entity": "阿槐", "attribute": "境界", "value": "二品"}], "stop": ["渡口"]},
                      {"facts": [{"entity": "阿槐", "attribute": "年纪", "value": 18}]},
                      {"facts": [{"name": "阿槐"}]}, {"facts": "没有"}):
            self.put("过程/初始事实.json", value)
            self.refuse()
            self.assertEqual(self.run_loop("status", self.root)[0], 0)
        self.run_until(("V4", 1))
        self.put("过程/第001章_V4核实单.json", {"reviewer": "独立代理", "checks": CHECKS, "issues": [
            {"level": "建议", "quote": "阿槐把1号木牌翻过来", "problem": "别扭"}]})
        self.run_loop("done", self.root)
        self.put("过程/第001章_处理.json", {"decisions": [{"quote": "阿槐把1号木牌翻过来", "action": "留", "reason": ["好"]}]})
        self.refuse("--use", "V3")

    def test_pack_works_with_a_missing_chapter_old_dates_and_a_name_with_a_space(self):
        self.init()
        self.run_until(("章纲", 2))
        os.utime(self.root / "设定/构想.md", (0, 0))
        (self.root / "正文/第001章_定稿.md").unlink()
        self.assertEqual(self.run_loop("pack", self.root)[0], 0)
        with zipfile.ZipFile(self.root.parent / (self.root.name + "_进度包.zip")) as archive:
            self.assertIn('next "渡口 一书"', archive.read("先读我.md").decode("utf-8"))

    def test_a_reason_may_start_with_a_dash(self):
        self.init()
        self.run_until(("V3", 1))
        self.answer("V3", 1)
        self.assertEqual(self.run_loop("done", self.root, "--note", "-删了两处")[0], 0)


class Package(unittest.TestCase):
    def test_the_two_checkers_are_the_workshops_own(self):
        for name in ("check_chapter_handoff.py", "prose_lint.py"):
            self.assertEqual((SKILL / "scripts" / name).read_bytes(), (WORKSHOP_SCRIPTS / name).read_bytes(), name)

    def test_the_folder_meets_the_published_limits_of_the_three_hosts(self):
        """Gemini Apps Help, "Transfer skills from other platforms": name in kebab case up to 64 characters, description
        up to 1024, at most 100 files. Antigravity and Codex read the same SKILL.md."""
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        name = re.search(r"(?m)^name: (.+)$", text).group(1)
        self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertEqual(name, SKILL.name)
        self.assertLessEqual(len(re.search(r"(?m)^description: (.+)$", text).group(1)), 1024)
        files = [p for p in SKILL.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
        self.assertLess(len(files), 100)
        self.assertLessEqual({p.suffix for p in files}, {".md", ".py", ".yaml", ".txt"})
        for page in re.findall(r"\]\(([^)]+)\)", text):
            self.assertTrue((SKILL / page).is_file(), page)

    def test_the_script_does_not_reach_the_network(self):
        source = (SKILL / "scripts" / "loop.py").read_text(encoding="utf-8")
        self.assertNotRegex(source, r"import (?:urllib|http|socket|requests|subprocess)")


if __name__ == "__main__":
    unittest.main()
