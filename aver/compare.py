"""Aver and the Python engine, side by side: how many situations each finds, and everything that can be noticed
(answers, and which events are allowed) after every one of 300 random attempts.

python3 aver/compare.py AVER SEED RANDOM_PROGRAMS [FILE...]
"""
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import tree
from pomny.derive import Memory
from pomny.runtime import World
from pomny.syntax import YES, PomnyError

PATTERNS = ["a", "b", "c", "d", "a or c", "b or d"]


def phrase(r, depth):
    if depth == 0 or r.random() < .15:
        k = r.random()
        return f"({r.choice(PATTERNS)} ever)" if k < .2 else f"v is {r.choice('pq')}" if k < .4 else f"({r.choice(PATTERNS)} since last {r.choice(PATTERNS)})"
    k = r.choice(["and", "or", "not"])
    return f"(not {phrase(r, depth - 1)})" if k == "not" else f"({phrase(r, depth - 1)} {k} {phrase(r, depth - 1)})"


def invent(r):
    events = "\n".join(f"    {e}" + (f"     if {phrase(r, r.choice([0, 1, 2]))}" if r.random() < .5 else "") for e in ("a", "b", "c", "d X"))
    n = r.choice([1, 2, 3])
    words = "\n".join(f"    w{i} = {phrase(r, r.choice([1, 2]))}" for i in range(n))
    return f"kind X = p, q\n\nhappen\n{events}\n\nword\n    v = X of last d\n{words}\n\nask\n    anyone : {', '.join(f'w{i}' for i in range(n))}\n"


def settled(r, depth):
    """Like phrase, but sometimes it asks what is sure and what is possible."""
    k = r.random()
    if depth and k < .4:
        return f"({settled(r, depth - 1)} {r.choice(['and', 'or'])} {settled(r, depth - 1)})"
    return f"{r.choice(['surely', 'maybe'])} {phrase(r, 1)}" if k < .8 else phrase(r, 1)


def invent_apart(r):
    """Two people, far from each other until they meet."""
    global PATTERNS
    old, PATTERNS = PATTERNS, ["a", "b", "c", "meet", "a or b"]
    person = lambda text: re.sub(r"\bX\d\b", lambda m: f"{m[0].lower()}({r.choice(['Ola', 'Jan'])})", text)
    sub = lambda text: person(re.sub(r"\([abc] ever\)|\([^()]* since last meet\)", lambda m: r.choice(["X1", "X2"]), text))
    sure = lambda: f"{r.choice(['surely', 'maybe'])} {sub(phrase(r, 1))}"
    need = lambda: f"     if {sure()}" + (f" {r.choice(['and', 'or'])} {sure()}" if r.random() < .3 else "") if r.random() < .5 else ""
    events = "".join(f"    {e}{need()}\n" for e in ("a U", "b U", "c U"))
    one, two = r.sample("abc", 2)
    out = f"kind U = Ola, Jan\n\napart U until meet\n\nhappen\n{events}    meet\n\nword\n    v = U of last {r.choice('abc')}\n    x1(U) = {one} U since last {two} U\n    x2(U) = {two} U since last {r.choice([one, 'meet'])}\n"
    out += f"    w = {sub(settled(r, 1))}\n    z = {sub(settled(r, 2))}\n\nask\n    U : w, z\n"
    PATTERNS = old
    return out.replace("v is p", "v is Ola").replace("v is q", "v is Jan")


def small(source):
    """The memory, unless there is too much to look through."""
    try:
        return Memory(tree.load(source), limit=150)
    except PomnyError as e:
        if "too many" in str(e):
            return None
        raise


def compare(aver, source, r):
    p, here = tree.load(source), Path(__file__).resolve().parent
    memory, events = Memory(p), [r.randrange(len(p.events)) for _ in range(300)]
    with tempfile.TemporaryDirectory() as d:
        for n in ("forget.av", "apart.av", "surely.av", "meetings.av", "empty.av", "pasts.av", "joins.av", "lives.av", "glue.av", "find.av"):
            shutil.copy(here / n, d)
        (Path(d) / "tree.av").write_text(tree.module(p, events))
        run = subprocess.run([aver, "run", "tree.av", "--module-root", "."], cwd=d, capture_output=True, text=True, timeout=60)
    got = run.stdout.split("\n")[:-1]
    if run.returncode or len(got) != len(events) + 1:
        raise SystemExit(source + (run.stdout + run.stderr)[-1500:])
    w, want = World(memory), [str(len(memory.next))]
    for e in events:
        if w.may(p.events[e]):
            w.happen(p.events[e])
        a = w.answers()
        want.append("".join(str(int(x)) for x in [m for who, text, _ in tree.questions(p) for m in (a[who, text] == (YES,), YES in a[who, text])] + [w.may(x) for x in p.events]))
    return len(memory.next), sum(map(len, want[1:])), got == want


if __name__ == "__main__":
    aver, seed, count, *files = sys.argv[1:]
    r, seen, bad, largest, skipped = random.Random(int(seed)), 0, 0, 0, 0
    for source in [Path(f).read_text() for f in files] + [(invent_apart if i % 2 else invent)(r) for i in range(int(count))]:
        if small(source) is None:
            skipped += 1
            continue
        size, n, same = compare(aver, source, r)
        seen, largest, bad = seen + n, max(largest, size), bad + (not same)
        if not same:
            print("DIFFERENT:\n" + source)
    print(f"{len(files) + int(count) - skipped} programs ({skipped} too big and skipped), up to {largest} situations, {seen} results compared, {bad} programs differ")
    sys.exit(bad > 0)
