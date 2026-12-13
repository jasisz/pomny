"""A bridge for now: Python reads a .pomny file, Aver runs it.

Yes/no words so far: since, ever, and, or, not, is, surely, maybe, for one world or two people apart. Anything else is refused.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pomny.syntax import NO, YES, PomnyError, Program, matches  # noqa: E402

TRUE, FALSE = "Lives.Word.Not(Lives.Word.Is(-1, 1))", "Lives.Word.Is(-1, 1)"


class Places:
    """Every since and every last value gets a place. A place holds 0 until something is written there."""
    def __init__(self, p):
        self.p, self.at, self.names = p, {}, {}

    def place(self, x):
        return self.at.setdefault(x, len(self.at))

    def number(self, text):
        return self.names.setdefault(text, len(self.names) + 1)

    def word(self, x):
        k = x[0]
        if x in (("const", YES), ("const", NO)):
            return TRUE if x[1] == YES else FALSE
        if k == "since":
            return f"Lives.Word.Is({self.place(x)}, 1)"
        if k == "is" and x[1][0] == "last":
            return f"Lives.Word.Is({self.place(x[1])}, {self.number(x[2])})"
        if k == "not":
            return f"Lives.Word.Not({self.word(x[1])})"
        if k in ("and", "or"):
            return f"Lives.Word.{k.capitalize()}({self.word(x[1])}, {self.word(x[2])})"
        if k == "mode":
            return f"Lives.Word.{x[1].capitalize()}({self.word(x[2])})"
        raise PomnyError(f"Aver cannot run '{k}' yet")

    def writes(self, e):
        out = []
        for x, at in self.at.items():
            if x[0] == "since":
                if any(matches(e, q) for q in x[1]):
                    out.append((at, 1))
                elif any(matches(e, q) for q in x[2]):
                    out.append((at, 0))
            else:
                for name, binds, i in x[1]:
                    if matches(e, (name, binds)):
                        out.append((at, self.number(e[1 + i])))
                        break
        return "[" + ", ".join(f"Apart.Write(place = {a}, value = {v})" for a, v in out) + "]"


def load(source):
    p = Program(source)
    if p.thing or p.sums or p.open or p.minimum:
        raise PomnyError("Aver cannot run things or numbers yet")
    if p.closes:
        raise PomnyError("Aver cannot run questions that end with 'until' yet")
    if p.apart and len(p.people) != 2:
        raise PomnyError("Aver can only run two people apart yet")
    return p


def program(p):
    at = Places(p)
    me = lambda d: "Lives.Who." + ("Me", "You")[d]
    asked = [f"Lives.Question(who = {me(p.asker(who))}, word = {at.word(x)})" for who, _, x in questions(p)]
    needs = [at.word(p.guards[e]) for e in p.events]
    whose = lambda e: me(p.who(e)) if p.apart and e[0] != p.sync else "Lives.Who.Together"
    acts = [f"Lives.Act(who = {whose(e)}, needs = {n}, writes = {at.writes(e)})" for e, n in zip(p.events, needs)]
    return f"Lives.Program(places = {len(at.at)}, acts = [{', '.join(acts)}], asked = [{', '.join(asked)}])"


def questions(p):
    return [(who, text, x) for who, qs in p.questions.items() for text, x in qs.items()]


def module(p, events):
    return f'''module Tree
    intent = "Written by tree.py."
    exposes [main]
    depends [Apart, Lives, Glue, Find]
    effects [Console.print]

fn source() -> Lives.Program
    ? "The program, read by Python."
    {program(p)}

fn line(bits: List<Bool>) -> String
    ? "What can be noticed, as one line of 0 and 1."
    match bits
        [] -> ""
        [true, ..rest] -> "1" + line(rest)
        [false, ..rest] -> "0" + line(rest)

fn play(small: Find.Small, at: Int, events: List<Int>) -> Unit
    ? "After every event: the answers, then what is allowed. Only the number of the situation is kept."
    ! [Console.print]
    match events
        [] -> Unit
        [event, ..rest] -> arrive(small, Glue.go(Glue.row(small.rows, at).ways, event), rest)

fn arrive(small: Find.Small, at: Int, rest: List<Int>) -> Unit
    ? "Say what can be noticed here and go on."
    ! [Console.print]
    Console.print(line(Glue.row(small.rows, at).shows))
    play(small, at, rest)

fn begin(found: Result<Find.Small, String>) -> Unit
    ? "How many situations there are, then the events."
    ! [Console.print]
    match found
        Result.Err(why) -> Console.print(why)
        Result.Ok(small) -> start(small)

fn start(small: Find.Small) -> Unit
    ? "From the beginning."
    ! [Console.print]
    Console.print("{{List.len(small.rows)}}")
    play(small, small.start, {events})

fn main() -> Unit
    ? "Find the situations, then run the events."
    ! [Console.print]
    begin(Find.derive(source()))
'''
