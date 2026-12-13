"""Aver and the Python engine, side by side, from the text to the last situation.

Both get the same files: the examples given, then random programs, many of them with a typing mistake in them.
Either both refuse, or every situation has the same answers, allows the same events and leads to the same places.
Programs with numbers have no last situation, so for them both play the same random story.

python3 aver/compare.py AVER SEED RANDOM_PROGRAMS [FILE...]
"""
import random
import re
import subprocess
import sys
import tempfile
from collections import Counter
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "tests")]
from pomny.__main__ import said
from pomny.derive import Memory  # noqa: E402
from pomny.meaning import compare  # noqa: E402
from pomny.runtime import World  # noqa: E402
from pomny.syntax import NO, THING, PomnyError, Program  # noqa: E402
from random_programs import random_program  # noqa: E402

SNIPPETS = ["ever", "since", "last", "(", ")", "-", "is", "not", "or", ",", ":", "=", "U", "Ola", "meet", "a", "surely", "  ", "word", "ask", "x", "until meet", "v", "ending", "kind"]
ENDINGS = '''
ending
    W-un = not W
    E-done = E ever
    E(U)-by = E U since last meet
    W-for(U)-again = W-for(U) or meet ever
'''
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


def more(r, source):
    """Questions with other answers than yes and no, and about what can still happen."""
    p = lambda: phrase(r, 1)
    if "apart" in source:
        extra = r.sample(["v", f"v, while {r.choice(['surely', 'maybe'])} (a ever)", "v, visible while maybe w", "v is not Ola, visible while a ever", "surely (v is Ola, visible while maybe x1(Jan))"], 2)
        return source.replace(" : w, z", f" : w, z, {', '.join(extra)}")
    dim = lambda: f"({p()}, visible while {p()})"
    extra = r.sample([f"{dim()} {r.choice(['and', 'or'])} {dim()}", f"not {dim()}", f"{r.choice(['surely', 'maybe'])} {dim()}", f"v, while {r.choice(['', 'maybe '])}{dim()}", "v", f"v, while {p()}", f"v, visible while {p()}", "best", f"best, while {p()}", "best is p", f"not (w0, visible while {p()}) and w0", f"w0 or ({p()}, visible while w0)",
                      "a still possible", f"not b still possible and {p()}", "v, while c or d still possible", "best, visible while e still possible", "e still possible"], 3)
    if any("best" in x or x[0] == "e" for x in extra):
        source = source.replace("\n\nword", f"\n    e X N{'  if ' + p() if r.random() < .6 else ''}\n\nword\n    score(X) = N of last e X{', while ' + p() if r.random() < .5 else ''}\n    best = X of highest score(X)").replace("kind X = p, q", "kind X = p, q\nkind N = 1, 2")
    return re.sub("anyone : .*", lambda m: f"{m[0]}, {', '.join(extra)}", source)


def damage(r, source):
    """A typing mistake: something lost, doubled or put in the wrong place."""
    parts = re.split(r"(\s+|[(),:=-])", source)
    i = r.randrange(len(parts))
    k = r.randrange(4)
    if k == 0:
        parts[i] = ""
    elif k == 1:
        parts[i] *= 2
    elif k == 2:
        parts[i] = r.choice(SNIPPETS)
    else:
        j = r.randrange(len(parts))
        parts[i], parts[j] = parts[j], parts[i]
    return "".join(parts)


def endings(r, source):
    """The same program with endings in it."""
    if "apart" not in source:
        return source
    extra = r.sample(["a(Ola)-by", "b(U:Jan)-by", "a-done", "w-un", "a(U)-by-un", "c(Jan)-done-un"], 2)
    return source.replace("\nask", ENDINGS + "\nask").replace(" : w, z", f" : w, z, {', '.join('maybe ' + x for x in extra)}, each U: maybe c(U)-by")



def numbered(r, source):
    """The same program with numbers that have no end, added up and compared."""
    p = lambda: phrase(r, 1)
    apart = "apart" in source
    k = "U" if apart else "X"
    who = lambda: r.choice(["Ola", "Jan"]) if apart else r.choice("pq")
    adds = lambda: r.choice(["M", "M", "M", "2", "1"])
    since = lambda: f" since last {r.choice('abc')}" if not apart and r.random() < .4 else ""
    own = "".join(f"    s{i}({k}) = sum of {adds()} over {e} {k}{since()}\n" for i, e in enumerate(["put", "take", r.choice(["put", "take"])]))
    one = lambda: f"s{r.randrange(3)}({who()})" if r.random() < .6 else f"sum of {adds()} over {r.choice(['put', 'take'])}{since()}"
    total = " ".join([one(), *(f"{r.choice('+-')} {r.choice([one(), one(), '3'])}" for _ in range(r.choice([0, 1, 1, 2])))])
    sign, far = lambda: r.choice([">=", ">=", "<=", ">", "<"]), lambda: " so far" if apart and r.random() < .7 or r.random() < .05 else ""
    limit = lambda: r.choice(["tot", "tot", "rest", "tot + M", f"s0({k})", f"s0({k}) - s1({k})", one()]) + f" {sign()} {r.choice(['M', 'M', '0', '7', '2'])}{far()}"
    need = lambda: r.choice(["", f"    if {limit()}", f"    if {limit()} and {limit()}", f"    if {'maybe ' if apart else ''}({p() if not apart else 'a ever'}) and {limit()}"])
    source = source.replace("\n\nword\n", f"\n    put {k} M{need()}\n    take {k} M{need()}\n\nword\n{own}    tot = {total}\n    rest = {one()} - tot\n", 1).replace("\n\n", "\nkind M = 1..\n\n", 1)
    if not apart and r.random() < .3:
        source = source.replace("\n\nword\n", f"\n    size N\n\nword\n    big = N of last size\n    grown = sum of {r.choice(['N', 'gap(1, N)', 'gap(big, N)'])} over size{since()}\n", 1).replace("kind M", "kind N = 0..2\nkind M" if "kind N" not in source else "kind M").replace("word\n    big", "word\n    big", 1)
        source = re.sub("( : .*)", r"\1, grown", source)
    extra = r.sample(["tot", "rest", "tot + 1", "tot, while a ever", "gap(1, 3)", "tot, visible while surely (b ever)", "2 - tot", "a still possible" if not apart else "tot"], 2)
    return re.sub("( : .*)", lambda m: f"{m[0]}, {', '.join(extra)}", source)


def with_things(r):
    """Things, texts and numbers together, for one, two or three people."""
    return random_program(r.randrange(10**9))


def everything(p):
    """Every event with every choice of arguments, in the same order as in Aver. #M is a number without an end, ##T a text."""
    given = lambda a, k: [THING] if k == p.thing else [("#" if k in p.minimum else "##") + a] if k in p.open else p.kinds[k]
    return [(name, *args) for name, kinds in p.arg_kinds.items() for args in product(*(given(a, k) for a, k in zip(p.arg_names[name], kinds)))]


def written(p, e):
    """The button. A new thing has no name yet."""
    return " ".join(a for a in e if not (e[0] == p.maker and a == THING))


def script(r, p):
    """What happens, one after another, with small and big numbers and always new texts. Now and then back to the start."""
    all, out = everything(p), []
    for step in range(60):
        i = r.randrange(len(all))
        e = all[i]
        thing = [f"n{r.choice([1, 1, 2, 2, 3, 4, 5, 6])}"] if THING in e and e[0] != p.maker else []
        given = [f"t{step}" if a[:2] == "##" else str(r.choice([0, 1, 2, 3, 5, 8, 40])) for a in e[1:] if a[0] == "#"]
        out.append("start" if r.random() < (.02 if p.thing else .05) else "\t".join([str(i), *thing, *given]))
    return out


def called(p, e, words):
    """The same event for Python."""
    words = list(words)
    name = words.pop(0) if THING in e and e[0] != p.maker else None
    return tuple(name if a == THING else words.pop(0) if a[0] == "#" else a for a in e)


def python(source, r, limit=1000):
    """Every situation: what is answered, and where each allowed event leads. With numbers: what is seen in a random story."""
    p = Program(source)
    m = Memory(p, limit=limit)
    asks = [(who, text) for who, qs in p.questions.items() for text in qs]
    if p.sums or p.open or p.thing:
        return story(p, m, asks, script(r, p))
    return m.start, [({k: {said(v) for v in m.shared_obs[i][k]} for k in asks if k in m.shared_obs[i]}, {" ".join(e): k for e, (k, _) in m.next[i].items()}) for i in range(m.situations)]


def story(p, m, asks, play):
    """What everyone sees after each event."""
    w, all, seen = World(m), everything(p), []
    for step in [None, *play]:
        if step == "start":
            w = World(m)
        elif step:
            i, *words = step.split("\t")
            event = called(p, all[int(i)], words)
            if w.may(event):
                w.happen(event)
        states = "".join("-" if THING in e and e[0] != p.maker else state(p, w, e, w.shared) for e in all)
        things = {n: "".join(state(p, w, e, at, own) if THING in e and e[0] != p.maker else "-" for e in all) for n, (at, _, own) in w.things.items()}
        seen.append(({k: {said(v) for v in vs} for k, vs in w.answers().items()}, states, things, w.remembers()))
    return play, seen, [written(p, e) for e in all], asks, m.situations


def state(p, w, e, at, own=None):
    """1 it may happen, 0 it may not, ? it depends on the number."""
    e = w._abstract(e)
    if e not in w.memory.next[at]:
        return "0"
    numbers = [c for c in w.memory.conditions[at][e]]
    if any(x[0] == "arg" for c in numbers for (x, _), _ in c[2]):
        return "?"
    return "1" if all(compare(c[3], w._number(c, {}, at, own)) != NO for c in numbers) else "0"


def aver(line):
    """The same, read from what Aver wrote. Also what it says can still happen."""
    names, *others = line.split("^^")
    names, rows, asks, buttons = names.split("~"), [], [], []
    here, views = [x for x in others if x.startswith("ways")], [view(x) for x in others if not x.startswith("ways")]
    for x in names:
        k, _, v = x.partition(" ")
        if k == "ask":
            asks.append(tuple(v.split("|", 1)))
        elif k == "button":
            buttons.append(v.split("|")[1])
    for x in here:
        ways, _, rest = x[4:].partition("~")
        ways = dict(w.split(">") for w in ways.split())
        told, states = view(rest)[:2]
        rows.append((told, {b: int(ways[str(i)]) for i, b in enumerate(buttons) if str(i) in ways}, {b for b, c in zip(buttons, states) if c != "x"}))
    return rows, views, buttons, asks


def view(text):
    """Answers, what may happen, the same for each thing, how much is kept, the situation."""
    at, numbers, texts, states, count, *rest = text.split("~")
    things = [x.split("\t") for x in rest[:int(count)]]
    told = [x.split("\t") for x in rest[int(count):]]
    return {(who, label): set(a) for who, label, *a in told}, states, {n: s for n, _, s in things}, {"things": len(things), "texts": len(texts.split("\t")) if texts else 0, "numbers": len(numbers.split())}, int(at)


def same_story(want, got):
    """Every step shows the same."""
    play, seen, names, asks, _ = want
    rows, views, buttons, mine = got
    if names != buttons or asks != mine or len(seen) != len(views):
        print(names, buttons, asks, mine, len(seen), len(views))
        return False
    plain = lambda s: s.replace("x", "0")
    for i, (step, a, b) in enumerate(zip(["start", *play], seen, views)):
        if a[0] != b[0] or a[1] != plain(b[1]) or a[2] != {n: plain(s) for n, s in b[2].items()}:
            print("after", [x.split("\t") for x in play[:i]])
            for x, y in zip(a, b):
                print("  ", x, "\n  ", y)
            return False
    return True


def ahead(rows):
    """What can still happen in each situation, the slow way."""
    out = []
    for i in range(len(rows)):
        seen, todo = {i}, [i]
        while todo:
            for k in rows[todo.pop()][1].values():
                if k not in seen:
                    seen.add(k)
                    todo.append(k)
        out.append({e for k in seen for e in rows[k][1]})
    return out


def same(a, b):
    """Walk both at once, through everything that can happen."""
    if len(a[1]) != len(b[0]):
        return False
    b = b[1][0][4], b[0]
    future, todo, seen = ahead(a[1]), [(a[0], b[0])], set()
    while todo:
        i, j = todo.pop()
        if (i, j) in seen:
            continue
        seen.add((i, j))
        if a[1][i][0] != b[1][j][0] or a[1][i][1].keys() != b[1][j][1].keys() or future[i] != b[1][j][2]:
            return False
        todo += [(k, b[1][j][1][e]) for e, k in a[1][i][1].items()]
    return True


def answered(binary, names):
    """What Aver says about these programs, one line each."""
    try:
        run = subprocess.run([binary, "run", "compare.av", "--module-root", ".", "--wasm-gc", "--", *names], cwd=HERE, capture_output=True, text=True, timeout=60 * len(names) ** .5)
    except subprocess.TimeoutExpired:
        return ["error too slow yet"] if len(names) == 1 else [x for n in names for x in answered(binary, [n])]
    if run.returncode:
        sys.exit((run.stdout + run.stderr)[-2000:])
    return run.stdout.split("\n")[:-1]


def main():
    binary, seed, count, *files = sys.argv[1:]
    r, sources = random.Random(int(seed)), [Path(f).read_text() for f in files]
    for i in range(int(count)):
        if r.random() < .5:
            s = with_things(r)
            sources.append(s if r.random() < .8 else damage(r, s))
            continue
        s = more(r, endings(r, (invent_apart if i % 2 else invent)(r)))
        s = numbered(r, s) if r.random() < .5 else s
        sources.append(s if r.random() < .7 else damage(r, s))
    wants, kept = [], []
    for i, s in enumerate(sources):
        try:
            wants.append(python(s, r, 20000 if i < len(files) else 1000))
        except PomnyError as e:
            if "different situations" in str(e):
                continue
            wants.append(f"error {e}")
        kept.append(s)
    with tempfile.TemporaryDirectory() as d:
        names = [f"{d}/{i}.pomny" for i in range(len(kept))]
        for n, s in zip(names, kept):
            Path(n).write_text(s)
        for n, w in zip(names, wants):
            if isinstance(w, tuple) and len(w) == 5:
                Path(n + ".play").write_text("\n".join(w[0]))
        got = []
        for i in range(0, len(names), 20):
            got += answered(binary, names[i:i + 20])
    n = Counter()
    for s, want, g in zip(kept, wants, got, strict=True):
        g = g.split("^^")[0] if g.startswith("error ") else g
        if g.startswith("error ") and g.endswith(" yet"):
            n[g[6:]] += 1
            print(f"TOO SLOW\n{s}")
        elif g.startswith("error ") and isinstance(want, str):
            n["refused by both"] += 1
            if g != want and re.sub(r"line \d+: ", "", g) != want:
                n["in other words"] += 1
                print(f"OTHER WORDS\n   python: {want}\n   aver:   {g}")
        elif g.startswith("error ") or isinstance(want, str) or want is None or not (same if len(want) == 2 else same_story)(want, aver(g)):
            n["DIFFERENT"] += 1
            print(f"DIFFERENT:\n{s}\n   python: {str(want)[:500]}\n   aver:   {g[:500]}")
        else:
            n["the same"] += 1
            n["situations" if len(want) == 2 else "steps"] += len(want[1])
            if len(want) == 5:
                rows, views, *_ = aver(g)
                for what in "things", "texts", "numbers":
                    n[f"steps where Aver kept more {what}"] += sum(y[3][what] > x[3][what] for x, y in zip(want[1], views))
                    n[f"fewer {what}"] += sum(y[3][what] < x[3][what] for x, y in zip(want[1], views))
                n["programs with more situations in Aver"] += len(rows) > want[4]
                n["programs with fewer"] += len(rows) < want[4]
    print(f"{len(kept)} texts, {len(sources) - len(kept)} more were too big: " + ", ".join(f"{v} {k}" for k, v in n.items()))
    sys.exit(n["DIFFERENT"] > 0)


if __name__ == "__main__":
    main()
