"""Aver and the Python engine, side by side, on random events.  python3 aver/compare.py AVER SEED FILE..."""
import random
import subprocess
import sys
import tempfile
from pathlib import Path

import tree
from pomny.derive import Memory
from pomny.runtime import World

aver, seed, *files = sys.argv[1:]
here, r, bad, seen = Path(__file__).resolve().parent, random.Random(int(seed)), 0, 0
for f in files:
    p = tree.load(Path(f).read_text())
    events = [r.randrange(len(p.events)) for _ in range(400)]
    with tempfile.TemporaryDirectory() as d:
        for n in ("forget.av", "play.av"):
            (Path(d) / n).write_text((here / n).read_text())
        (Path(d) / "tree.av").write_text(tree.module(p, events))
        run = subprocess.run([aver, "run", "tree.av", "--module-root", "."], cwd=d, capture_output=True, text=True, timeout=60)
    got = run.stdout.split("\n")[:-1]
    assert run.returncode == 0 and len(got) == len(events), (run.stdout + run.stderr)[-2000:]
    w, yes = World(Memory(p)), 0
    for e, line in zip(events, got):
        ok = w.may(p.events[e])
        if ok:
            w.happen(p.events[e])
            yes += 1
        a = w.answers()
        want = f"{int(ok)} " + "".join(str(int(a.get((who, text)) == ("yes",))) for who, text, _ in tree.questions(p))
        seen += len(want) - 1
        bad += want != line
    print(f"{Path(f).name}: {len(events)} events, {yes} allowed, {len(tree.questions(p))} questions")
print(f"{seen} results compared, {bad} steps differ")
sys.exit(bad > 0)
