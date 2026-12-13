"""What an expression is worth in one possible past, and how several possible pasts are settled.

Numbers stay symbolic, ("linear", constant, ((what, factor), ...)), because memory is derived before any number is known.
"""
from .syntax import HIDDEN, NO, NONE, YES


def linear(v):
    return v if isinstance(v, tuple) else ("linear", int(v), ())


def add(a, b, sign=1):
    a, b = linear(a), linear(b)
    terms = dict(a[2])
    for k, n in b[2]:
        terms[k] = terms.get(k, 0) + sign * n
    return ("linear", a[1] + sign * b[1], tuple(sorted(((k, n) for k, n in terms.items() if n), key=repr)))


def compare(op, n):
    return YES if {">=": n >= 0, "<=": n <= 0, ">": n > 0, "<": n < 0}[op] else NO


def value(x, look, settled, number):
    """look(register) -> its value here; settled(mode, x) -> yes/no; number(x) -> symbolic number."""
    k = x[0]
    go = lambda y: value(y, look, settled, number)
    if k == "const":
        return x[1]
    if k in ("last", "since"):
        return look(x)
    if k in ("count", "sum", "arg"):
        return number(x)
    if k == "mode":
        return settled(x[1], x[2])
    if k == "highest":
        scores = [(int(v), name) for name, y in x[1] if (v := go(y)) != NONE]
        best = [name for v, name in scores if v == max(scores)[0]]
        return NONE if not best else best[0] if len(best) == 1 else "tie"
    if k in ("if", "visible"):
        return go(x[1]) if go(x[2]) == YES else NONE if k == "if" else HIDDEN
    if k in ("and", "or"):
        both = {go(x[1]), go(x[2])}
        if k == "and":
            return YES if both == {YES} else HIDDEN if both <= {YES, HIDDEN} else NO
        return YES if YES in both else HIDDEN if HIDDEN in both else NO
    if k == "cmp":
        a, b = go(x[2]), go(x[3])
    else:
        a, b = go(x[1]), go(x[2]) if k in ("plus", "minus", "gap") else None
    if HIDDEN in (a, b):
        return HIDDEN
    if k == "not":
        return NO if a == YES else YES
    if k == "is":
        return YES if a == x[2] else NO
    if NONE in (a, b):
        return NONE
    if k == "gap":
        return str(abs(int(a) - int(b)))
    if k == "cmp":
        d = add(a, b, -1)
        return ("compare", d[1], d[2], x[1]) if d[2] else compare(x[1], d[1])
    return add(a, b, 1 if k == "plus" else -1)


def settle(mode, values):
    if mode == "maybe":
        return YES if values & {YES, HIDDEN} else NO
    return YES if values == {YES} else NO


def interleave(start, tails):
    """Every vector you can end with when each person's writes keep their order and nothing else is known."""
    done, todo, seen = set(), [(v, (0,) * len(tails)) for v in start], set()
    while todo:
        item = todo.pop()
        if item in seen:
            continue
        seen.add(item)
        v, at = item
        moved = False
        for d, t in enumerate(tails):
            if at[d] < len(t):
                moved = True
                todo.append((write(v, t[at[d]]), at[:d] + (at[d] + 1,) + at[d + 1:]))
        if not moved:
            done.add(v)
    return frozenset(done)


def write(vector, changes):
    v = list(vector)
    for i, x in changes:
        v[i] = x
    return tuple(v)


def after(tail, changes):
    """One person's writes since the last meeting, keeping only the latest write to each place."""
    if not changes:
        return tail
    new = {i for i, _ in changes}
    kept = (tuple((i, x) for i, x in w if i not in new) for w in tail)
    return tuple(w for w in kept if w) + (tuple(changes),)


