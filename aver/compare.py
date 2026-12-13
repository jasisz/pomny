"""Aver and the Python engine, side by side, from the text to the last situation.

Both get the same files: the examples given, then random programs, many of them with a typing mistake in them.
Either both refuse, or every situation has the same answers, allows the same events and leads to the same places.

python3 aver/compare.py AVER SEED RANDOM_PROGRAMS [FILE...]
"""
import random
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from pomny.derive import Memory  # noqa: E402
from pomny.syntax import PomnyError, Program  # noqa: E402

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



def python(source):
    """Every situation: what is answered, and where each allowed event leads."""
    p = Program(source)
    m = Memory(p, limit=300)
    asks = [(who, text) for who, qs in p.questions.items() for text in qs]
    if p.thing or p.sums or p.open:
        return None
    return m.start, [({k: {str(v) for v in m.shared_obs[i][k]} for k in asks if k in m.shared_obs[i]}, {" ".join(e): k for e, (k, _) in m.next[i].items()}) for i in range(m.situations)]


def aver(line):
    """The same, read from what Aver wrote. Also what it says can still happen."""
    asks, buttons, rows, start = [], [], [], 0
    for x in line.split("~"):
        k, _, v = x.partition(" ")
        if k == "ask":
            who, text, answers = v.split("|")
            asks.append((who, text, answers.split(",") if answers else []))
        elif k == "button":
            buttons.append(v.split("|")[1])
        elif k == "start":
            start = int(v)
        elif k == "situation":
            bits, future, *ways = v.split()
            at, told = 0, {}
            for who, text, answers in asks:
                if answers:
                    told[who, text] = {a for j, a in enumerate(answers) if bits[at + 2 * j + 1] == "1"}
                else:
                    told[who, text] = {a for a, yes in (("yes", bits[at + 1] == "1"), ("no", bits[at] == "0")) if yes}
                at += 2 * max(1, len(answers))
            ways = dict(w.split(">") for w in ways)
            rows.append((told, {b: int(ways[str(i)]) for i, b in enumerate(buttons) if bits[at + i] == "1"}, {b for i, b in enumerate(buttons) if future[i] == "1"}))
    return start, rows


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
    if len(a[1]) != len(b[1]):
        return False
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


def main():
    binary, seed, count, *files = sys.argv[1:]
    r, sources = random.Random(int(seed)), [Path(f).read_text() for f in files]
    for i in range(int(count)):
        s = more(r, endings(r, (invent_apart if i % 2 else invent)(r)))
        sources.append(s if r.random() < .7 else damage(r, s))
    wants, kept = [], []
    for s in sources:
        try:
            wants.append(python(s))
        except PomnyError as e:
            if "different situations" in str(e):
                continue
            wants.append(f"error {e}")
        kept.append(s)
    with tempfile.TemporaryDirectory() as d:
        names = [f"{d}/{i}.pomny" for i in range(len(kept))]
        for n, s in zip(names, kept):
            Path(n).write_text(s)
        got = []
        for i in range(0, len(names), 100):
            run = subprocess.run([binary, "run", "compare.av", "--module-root", ".", "--", *names[i:i + 100]], cwd=HERE, capture_output=True, text=True, timeout=600)
            got += run.stdout.split("\n")[:-1]
            if run.returncode:
                sys.exit((run.stdout + run.stderr)[-2000:])
    n = Counter()
    for s, want, g in zip(kept, wants, got, strict=True):
        if g.startswith("error ") and g.endswith(" yet"):
            n["not in Aver yet"] += 1
        elif g.startswith("error ") and isinstance(want, str):
            n["refused by both"] += 1
            if g != want:
                n["in other words"] += 1
                print(f"OTHER WORDS\n   python: {want}\n   aver:   {g}")
        elif g.startswith("error ") or isinstance(want, str) or want is None or not same(want, aver(g)):
            n["DIFFERENT"] += 1
            print(f"DIFFERENT:\n{s}\n   python: {want}\n   aver:   {g}")
        else:
            n["the same"] += 1
            n["situations"] += len(want[1])
    print(f"{len(kept)} texts, {len(sources) - len(kept)} more were too big: " + ", ".join(f"{v} {k}" for k, v in n.items()))
    sys.exit(n["DIFFERENT"] > 0)


if __name__ == "__main__":
    main()
