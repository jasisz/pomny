"""The two readers, side by side: the same text has to become the same program, or be refused by both.

python3 aver/reads.py AVER SEED RANDOM_PROGRAMS [FILE...]
"""
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import tree
from compare import invent, invent_apart
from pomny.syntax import PomnyError

HERE = Path(__file__).resolve().parent
SNIPPETS = ["ever", "since", "last", "(", ")", "-", "is", "not", "or", ",", ":", "=", "U", "Ola", "meet", "a", "surely", "  ", "word", "ask", "x", "until meet", "v", "ending", "kind"]
ENDINGS = '''
ending
    W-un = not W
    E-done = E ever
    E(U)-by = E U since last meet
    W-for(U)-again = W-for(U) or meet ever
'''


def shown(source):
    """What Python makes of it: the program, the events with whoever does them, the questions."""
    p = tree.load(source)
    doer = lambda e: p.people[p.who(e)] if p.apart and e[0] != p.sync else ""
    return tree.program(p), "|".join(f"{' '.join(e)}/{doer(e)}" for e in p.events), "|".join(f"{who}/{text}" for who, text, _ in tree.questions(p))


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


def main():
    aver, seed, count, *files = sys.argv[1:]
    r = random.Random(int(seed))
    sources = [Path(f).read_text() for f in files]
    for i in range(int(count)):
        s = endings(r, (invent_apart if i % 2 else invent)(r))
        sources.append(s if r.random() < .4 else damage(r, s))
    with tempfile.TemporaryDirectory() as d:
        names = []
        for i, s in enumerate(sources):
            names.append(f"{d}/{i}.pomny")
            Path(names[-1]).write_text(s)
        got = []
        for i in range(0, len(names), 200):
            run = subprocess.run([aver, "run", "reads.av", "--module-root", ".", "--", *names[i:i + 200]], cwd=HERE, capture_output=True, text=True, timeout=300)
            got += run.stdout.split("\n")[:-1]
            if run.returncode:
                sys.exit((run.stdout + run.stderr)[-2000:])
    ran = refused = other = bad = 0
    for s, g in zip(sources, got, strict=True):
        try:
            want = shown(s)
        except PomnyError as e:
            want = f"REFUSED {e}"
        if isinstance(want, str):
            refused += 1
            same = g.startswith("REFUSED ")
            if same and g != want and " yet" not in g + want:
                other += 1
                print(f"OTHER WORDS\n   python: {want}\n   aver:   {g}")
        else:
            ran += 1
            text, buttons, asks, *_ = g.split("~") + ["", ""]
            same = (text, "|".join(b.rsplit("/", 1)[0] for b in buttons.split("|")), asks) == want
        if not same:
            bad += 1
            print(f"DIFFERENT:\n{s}\n   python: {want}\n   aver:   {g}")
    print(f"{len(sources)} texts: {ran} became a program, {refused} refused ({other} in other words), {bad} differ")
    sys.exit(bad > 0)


if __name__ == "__main__":
    main()
