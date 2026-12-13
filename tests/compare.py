"""Random events, two ways of answering, no disagreement allowed."""
import random
import time

from pomny import Memory, PomnyError, Program, World
from pomny.runtime import quiet
from .history import History


def compare(source, seconds=3, seed=0, runs=10**9, length=None, memory=None):
    """Returns (answers checked, permissions checked). Raises AssertionError with the history on a difference."""
    memory = memory or Memory(Program(source))
    p, rng, stop = memory.program, random.Random(seed), time.time() + seconds
    length = length or (8 if len(p.people) > 2 else 11 if p.apart else 25)
    checked = asked = run = 0
    while time.time() < stop and run < runs:
        run += 1
        world, history, names, fresh = World(memory), History(p), [], 0
        for _ in range(length):
            name = rng.choice(list(p.arg_names) + [p.maker] * bool(p.maker))
            args = []
            for k in p.arg_kinds[name]:
                if k == p.thing:
                    args.append(None if name == p.maker else rng.choice(names or ["n1"]))
                elif k in p.minimum:
                    args.append(str(rng.randint(max(0, p.minimum[k] - 1), p.minimum[k] + 4)))
                elif k in p.open:
                    fresh += 1
                    args.append(rng.choice(["none", "hidden", "yes", "no"]) if rng.random() < .2 else f"t{fresh}")
                else:
                    args.append(rng.choice(p.kinds[k]))
            e = (name, *args)
            full = tuple(f"n{len(names) + 1}" if a is None else a for a in e)
            may = history.may(full)
            where = f"\n{source}\nafter {history.events}"
            assert world.may(e) == may, f"may {full}: engine says {not may}{where}"
            asked += 1
            if not may:
                continue
            if made := world.happen(e):
                names.append(made)
            history.add(full)
            real, right = world.answers(), history.answers()
            for key in real.keys() | right.keys():
                if key not in real and quiet(right[key]):
                    continue
                assert real.get(key) == right.get(key), f"{key}: engine {real.get(key)}, history {right.get(key)}{where} {full}"
                checked += 1
    return checked, asked
