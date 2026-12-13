"""python3 -m pomny demo letter  |  python3 -m pomny run program.pomny [--events history.txt]"""
import argparse
import pathlib
import sys

from . import Memory, PomnyError, Program, World
from .runtime import quiet

EXAMPLES = pathlib.Path(__file__).resolve().parent.parent / "examples"


def changes(before, now):
    """Only what is new to somebody, one line per person."""
    people = {}
    for key in list(now) + [k for k in before if k not in now]:
        old, new = before.get(key, ("no",)), now.get(key)
        if new == old or (new is None or quiet(new)) and quiet(old):
            continue
        what = "gone" if new is None or quiet(new) and new != ("no",) else " or ".join(new)
        people.setdefault(key[0], []).append(f"{key[1]} = {what}" if what != "gone" else f"{key[1]} is gone")
    return [f"    {who}: " + ", ".join(a) for who, a in people.items()]


def play(world, lines, live=False):
    known = world.answers()
    for line in lines:
        line = line.split("--")[0].strip()
        if not line:
            continue
        try:
            name = world.happen(line)
            now = world.answers()
            out, known = changes(known, now), now
        except PomnyError as e:
            name, out = None, [f"    {e}"]
        if live:
            out = [f"    this is {name}"] * bool(name) + out
        else:
            print("> " + line + (f"   (this is {name})" if name else ""))
        if out:
            print("\n".join(out))
    kept = [f"{n} {what if n != 1 else what[:-1]}" for what, n in world.remembers().items() if n]
    memory = world.memory
    if world.shared != memory.start:
        kept.insert(0, f"which of {memory.made.count(False)} situations it is in")
    print(f"\nstill remembered: {', '.join(kept) or 'nothing'}")


def main():
    parser = argparse.ArgumentParser(prog="pomny", description="Say what can happen and what may be asked. Memory follows.")
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo", help="run a ready example")
    demo.add_argument("name", nargs="?", help="example name; leave out to list them")
    run = sub.add_parser("run", help="run a program on events from a file or typed by you")
    run.add_argument("program")
    run.add_argument("--events", help="file with one event per line")
    check = sub.add_parser("check", help="only check a program")
    check.add_argument("program")
    a = parser.parse_args()
    if a.command == "demo":
        names = sorted(f.stem for f in EXAMPLES.glob("*.events"))
        if a.name not in names:
            sys.exit("examples: " + ", ".join(names))
        a.program, a.events = EXAMPLES / f"{a.name}.pomny", EXAMPLES / f"{a.name}.events"
    try:
        text = pathlib.Path(a.program).read_text(encoding="utf-8")
        if a.command == "demo":
            print(text.rstrip() + "\n\n" + "-" * 60)
        memory = Memory(Program(text))
        if a.command == "check":
            return print(f"ok: {memory.situations} situations worth telling apart (out of {memory.explored})")
        if a.events:
            play(World(memory), pathlib.Path(a.events).read_text(encoding="utf-8").splitlines())
        else:
            play(World(memory), sys.stdin, live=sys.stdin.isatty())
    except PomnyError as e:
        sys.exit(f"{a.program}: {e}")
    except OSError as e:
        sys.exit(f"{e.filename}: {e.strerror}")


if __name__ == "__main__":
    main()
