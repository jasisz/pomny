"""python3 -m pomny demo letter  |  run program.pomny [--events history.txt]  |  situations program.pomny"""
import argparse
import pathlib
import sys
from collections import deque

from . import Memory, PomnyError, Program, World
from .runtime import quiet
from .syntax import NO, OPEN, THING, Mark

EXAMPLES = pathlib.Path(__file__).resolve().parent.parent / "examples"


def said(v):
    """Somebody's own 'no' or 'none' is in quotes, so it can't be taken for an answer of the language."""
    return f'"{v}"' if isinstance(v, str) and v in [str(m) for m in Mark] else str(v)


def changes(before, now):
    """Only what is new to somebody, one line per person."""
    people = {}
    for key in list(now) + [k for k in before if k not in now]:
        old, new = before.get(key, (NO,)), now.get(key)
        if new == old or (new is None or quiet(new)) and quiet(old):
            continue
        what = "gone" if new is None or quiet(new) and new != (NO,) else " or ".join(map(said, new))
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
        ways, _ = shared_situations(memory)
        last = all(k == world.shared for e, (k, _) in memory.next[world.shared].items() if not memory.program.about_thing(e))
        kept.insert(0, f"situation {list(ways).index(world.shared) + 1} of {len(ways)}" + (", which is final" if last else ""))
    print(f"\nstill remembered: {', '.join(kept) or 'nothing, it is all as at the start'}")


def shared_situations(memory):
    """{situation: the shortest way to it}, leaving single things aside, and where each event leads."""
    ways, todo, leads = {memory.start: ()}, deque([memory.start]), {}
    while todo:
        i = todo.popleft()
        leads[i] = [(e, k) for e, (k, _) in memory.next[i].items() if not memory.program.about_thing(e)]
        for e, k in leads[i]:
            if k not in ways:
                ways[k] = ways[i] + (e,)
                todo.append(k)
    return ways, leads


def situations(memory):
    """Everything that can be told apart: how to get there, what is answered there, what may happen next."""
    p = memory.program

    def event(e):
        return " ".join([e[0]] + [k if a in (OPEN, THING) else a for a, k in zip(e[1:], p.arg_kinds[e[0]])])

    def answer(v):
        return "a number" if isinstance(v, tuple) and v[0] == "linear" else "depends on a number" if isinstance(v, tuple) else "a text" if isinstance(v, str) and v.startswith("#") else said(v)

    def several(answers):
        texts = answers.count("a text")
        return " or ".join(dict.fromkeys(f"one of {texts} texts" if a == "a text" and texts > 1 else a for a in answers))
    ways, leads = shared_situations(memory)
    number = {i: n for n, i in enumerate(ways, 1)}
    for i, n in number.items():
        print(f"{n}. " + (", ".join(map(event, ways[i])) or "at the start"))
        people = {}
        for (who, label), vs in memory.shared_obs[i].items():
            if vs != (NO,) and not quiet(vs):
                people.setdefault(who, []).append(f"{label} = {several([answer(v) for v in vs])}")
        for who, a in people.items():
            print(f"    {who}: {', '.join(a)}")
        stay = [event(e) for e, k in leads[i] if k == i]
        for e, k in leads[i]:
            if k != i:
                print(f"    {event(e)} -> {number[k]}")
        if stay:
            print(f"    stays here: {', '.join(stay)}")
    if p.thing:
        print(f"\nEvery {p.thing} is in one of {sum(memory.made)} situations of its own, not listed here.")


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
    show = sub.add_parser("situations", help="list every situation a program can be in")
    show.add_argument("program", help="a program, or the name of an example")
    a = parser.parse_args()
    if a.command == "situations" and not pathlib.Path(a.program).exists() and (EXAMPLES / f"{a.program}.pomny").exists():
        a.program = EXAMPLES / f"{a.program}.pomny"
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
        if a.command == "situations":
            return situations(memory)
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
