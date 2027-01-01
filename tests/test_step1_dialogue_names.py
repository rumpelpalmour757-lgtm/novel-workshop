"""dialogue_lines.py without a name list, and with names that are not in the text.

Before: without --names every line was listed under "叙述里没写明是谁说的", also where the text says 老郝说; and a name
given with --names that never occurs in the text sorted nothing, without a word.

Now, on the command line: with no names (and no speakers in the voice file) the names are read from the plainest
speaking tags and the report says they were found that way; when none is found the report says nothing was sorted and
shows the command to run; a given name that is not in the text is named. With names given and all of them in the text
the report is what it was, in text and in JSON.
"""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from run_tests import ROOT, run, script  # noqa: E402
import _here  # noqa: E402

LINES = script("dialogue_lines.py")
SCENE = ROOT / "demo" / "01-dialogue-lines" / "scene.md"
OLD_HEADING = "叙述里没写明是谁说的"
OLD_KEYS = {"attribution_review", "dialogue_lines", "file", "flagged", "limits", "long_lines_listed", "sha256",
            "speakers", "unattributed", "voices"}


def paragraphs(*items):
    return "\n\n".join(items) + "\n"


def detect(text):
    return _here.load(LINES).detect_names(text)


class Command(unittest.TestCase):
    def report(self, text, *args):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ch.md"
            path.write_bytes(text.encode("utf-8"))
            code, plain, err = run(LINES, path, *args)
            self.assertEqual(code, 0, err)
            code, js, err = run(LINES, path, *args, "--format", "json")
            self.assertEqual(code, 0, err)
        return plain, json.loads(js)


class WithoutNames(Command):
    def test_the_demo_scene_is_sorted_as_with_its_names(self):
        text = SCENE.read_bytes().decode("utf-8")
        plain, report = self.report(text)
        given = self.report(text, "--names", "老郝,丁穗,冯姐")[1]
        self.assertEqual(report["name_list"], {"source": "auto", "auto_detected": ["老郝", "丁穗", "冯姐"], "not_found": []})
        self.assertEqual(report["speakers"], given["speakers"])
        self.assertEqual(report["unattributed"], given["unattributed"])
        self.assertNotIn(OLD_HEADING, plain)
        first = plain.splitlines()[1]
        for word in ("--names", "自动", "老郝、丁穗、冯姐"):
            self.assertIn(word, first)
        self.assertIn("== 老郝，3 处", plain)

    def test_no_name_found_says_nothing_was_sorted_and_shows_the_command(self):
        plain, report = self.report(paragraphs("“走。”", "“去哪？”他问。", "“码头。”她说。"))
        self.assertEqual(report["name_list"], {"source": "none", "auto_detected": [], "not_found": []})
        self.assertEqual((report["speakers"], len(report["unattributed"])), ({}, 3))
        self.assertNotIn(OLD_HEADING, plain)
        self.assertIn("没有按人分栏", plain)
        self.assertRegex(plain, r"python3 dialogue_lines\.py \S+ --names ")

    def test_a_speaker_the_script_missed_is_not_reported_as_not_written(self):
        # 高 is one of the characters a found name may not have, so 高明 is missed although every line names him
        text = paragraphs("“走。”老郝说。", "“不走。”高明说。", "“走。”老郝说。", "“不走。”高明说。", "“走吧。”高明说。",
                          "“行。”高明说。")
        plain, report = self.report(text)
        self.assertEqual(report["name_list"]["auto_detected"], ["老郝"])
        self.assertEqual(report["attribution_review"]["runs"][0]["count"], 3)
        self.assertNotIn("没写明是谁说的", "".join(x for x in plain.splitlines() if x.startswith("  第 ")))
        self.assertIn("连着 3 句没分到人", plain)
        section = plain[plain.index("== 谁在说"):]
        note = section.splitlines()[1]
        for word in ("自动", "老郝", "不表示原文没写", "--names"):
            self.assertIn(word, note)
        # with the names given the same place is what it says: nothing is open
        plain, report = self.report(text, "--names", "老郝,高明")
        self.assertEqual(report["attribution_review"]["runs"], [])
        self.assertNotIn("自动", plain)

    def test_the_old_keys_stay(self):
        report = self.report(paragraphs("“走。”老周说。", "老周说：“快。”"))[1]
        self.assertEqual(set(report), OLD_KEYS | {"name_list"})
        self.assertEqual(list(report["speakers"]), ["老周"])

    def test_speakers_of_the_voice_file_are_the_name_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, voices = Path(tmp) / "ch.md", Path(tmp) / "voices.json"
            path.write_bytes(paragraphs("“走。”老周说。", "老周说：“快。”", "“好。”程棠说。", "程棠说：“来了。”").encode("utf-8"))
            voices.write_bytes(json.dumps({"speakers": {"程棠": {}}}, ensure_ascii=False).encode("utf-8"))
            code, out, err = run(LINES, path, "--voices", voices, "--format", "json")
            self.assertEqual(code, 0, err)
        report = json.loads(out)
        self.assertEqual(set(report), OLD_KEYS)
        self.assertEqual(list(report["speakers"]), ["程棠"])

    def test_line_endings_do_not_change_the_names(self):
        text = SCENE.read_bytes().decode("utf-8")
        self.assertEqual(detect(text.replace("\n", "\r\n")), detect(text))
        self.assertEqual(_here.load(LINES).detect_names(text.replace("\n\n", "\n"), "line"), detect(text))


class Detection(unittest.TestCase):
    def test_tags_after_and_before_a_line(self):
        self.assertEqual(detect(paragraphs("“走。”阿青说道。", "老许问：“去哪？”", "“码头。”阿青答。", "老许说：“行。”")),
                         ["阿青", "老许"])
        self.assertEqual(detect(paragraphs("「走。」阿青说。", "「去哪？」老许问。", "「码头。」阿青说。", "「行。」老许说。")),
                         ["阿青", "老许"])

    def test_one_tag_is_enough_only_for_a_name_the_text_keeps_using(self):
        self.assertEqual(detect(paragraphs("“走。”阿青说。", "“去哪？”")), [])
        self.assertEqual(detect(paragraphs("阿青推开门。", "“走。”阿青说。", "阿青没有回头。")), ["阿青"])

    def test_pronouns_and_people_named_by_a_common_noun_are_not_names(self):
        for who in ("他", "她", "我", "你", "他们", "那人", "有人", "女人", "老板", "司机", "护士"):
            with self.subTest(who=who):
                text = paragraphs("“走。”%s说。" % who, "%s说：“快。”" % who, "“好。”%s问。" % who, "%s站着。" % who)
                self.assertEqual(detect(text), [])

    def test_adverbs_gestures_and_hearsay_are_not_names(self):
        for tag in ("低声说", "又说", "他低声说", "她又问", "点头说", "笑着说", "沉吟道", "淡淡道", "回答说", "冷笑道",
                    "广播里说", "俗话说", "听人说", "小声问", "接着说", "想了想说", "没好气地说", "转身喊", "认真说",
                    "故意问", "补充道", "嘟囔道", "远处喊", "无奈道"):
            with self.subTest(tag=tag):
                text = paragraphs("“走。”%s。" % tag, "%s：“快。”" % tag, "“好。”%s。" % tag, "%s：“嗯。”" % tag)
                self.assertEqual(detect(text), [])

    def test_words_that_only_look_like_a_tag_are_not_names(self):
        # 知道, 听说, 小说, 问题: the verb is half of another word
        text = paragraphs("“走。”谁都知道。", "这事听说：“快。”", "“好。”这本小说。", "出了问题：“嗯。”", "“走。”谁都知道。")
        self.assertEqual(detect(text), [])

    def test_an_adverb_after_the_name_does_not_make_a_longer_name(self):
        text = paragraphs("“走。”阿青说。", "“快。”阿青说。", "“好。”阿青忙说。", "“嗯。”阿青忙说。")
        self.assertEqual(detect(text), ["阿青"])

    def test_a_word_that_follows_a_person_elsewhere_is_how_he_speaks_not_a_name(self):
        text = paragraphs("“走。”阿青说。", "“快。”阿青说。", "“好。”含笑道。", "“嗯。”含笑道。", "他含笑道：“行。”")
        self.assertEqual(detect(text), ["阿青"])
        text = paragraphs("“走。”阿青说。", "“快。”阿青说。", "“好。”怯怯道。", "“嗯。”赔罪道。", "阿青赔罪道：“行。”", "“嗯。”赔罪道。")
        self.assertEqual(detect(text), ["阿青"])

    def test_a_name_stays_a_name_where_the_prose_puts_it_after_a_person(self):
        # only between a person and a speaking verb is a word how that person speaks
        tags = ("“你来了。”老郝说。", "“来了。”老郝说。")
        self.assertEqual(detect(paragraphs(*tags, "她问他老郝去哪了。")), ["老郝"])
        self.assertEqual(detect(paragraphs(*tags, "“嗯。”阿青说。", "“嗯。”阿青说。", "门口站着阿青老郝两个人。")),
                         ["老郝", "阿青"])
        self.assertEqual(detect(paragraphs("“好。”阿青问，“他老郝去哪了？”", *tags, "“嗯。”阿青说。")), ["阿青", "老郝"])

    def test_words_of_the_narration_before_the_verb_are_not_names(self):
        cases = {
            paragraphs("“他九点到。”按理说，九点早过了。陈野看表。", "“再等等。”按理说，车该来了。", "陈野说：“走吧。”",
                       "“好。”陈野说。"): ["陈野"],
            paragraphs("老郝的口头禅很多。比如说：“票根撕左边。”", "比如说：“活的算行李。”", "“记住了。”丁穗说。",
                       "“记住就好。”丁穗说。"): ["丁穗"],
            paragraphs("“今晨发生地震。”电台报道。", "“伤亡不明。”电台报道。", "电台报了三遍。"): [],
            paragraphs("“今晨发生地震。”晚报报道。", "“伤亡不明。”晚报报道。", "晚报报了三天。"): [],
        }
        for text, names in cases.items():
            with self.subTest(text=text):
                self.assertEqual(detect(text), names)
                report = _here.load(LINES).inspect(text, auto_names=True)
                self.assertEqual(list(report["speakers"]), names)
        for word in ("照理", "譬如", "例如", "所以", "坦率", "顺势"):
            with self.subTest(word=word):
                self.assertEqual(detect(paragraphs("“走。”%s说。" % word, "%s说：“快。”" % word, "“好。”%s说。" % word)), [])

    def test_a_name_and_how_he_says_it_before_a_bare_dao_is_not_a_longer_name(self):
        # 老郝哼道: nothing else in the text says whether 老郝哼 is a name, so none is made up
        self.assertEqual(detect(paragraphs("“走。”老郝哼道。", "“不走。”老郝哼道。", "“哦。”丁穗奇道。", "“哦？”丁穗奇道。")), [])
        # the text uses the first two characters on their own: they are the name
        self.assertEqual(detect(paragraphs("老郝推门进来。", "“走。”老郝哼道。", "“不走。”老郝哼道。", "老郝没有回头。",
                                           "老郝坐下了。")), ["老郝"])
        # a name of three characters: the text has it without 道 after it, or with another verb
        self.assertEqual(detect(paragraphs("“走。”欧阳锋道。", "“不走。”欧阳锋道。", "欧阳锋转身出门。")), ["欧阳锋"])
        self.assertEqual(detect(paragraphs("“走。”丁穗奇说。", "“不走。”丁穗奇道。")), ["丁穗奇"])

    def test_the_function_sorts_by_found_names_only_when_asked(self):
        module = _here.load(LINES)
        text = paragraphs("“走。”阿青说。", "“快。”阿青说。")
        plain = module.inspect(text)
        self.assertEqual((plain["speakers"], len(plain["unattributed"])), ({}, 2))
        self.assertNotIn("name_list", plain)
        asked = module.inspect(text, auto_names=True)
        self.assertEqual(list(asked["speakers"]), ["阿青"])
        self.assertEqual(module.inspect(text, names=["老许", "阿青"], auto_names=True)["name_list"]["auto_detected"], [])


class GivenNames(Command):
    def test_all_names_in_the_text_the_report_is_what_it_was(self):
        text = SCENE.read_bytes().decode("utf-8")
        plain, report = self.report(text, "--names", "老郝,丁穗,冯姐")
        self.assertEqual(set(report), OLD_KEYS)
        self.assertIn("== " + OLD_HEADING + "，1 处", plain)
        self.assertEqual(plain.splitlines()[1], "")
        for name in ("output.txt", "output-exchanges.txt"):  # the stored demo output, made with the same names
            args = ["--names", "老郝,丁穗,冯姐"] + (["--exchanges"] if "exchanges" in name else [])
            code, out, err = run(LINES, "01-dialogue-lines/scene.md", *args, cwd=ROOT / "demo")
            self.assertEqual(code, 0, err)
            # Windows prints the path with its own separator and ends lines its own way; neither is the report.
            out = out.replace("\r\n", "\n").replace("01-dialogue-lines\\scene.md", "01-dialogue-lines/scene.md")
            self.assertEqual(out, (SCENE.parent / name).read_bytes().decode("utf-8"))

    def test_a_name_that_is_not_in_the_text_is_named(self):
        text = SCENE.read_bytes().decode("utf-8")
        plain, report = self.report(text, "--names", "老许,老郝,小满")
        self.assertEqual(report["name_list"], {"source": "given", "auto_detected": [], "not_found": ["老许", "小满"]})
        self.assertEqual(list(report["speakers"]), ["老郝"])  # given names are never replaced by found ones
        notes = [line for line in plain.splitlines() if line.startswith("--names")]
        self.assertEqual(len(notes), 2)
        self.assertIn("老许", notes[0])
        self.assertIn("小满", notes[1])
        self.assertFalse(any("老郝" in line for line in notes))

    def test_no_given_name_in_the_text_does_not_read_as_a_finding_about_the_text(self):
        text = SCENE.read_bytes().decode("utf-8")
        plain, report = self.report(text, "--names", "老许,小满")
        self.assertEqual(report["name_list"]["not_found"], ["老许", "小满"])
        self.assertEqual((report["speakers"], len(report["unattributed"])), ({}, 10))
        self.assertNotIn("== " + OLD_HEADING, plain)
        self.assertIn("没有按人分栏", plain)

    def test_an_alias_of_the_voice_file_counts_as_the_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, voices = Path(tmp) / "ch.md", Path(tmp) / "voices.json"
            path.write_bytes(paragraphs("“走。”周师傅说。").encode("utf-8"))
            voices.write_bytes(json.dumps({"speakers": {"老周": {"aliases": ["周师傅"]}}}, ensure_ascii=False).encode("utf-8"))
            code, out, err = run(LINES, path, "--names", "老周", "--voices", voices, "--format", "json")
            self.assertEqual(code, 0, err)
        report = json.loads(out)
        self.assertNotIn("name_list", report)
        self.assertEqual(list(report["speakers"]), ["老周"])


if __name__ == "__main__":
    unittest.main()
