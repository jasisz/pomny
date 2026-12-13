"""A bridge for now: Python reads a .pomny file, Aver runs it.

Only yes/no words so far: since, ever, and, or, not, is. Anything else is refused.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pomny.syntax import NO, YES, PomnyError, Program, matches  # noqa: E402

TRUE, FALSE = "Forget.Word.Not(Forget.Word.Since([], []))", "Forget.Word.Since([], [])"


def word(p, x):
    k = x[0]
    if x in (("const", YES), ("const", NO)):
        return TRUE if x[1] == YES else FALSE
    if k == "since":
        on = [i for i, e in enumerate(p.events) if any(matches(e, q) for q in x[1])]
        off = [i for i, e in enumerate(p.events) if any(matches(e, q) for q in x[2])]
        return f"Forget.Word.Since({on}, {off})"
    if k == "is" and x[1][0] == "last":         # the last value is this one: written since anything else was written
        on, off = [], []
        for i, e in enumerate(p.events):
            for name, binds, at in x[1][1]:
                if matches(e, (name, binds)):
                    (on if e[1 + at] == x[2] else off).append(i)
                    break
        return f"Forget.Word.Since({on}, {off})"
    if k == "not":
        return f"Forget.Word.Not({word(p, x[1])})"
    if k in ("and", "or"):
        return f"Forget.Word.{k.capitalize()}({word(p, x[1])}, {word(p, x[2])})"
    raise PomnyError(f"Aver cannot run '{k}' yet")


def load(source):
    p = Program(source)
    if p.thing or p.apart or p.sums or p.open or p.minimum:
        raise PomnyError("Aver cannot run things, numbers or apart yet")
    return p


def questions(p):
    return [(who, text, x) for who, qs in p.questions.items() for text, x in qs.items()]


def module(p, events):
    allowed, asked = ([word(p, x) for x in xs] for xs in ([p.guards[e] for e in p.events], [x for *_, x in questions(p)]))
    lines = lambda xs: "[" + ", ".join(xs) + "]"
    return f'''module Tree
    intent = "Written by tree.py."
    exposes [main]
    depends [Forget, Play]
    effects [Console.print]

fn source() -> Play.Program
    ? "The program, read by Python."
    Play.Program(allowed = {lines(allowed)}, asked = {lines(asked)})

fn line(bits: List<Bool>) -> String
    ? "Answers as one line of 0 and 1."
    match bits
        [] -> ""
        [true, ..rest] -> "1" + line(rest)
        [false, ..rest] -> "0" + line(rest)

fn play(program: Play.Program, world: Play.World, events: List<Int>) -> Unit
    ? "For every event: was it allowed, and what can be known after it."
    ! [Console.print]
    match events
        [] -> Unit
        [event, ..rest] -> one(program, world, event, rest, Play.step(program, world, event))

fn one(program: Play.Program, world: Play.World, event: Int, rest: List<Int>, after: Play.World) -> Unit
    ? "Say what one event did and go on."
    ! [Console.print]
    Console.print(line([Play.may(program, world, event)]) + " " + line(Play.answers(program, after)))
    play(program, after, rest)

fn main() -> Unit
    ? "Run the events."
    ! [Console.print]
    play(source(), Play.begin(source()), {events})
'''
