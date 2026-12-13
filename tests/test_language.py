"""python3 -m unittest"""
import os
import pathlib
import random
import subprocess
import sys
import unittest

from pomny import Memory, PomnyError, Program, World
from pomny.syntax import HIDDEN, NO, NONE, YES
from .compare import compare
from .history import History
from .random_programs import random_program

ROOT = pathlib.Path(__file__).resolve().parent.parent
SECONDS = float(os.environ.get("POMNY_SECONDS", 1))      # per program; raise it for a longer hunt


def world(source, *events):
    w = World(Memory(Program(source)))
    for e in events:
        w.happen(e)
    return w


def normal(questions):
    """The same meaning, whatever order the arguments of an event were given in."""
    if isinstance(questions, dict):
        return {k: normal(v) for k, v in questions.items()}
    if isinstance(questions, tuple):
        out = tuple(map(normal, questions))
        return tuple(sorted(out)) if out and all(isinstance(x, tuple) and len(x) == 2 and isinstance(x[0], int) for x in out) else out
    return questions


class Examples(unittest.TestCase):
    def test_answers_match_the_full_history(self):
        for f in sorted((ROOT / "examples").glob("*.pomny")):
            with self.subTest(f.stem):
                self.assertGreater(compare(f.read_text(encoding="utf-8"), SECONDS)[0], 0)

    def test_demos_run_without_refusals(self):
        for f in sorted((ROOT / "examples").glob("*.events")):
            with self.subTest(f.stem):
                w = world(f.with_suffix(".pomny").read_text(encoding="utf-8"))
                for line in f.read_text(encoding="utf-8").splitlines():
                    if line.split("--")[0].strip() and "refused" not in line:
                        w.happen(line.split("--")[0].strip())


class Readme(unittest.TestCase):
    def test_programs_and_outputs_are_real(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for name in ("marriage", "robot", "servers", "love", "grammar"):
            with self.subTest(name):
                self.assertIn((ROOT / f"examples/{name}.pomny").read_text(encoding="utf-8").strip(), readme)
                out = subprocess.run([sys.executable, "-m", "pomny", "run", f"examples/{name}.pomny", "--events", f"examples/{name}.events"], cwd=ROOT, capture_output=True, text=True)
                self.assertIn(out.stdout.strip(), readme)
        listed = subprocess.run([sys.executable, "-m", "pomny", "situations", "marriage"], cwd=ROOT, capture_output=True, text=True)
        self.assertIn(listed.stdout.strip(), readme)


class RandomPrograms(unittest.TestCase):
    def test_answers_match_the_full_history(self):
        ran = 0
        for seed in range(int(60 * SECONDS)):
            source = random_program(seed)
            try:
                memory = Memory(Program(source), limit=3000)
            except PomnyError:
                continue
            ran += 1
            compare(source, SECONDS / 5, seed, memory=memory)
        self.assertGreater(ran, 5)


class OnceBroken(unittest.TestCase):
    def test_a_phase_can_end_at_a_meeting(self):
        source = """
kind U = Ola, Jan
apart U until sync
until sync
    happen
        ping U
    ask
        U : ping ever
always
    happen
        sync
    ask
        U : sync ever
"""
        w = world(source, "ping Ola", "sync")
        self.assertFalse(w.may(("ping", "Jan")))
        self.assertEqual(w.answers(), {("Ola", "sync ever"): (YES,), ("Jan", "sync ever"): (YES,)})
        compare(source, SECONDS)

    def test_one_person_is_never_two_people(self):
        source = """
kind U = Ola, Jan, Ewa
apart U until sync
happen
    set U
    sync
word
    who = U of last set
ask
    U : who, maybe(who is Ola and who is Jan), maybe(who is Ola)
"""
        a = world(source, "set Ola", "set Jan", "set Ewa", "sync").answers()
        self.assertEqual(a["Ola", "who"], ("Ewa", "Jan", "Ola"))
        self.assertEqual(a["Ola", "maybe(who is Ola and who is Jan)"], (NO,))
        self.assertEqual(a["Ola", "maybe(who is Ola)"], (YES,))
        compare(source, SECONDS)

    def test_numbers_asked_only_about_things(self):
        for total, events in (("sum of N over add", ["add 4", "make"]), ("number of M with alive(M)", ["add 1", "make", "make"])):
            source = f"""
kind M
kind N = 1..
happen
    make new M
    add N
word
    alive(M) = make M ever
    total    = {total}
    value(M) = total, while alive(M)
ask
    user : each M: value(M)
"""
            self.assertEqual(world(source, *events).answers()["user", "value(n1)"], ("4",) if "sum" in total else ("2",))
            compare(source, SECONDS)

    def test_roles_share_one_kind(self):
        source = """
kind T
happen
    rename from:T to:T
ask
    user : from of last rename, to of last rename
"""
        self.assertEqual(world(source, "rename old new").answers(), {("user", "from of last rename"): ("old",), ("user", "to of last rename"): ("new",)})

    def test_nobody_counts_what_they_have_not_heard_of(self):
        source = """
kind U = Ola, Jan
kind M
apart U until sync
happen
    make U new M
    act U if number of M with (1 > 0) >= 1 so far
    touch U M
    sync
ask
    U : number of M with (1 > 0)
"""
        w = world(source, "make Ola")
        self.assertEqual(sorted(w.answers().values()), [("0",), ("1",)])
        self.assertFalse(w.may(("act", "Jan")))
        self.assertFalse(w.may(("touch", "Jan", "n1")))
        w.happen("sync")
        self.assertTrue(w.may(("act", "Jan")) and w.may(("touch", "Jan", "n1")))
        compare(source, SECONDS)

    def test_a_question_in_two_phases_lasts_as_long_as_either(self):
        source = "happen a\nhappen stop\nhappen finish\nuntil stop\n    ask user : a ever\nuntil finish\n    ask user : a ever\n"
        self.assertEqual(world(source, "a", "stop").answers(), {("user", "a ever"): (YES,)})
        self.assertEqual(world(source, "a", "stop", "finish").answers(), {})
        compare(source, SECONDS)

    def test_an_ending_on_an_event_means_what_it_says(self):
        base = "kind U = Ola, Jan\nkind N = 1, 2\nhappen\n    love U\n    leave U\n    pay from:U to:U N\n    tick\n"
        endings = "ending\n    E-ed = E ever\n    E-ing(U) = E U since last leave U\n    E(U)-still = E U since last leave U\n    E-er = U of last E\n    E-held = E or tick since last leave\n    E-what = N of last E\n    W-un = not W\n    E-never = E-ed-un\n"
        same = {
            "love-ed": "love ever", "love(Ola)-ed": "love U:x ever", "love-er": "U of last love", "love-ed-un": "not love ever",
            "love(Ola)-never": "not love U:x ever", "love-ing(Jan)": "love U:y since last leave U:y", "love(Jan)-still": "love U:y since last leave U:y", "love(Jan)-still-un": "not (love U:y since last leave U:y)", "love(Ola)-held": "love U:x or tick since last leave",
            "pay(from:Ola)-ed": "pay from:x ever", "pay(from:Ola, to:Jan)-what": "N of last pay from:x to:y", "pay(2, to:Jan)-ed": "pay N:n to:y ever",
        }
        for short, long in same.items():
            with self.subTest(short):
                a = Program(base + endings + f"ask user : {short}").questions["user"]
                b = Program(base + f"word q(x:U)-and(y:U)-and-also(n:N) = {long}\nask user : q(Ola)-and(Jan)-and-also(2)").questions["user"]
                self.assertEqual(*[sorted(map(str, normal(x).values())) for x in (a, b)])
        compare(base + endings + "ask user : love(Ola)-ed, love-ing(Jan), love-er, pay(from:Ola)-what", SECONDS)

    def test_an_event_in_a_parameterised_ending_may_vary(self):
        source = "kind U = Ola, Jan\nhappen love U if not been(U)\nword been(U) = love(U)-ed\nending E-ed = E ever\nask user : been(Ola), been(Jan)"
        self.assertEqual(world(source, "love Ola").answers(), {("user", "been(Ola)"): (YES,), ("user", "been(Jan)"): (NO,)})

    def test_is_not(self):
        base = "kind U = Ola, Jan\nkind C = red, blue\nhappen a U C\nword c = C of last a\nask user : "
        self.assertEqual(Program(base + "c is not red and a ever").questions["user"]["c is not red and a ever"], Program(base + "(not c is red) and a ever").questions["user"]["(not c is red) and a ever"])

    def test_a_refusal_says_what_is_missing(self):
        source = """
kind N = 1..
happen
    put N
    take N if opened and not locked and left >= N
    open
    lock if opened or locked
    end
until end
    happen peek
word
    opened = open ever
    locked = lock ever
    left = sum of N over put - sum of N over take
ask
    user : opened, locked, left
"""
        w = world(source)
        for event, why in (("take 1", "needs opened"), ("lock", "needs opened or locked")):
            with self.assertRaisesRegex(PomnyError, f"{why}$"):
                w.happen(event)
        w.happen("open")
        with self.assertRaisesRegex(PomnyError, "needs left >= N$"):
            w.happen("take 1")
        w.happen("put 3")
        w.happen("take 2")
        w.happen("lock")
        w.happen("end")
        for event, why in (("take 1", "needs not locked"), ("peek", "needs not end ever")):
            with self.assertRaisesRegex(PomnyError, f"{why}$"):
                w.happen(event)

    def test_a_forgotten_reason_is_not_made_up(self):
        source = "happen a\nhappen b\nhappen c if a ever and b ever and not (a ever and b ever)\nask user : 1 > 2"
        w = world(source, "a")
        self.assertEqual(w.remembers(), {"things": 0, "texts": 0, "numbers": 0})
        with self.assertRaisesRegex(PomnyError, "needs a ever and b ever and not"):
            w.happen("c")

    def test_one_number_is_left_after_a_meeting(self):
        source = "kind S = paris, tokyo, rome\nkind N = 1..\napart S until sync\nhappen\n    stock S N\n    sell S N if left >= N so far\n    sync\nword left = sum of N over stock - sum of N over sell\nask S : left"
        w = world(source)
        for event, kept in (("stock paris 9", 1), ("sync", 1), ("sell paris 2", 2), ("sell tokyo 3", 3), ("sell rome 1", 4), ("sync", 1), ("sell rome 3", 2), ("stock paris 4", 3)):
            w.happen(event)
            self.assertEqual(w.remembers()["numbers"], kept, event)
        compare(source, SECONDS)

    def test_what_can_still_happen(self):
        """The engine looks at its situations; the full history tries out every order of the next events."""
        rng, said = random.Random(5), {YES: 0, NO: 0}
        for _ in range(800):
            fact = lambda: rng.choice(["not ", ""]) + rng.choice([f"{x} ever" for x in "abcd"] + [f"({x} since last {y})" for x in "abcd" for y in "abcd" if x != y])
            guard = lambda: rng.choice(["", f" if {fact()}", f" if {fact()} and {fact()}", f" if {fact()} or {fact()}"])
            source = "happen\n" + "".join(f"    {e}{guard()}\n" for e in "abcd") + "ask user : a still possible\n"
            memory = Memory(Program(source))
            w, full = World(memory), History(memory.program)
            full.far = 5
            for e in [""] + rng.choices("abcd", k=6):
                if e and not w.may((e,)):
                    continue
                if e:
                    w.happen((e,))
                    full.add((e,))
                answer, = w.answers()["user", "a still possible"]
                said[answer] += 1
                self.assertEqual((answer,), full.answers()["user", "a still possible"], f"{source}after {full.events}")
        self.assertGreater(min(said.values()), 30, said)

    def test_somebody_can_say_no(self):
        """A text or a value that looks like an answer of the language is still only what somebody wrote."""
        source = "kind T\nhappen say T\nask user : T of last say, say ever"
        self.assertEqual(world(source).answers()["user", "T of last say"], (NONE,))
        for text in ("none", "hidden", "yes", "no"):
            self.assertEqual(world(source, f"say {text}").answers()["user", "T of last say"], (text,))
        source = "kind M\nkind V = yes, no\nhappen\n    vote V new M\n    drop M if vote M ever and not drop M ever\nask user : each M: V of last vote M, while not (drop M ever)"
        w = world(source, "vote no")
        self.assertEqual((w.remembers()["things"], list(w.answers().values())), (1, [("no",)]))
        compare(source, SECONDS)

    def test_typos_are_errors(self):
        base = "kind U = Ola, Jan\nkind N = 1, 2\nhappen score U N\nword points(U) = N of last score U\n"
        with self.assertRaises(PomnyError):
            Program(base + "ask user : U of higest points(U)")
        w = world(base + "ask user : U of highest points(U)")
        for bad in ("score Ola 1 2", "score Ola", "score Ewa 1", "skore Ola 1"):
            with self.assertRaises(PomnyError, msg=bad):
                w.happen(bad)


class Refused(unittest.TestCase):
    """Programs that must not run, and a piece of the reason the author gets."""
    cases = {
        "can change before you sync": "kind U = Ola, Jan\nkind N = 1..\napart U until sync\nhappen\n  put U N\n  spend U N if pot >= N\n  sync\nword pot = sum of N over put - sum of N over spend\nask U : pot",
        "surely or maybe": "kind U = Ola, Jan\napart U until sync\nhappen\n  on U\n  off U if on since last off\n  sync\nask U : on ever",
        "defined through itself": "happen a\nword x = not x\nask user : x",
        "nobody asks": "happen a",
        "can only be asked about": "happen\n  a if b still possible\n  b\nask user : a ever",
        "depends on a number": "kind N = 1..\nhappen\n  put N\n  win if pot >= 10\nword pot = sum of N over put\nask user : win still possible",
        "together with 'apart' yet": "kind U = Ola, Jan\napart U until sync\nhappen\n  on U\n  sync\nask U : on still possible",
        "put the condition on what you do afterwards": "kind U = Ola, Jan\napart U until sync\nhappen\n  on U\n  sync if on ever\nask U : on ever",
        "put it under 'always'": "kind U = Ola, Jan\napart U until sync\nuntil leave\n  happen\n    leave U\n    sync\nask U : leave ever",
        "already yes or no": "kind V = yes, no\nhappen put V\nask user : put ever is yes",
        "'none' can't be a value": "kind V = none, p\nhappen put V\nask user : put ever",
        "'hidden' can't be a value": "kind V = p, hidden\nhappen put V\nask user : put ever",
        "not an event": "happen a\nask user : b ever",
        "I don't know the word": "happen a\nask user : c",
        "two arguments called the same": "kind U = Ola, Jan\nhappen pay U U\nask user : pay ever",
        "say so after 'over' too": "kind M\nkind D = 1, 2\nhappen make new M\nhappen set M D\nhappen tick\nask user : each M: sum of (D of last set M) over tick, while make M ever",
        "about two things": "kind M\nhappen make new M\nhappen link M to:M\nask user : each M: link M ever",
        "not used inside": "happen add\nask user : surely(sum of 1 over add > 0)",
        "can't be an answer": "kind M\nhappen make new M\nask user : each M: M of last make M",
        "compared, and something": "kind T\nhappen say T if T > 0\nask user : say ever",
        "ranked, and something": "kind U = Ola, Jan\nkind C = red, blue\nhappen a U C\nask user : U of highest (C of last a U)",
        "needs a kind after it": "happen make new\nask user : make ever",
        "x-loop' is defined through itself": "happen a\nword x = a ever\nending W-loop = W-loop\nask user : x-loop",
        "an event, not a word": "happen a\nending W-un = not W\nask user : a-un",
        "is not an event, so this ending": "happen a\nword x = a ever\nending E-ed = E ever\nask user : x-ed",
        "given twice": "kind U = Ola, Jan\nhappen a U\nending E-ing(U) = E U ever\nask user : a(Ola)-ing(Jan)",
        "needs to know which U": "kind U = Ola, Jan\nhappen a U\nending E(U)-ing = E U ever\nask user : a-ing",
        "'x' is not an event": "kind U = Ola, Jan\nhappen a U\nword x = a ever\nending E(U)-ing = E U ever\nask user : x-ing",
        "say which argument": "kind U = Ola, Jan\nhappen pay from:U to:U\nending E-ed = E ever\nask user : pay(Ola)-ed",
        "has no argument Ewa": "kind U = Ola, Jan\nhappen a U\nending E-ed = E ever\nask user : a(Ewa)-ed",
        "more than 50 words deep": "happen a\n" + "\n".join(f"word x{i} = x{i + 1}" for i in range(61)) + "\nword x61 = a ever\nask user : x0",
        "compare it with 'is' first": "kind T\nhappen say T\nhappen act if not (T of last say)\nask user : act ever",
        "a hidden value can't be added": "happen add\nask user : sum of (1, visible while add ever) over add",
        "added or subtracted": "kind N = 1, 2\nhappen add\nask user : (N of highest 1) + 1",
        "I don't know the word '²'": "happen add\nask user : ² + 1",
        "the same name twice": "kind U = Ola, Jan\nhappen a U\nword voted(x:U)-with(x:U) = a U:x ever\nask user : voted(Ola)-with(Jan)",
        "'1' already means": "happen a\nword 1 = a ever\nask user : 1",
        "name of an argument": "kind U = Ola, Jan\nhappen a U\nword x(a:U) = a U:a ever\nask user : x(Ola)",
        "does not mention": "kind U = Ola, Jan\nhappen a U\nask user : each U: a ever",
    }

    def test_reasons(self):
        for reason, source in self.cases.items():
            with self.subTest(reason), self.assertRaisesRegex(PomnyError, reason):
                Memory(Program(source))


class Forgetting(unittest.TestCase):
    letter = (ROOT / "examples/letter.pomny").read_text(encoding="utf-8")

    def test_nothing_is_left_of_a_burned_letter(self):
        w = world(self.letter, "write Ola I miss you", "open Jan n1")
        self.assertEqual(w.remembers()["texts"], 1)
        w.happen("burn Ola n1")
        self.assertEqual((w.remembers()["texts"], w.remembers()["things"]), (0, 0))
        self.assertTrue(w.same_as(World(w.memory)))

    def test_a_thing_takes_its_numbers_with_it(self):
        w = world((ROOT / "examples/boxes.pomny").read_text(encoding="utf-8"), "make", "make", "fill n1 5", "fill n2 7", "take n1 2")
        self.assertEqual(w.answers()["robot", "inside(n1)"], ("3",))
        self.assertEqual(w.answers()["robot", "inside(n2)"], ("7",))
        self.assertFalse(w.may(("take", "n1", "4")))
        numbers = w.remembers()["numbers"]
        w.happen("scrap n1")
        self.assertEqual(w.remembers()["numbers"], numbers - 1)

    def test_different_pasts_one_world(self):
        love = (ROOT / "examples/love.pomny").read_text(encoding="utf-8")
        m = Memory(Program(love))
        a, b = World(m), World(m)
        for e in ["love Ola", "pass Jan", "meet"]:
            a.happen(e)
        for e in ["pass Ola", "pass Jan", "meet"]:
            b.happen(e)
        self.assertTrue(a.same_as(b))


if __name__ == "__main__":
    unittest.main()
