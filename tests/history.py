"""The slow, obvious way to run a program: keep every event and try every possible order.

Only the reader is shared with the real engine. Everything about meaning is written here a second time, on purpose.
"""
from pomny.syntax import HIDDEN, NO, NONE, YES, Mark


def fits(event, pattern, thing):
    return event[0] == pattern[0] and all(event[1 + i] == (thing if v == "@" else v) for i, v in pattern[1])


def parts(x, inside=False):
    """Registers that belong to x itself: not those under surely/maybe, number of, or sum of."""
    if isinstance(x, tuple) and x:
        if x[0] in ("last", "since"):
            yield x
        elif x[0] not in ("mode", "count", "sum"):
            for y in x:
                yield from parts(y)


def merged(queues):
    """All ways to shuffle the queues together."""
    queues = [q for q in queues if q]
    if not queues:
        yield ()
    for i, q in enumerate(queues):
        for rest in merged(queues[:i] + [q[1:]] + queues[i + 1:]):
            yield (q[0],) + rest


class History:
    def __init__(self, program):
        self.p, self.events = program, []

    def who(self, e):
        p = self.p
        return None if not p.apart or e[0] == p.sync else e[1 + p.arg_names[e[0]].index(p.apart)]

    def made(self):
        return [e[1 + self.p.arg_kinds[e[0]].index(self.p.thing)] for e in self.events if e[0] == self.p.maker]

    def add(self, e):
        self.events.append(e)

    def orders(self, me, keep, events):
        """Every order of the kept events that `me` has to reckon with."""
        if not self.p.apart:
            return {tuple(e for e in events if keep(e))}
        people = self.p.kinds[self.p.apart]
        done, seg = {()}, {u: () for u in people}
        for e in events:
            if e[0] == self.p.sync:
                tail = (e,) if keep(e) else ()
                ways = set(merged(list(seg.values())))
                done = {a + b + tail for a in done for b in ways}
                seg = {u: () for u in people}
            elif keep(e):
                seg[self.who(e)] += (e,)
        return {a + seg.get(me, ()) for a in done}

    def seen(self, me, events):
        """Positions of the events `me` knows about."""
        if not self.p.apart:
            return range(len(events))
        last = max((i for i, e in enumerate(events) if e[0] == self.p.sync), default=-1)
        return [i for i, e in enumerate(events) if i <= last or self.who(e) == me]

    def possible(self, x, me, thing=None, args=None, events=None):
        events = self.events if events is None else events
        pats = [(q[0], q[1]) for r in parts(x) for q in (r[1] + (r[2] if r[0] == "since" else ()))]
        return {self.value(x, o, me, thing, args, events) for o in self.orders(me, lambda e: any(fits(e, q, thing) for q in pats), events)}

    def value(self, x, order, me, thing, args, events):
        go = lambda y: self.value(y, order, me, thing, args, events)
        k = x[0]
        if k == "const":
            return x[1]
        if k == "arg":
            return args[x[1]]
        if k == "last":
            for e in reversed(order):
                for name, binds, i in x[1]:
                    if fits(e, (name, binds), thing):
                        return e[1 + i]
            return NONE
        if k == "since":
            for e in reversed(order):
                if any(fits(e, q, thing) for q in x[1]):
                    return YES
                if any(fits(e, q, thing) for q in x[2]):
                    return NO
            return NO
        if k == "still":
            return YES if self.ahead(x[1], self.far) else NO
        if k == "mode":
            vs = self.possible(x[2], me, thing, args, events)
            if x[1] == "surely":
                return YES if vs == {YES} else NO
            return YES if YES in vs or HIDDEN in vs else NO
        if k == "count":
            return sum(self.possible(x[1], me, t, args, events) == {YES} for t in self.made())
        if k == "sum":
            total = 0
            for i in self.seen(me, events):
                e = events[i]
                if any(fits(e, q, thing) for q in x[3]):
                    total = 0
                if fits(e, x[2], thing):
                    p = self.p
                    kinds = p.arg_kinds[e[0]]
                    plain = (e[0],) + tuple("@" if q == p.thing else "#" if q in p.open else a for q, a in zip(kinds, e[1:]))
                    its = e[1 + kinds.index(p.thing)] if p.thing in kinds else None
                    v, = self.possible(p.weights[x, plain], self.who(e) or me, its, dict(zip(p.arg_names[e[0]], e[1:])), events[:i])
                    total += int(v)
            return total
        if k == "highest":
            score = {name: int(v) for name, y in x[1] if (v := go(y)) != NONE}
            top = [n for n in score if score[n] == max(score.values())]
            return NONE if not top else top[0] if len(top) == 1 else "tie"
        if k == "if":
            return go(x[1]) if go(x[2]) == YES else NONE
        if k == "visible":
            return go(x[1]) if go(x[2]) == YES else HIDDEN
        if k == "not":
            return {YES: NO, HIDDEN: HIDDEN}.get(go(x[1]), YES)
        if k == "is":
            a = go(x[1])
            return HIDDEN if a == HIDDEN else YES if a == (thing if x[2] == "@" else x[2]) else NO
        a, b = (go(x[2]), go(x[3])) if k == "cmp" else (go(x[1]), go(x[2]))
        if k == "and":
            return YES if a == b == YES else NO if {a, b} - {YES, HIDDEN} else HIDDEN
        if k == "or":
            return YES if YES in (a, b) else HIDDEN if HIDDEN in (a, b) else NO
        if HIDDEN in (a, b):
            return HIDDEN
        if NONE in (a, b):
            return NONE
        a, b = int(a), int(b)
        if k == "cmp":
            return YES if {">=": a >= b, "<=": a <= b, ">": a > b, "<": a < b}[x[1]] else NO
        return str({"plus": a + b, "minus": a - b, "gap": abs(a - b)}[k])

    far = 3                                   # how many events to try before saying that something can't happen any more

    def ahead(self, patterns, steps):
        """Try out every order of the next events, one by one."""
        can = [e for e in self.p.events if self.may(e)]
        if any(fits(e, q, None) for e in can for q in patterns):
            return True
        for e in can if steps else ():
            self.events.append(e)
            found = self.ahead(patterns, steps - 1)
            self.events.pop()
            if found:
                return True
        return False

    def may(self, e):
        p = self.p
        kinds = p.arg_kinds.get(e[0])
        if kinds is None or len(kinds) != len(e) - 1:
            return False
        for k, a in zip(kinds, e[1:]):
            if k in p.minimum and (not a or set(a) - set("0123456789") or int(a) < p.minimum[k]):
                return False
            if k != p.thing and k not in p.open and a not in p.kinds[k]:
                return False
        plain = (e[0],) + tuple("@" if k == p.thing else "#" if k in p.open else a for k, a in zip(kinds, e[1:]))
        thing = e[1 + kinds.index(p.thing)] if p.thing in kinds else None
        if e[0] != p.maker and thing is not None and thing not in self.made():
            return False
        me = self.who(e) or p.people[0]
        args = dict(zip(p.arg_names[e[0]], e[1:]))
        return all(self.possible(c, me, thing, args) == {YES} for c in [p.guards[plain], *p.number_guards[plain]])

    def answers(self):
        out = {}
        for person, questions in self.p.questions.items():
            for label, x in questions.items():
                for t in self.made() if "@" in label else [None]:
                    gone = self.p.closes.get((person, label))
                    if not gone or self.possible(gone, person, t) != {YES}:
                        out[person, label.replace("@", t or "")] = tuple(sorted((v if isinstance(v, Mark) else str(v) for v in self.possible(x, person, t)), key=lambda v: (str(v), repr(v))))
        return out
