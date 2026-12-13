"""How many situations are left: Aver's search against the Python engine.  python3 aver/compare_small.py AVER SEED COUNT"""
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import tree
from pomny.derive import Memory

aver, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
here, r, cases, want = Path(__file__).resolve().parent, random.Random(seed), [], []
PATTERNS = ["a", "b", "c", "d", "a or c", "b or d"]


def phrase(depth):
    if depth == 0 or r.random() < .15:
        k = r.random()
        return f"({r.choice(PATTERNS)} ever)" if k < .2 else f"v is {r.choice('pq')}" if k < .4 else f"({r.choice(PATTERNS)} since last {r.choice(PATTERNS)})"
    k = r.choice(["and", "or", "not"])
    return f"(not {phrase(depth - 1)})" if k == "not" else f"({phrase(depth - 1)} {k} {phrase(depth - 1)})"


for i in range(count):
    p = tree.load(f"kind X = p, q\n\nhappen\n    a\n    b\n    c\n    d X\n\nword\n    v = X of last d\n    w = {phrase(r.choice([1, 2, 2, 3]))}\n\nask\n    anyone : w\n")
    want.append(len(Memory(p).next))
    cases.append(f'    say(Find.derive({tree.word(p, tree.questions(p)[0][2])}, {list(range(len(p.events)))}))')
source = '''module Small
    intent = "Written by compare_small.py."
    exposes [main]
    depends [Forget, Find]
    effects [Console.print]

fn say(found: Result<Find.Small, String>) -> Unit
    ? "How many situations."
    ! [Console.print]
    match found
        Result.Ok(small) -> Console.print("{List.len(small.rows)}")
        Result.Err(why) -> Console.print(why)

fn main() -> Unit
    ? "All of them."
    ! [Console.print]
''' + "\n".join(cases) + "\n"
with tempfile.TemporaryDirectory() as d:
    for n in ("forget.av", "glue.av", "find.av"):
        shutil.copy(here / n, d)
    (Path(d) / "small.av").write_text(source)
    run = subprocess.run([aver, "run", "small.av", "--module-root", "."], cwd=d, capture_output=True, text=True, timeout=90)
got = run.stdout.split("\n")[:-1]
if run.returncode or len(got) != count:
    sys.exit((run.stdout + run.stderr)[-1500:])
bad = [(a, b) for a, b in zip(got, want) if a != str(b)]
print(f"{count} questions, up to {max(want)} situations, {len(bad)} differ {bad[:8]}")
sys.exit(bool(bad))
