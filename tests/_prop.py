"""Seeded property checks for the regression suite. Standard library only (no Hypothesis), like the rest of tests/.

A property is checked on many generated inputs. Each input comes from its own random.Random(seed); the seeds of a
test are fixed (derived from the names of its class and method), so every run on every machine checks the same inputs,
the file run alone as well as the whole suite, and a failure is reproducible. When a check fails, the message names the
seed and the input; to re-run only that input:

    NW_PROP_SEED=<seed> NW_PROP_CASES=1 python -I -B tests/run_tests.py --jobs 1

NW_PROP_CASES raises or lowers how many inputs each property gets (default: the number the test asks for);
NW_PROP_SEED replaces the first seed, to look at other inputs than the fixed ones. Both are read under python -I too
(isolated mode ignores only the PYTHON* variables), so leave them unset for the fixed inputs; CI sets neither.
"""
import os
import random
import zlib

_SEED = os.environ.get("NW_PROP_SEED", "").strip()
_CASES = os.environ.get("NW_PROP_CASES", "").strip()


def seeds(test, cases):
    """The seeds a test checks: cases of them, fixed for the test, or starting at NW_PROP_SEED."""
    count = int(_CASES) if _CASES else cases
    name = "%s.%s" % (type(test).__name__, test.id().rsplit(".", 1)[-1])  # not the module: it is __main__ when run alone
    first = int(_SEED) if _SEED else zlib.crc32(name.encode("utf-8")) * 1000
    return [first + k for k in range(count)]


def check(test, generate, prop, cases=100):
    """Check prop(generate(rng)) for each seed of the test. prop raises AssertionError (or any error) on a
    counterexample; the error is re-raised with the seed and the generated input, so it can be reproduced."""
    for seed in seeds(test, cases):
        value = "(the input could not be generated)"
        try:
            value = generate(random.Random(seed))
            prop(value)
        except Exception as exc:  # noqa: BLE001 - re-raised with the seed, never swallowed
            shown = repr(value)
            if len(shown) > 1500:
                shown = shown[:1500] + "... (%d characters)" % len(shown)
            raise AssertionError("counterexample at seed %d (NW_PROP_SEED=%d NW_PROP_CASES=1 reproduces it)\n"
                                 "input: %s\n%s: %s" % (seed, seed, shown, type(exc).__name__, exc)) from exc


# Material for generated inputs: neutral, newly written words (no manuscript text).
HAN = "的一是在不了有和人这中大为上个国我以要他时来用们生到作地于出就分对成会可主发年动同工也能下过子说产种面而方后多定行学法所民得经十三之进着等部度家电力里如水化高自二理起小物现实加量都两体制机当使点从业本去把性好应开它合还因由其些然前外天政四日那社义事平形相全表间样与关各重新线内数正心反你明看原又么利比或但质气第向道命此变条只没结解问意建月公无系军很情者最立代想已通并提直题党程展五果料象员革位入常文总次品式活设及管特件长求老头基资边流路级少图山统接知较将组见计别她手角期根论运农指几九区强放决西被干做必战先回则任取据处府"
SPEECH_SAFE_HAN = "林周岚韩冯穗郝丁宋许沈陆蒋邹贺温江叶秦云霜梅松竹兰雪峰河川波涛远航"


def han(rng, low=2, high=12, pool=HAN):
    return "".join(rng.choice(pool) for _ in range(rng.randint(low, high)))


def sentence(rng, low=3, high=14):
    return han(rng, low, high) + rng.choice("。。。！？")


def names(rng, count):
    """count different two-character names from characters that are no speech word, pronoun or common word."""
    out = []
    while len(out) < count:
        name = han(rng, 2, 2, SPEECH_SAFE_HAN)
        if name not in out and not any(name in other or other in name for other in out):
            out.append(name)
    return out
