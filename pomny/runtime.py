"""Running a program on the derived memory. There is no list of past events here."""
from fractions import Fraction

from .meaning import compare
from .syntax import HIDDEN, NO, NONE, OPEN, THING, PomnyError


class World:
    def __init__(self, memory):
        self.memory, self.program = memory, memory.program
        self.shared, self.texts, self.things = memory.start, {}, {}
        self.gone, self.sums = [], [Fraction(0)] * len(memory.sum_basis[memory.start].rows)
        self.made = 0

    # ---------------------------------------------------------------- events
    def read(self, line):
        """"write Ola hello there" -> ("write", "Ola", None, "hello there")"""
        p = self.program
        name, *args = line.split()
        if name not in p.arg_names:
            raise PomnyError(f"there is no event '{name}'")
        kinds = p.arg_kinds[name]
        if name == p.maker:
            args.insert(kinds.index(p.thing), None)
        if len(args) > len(kinds) and kinds and kinds[-1] in p.open and kinds[-1] not in p.minimum:
            args = args[:len(kinds) - 1] + [" ".join(args[len(kinds) - 1:])]
        return (name, *args)

    def _refusal(self, event):
        """None when the event may happen, otherwise the reason why not."""
        p, name, args = self.program, event[0], event[1:]
        if name not in p.arg_names:
            return f"there is no event '{name}'"
        names, kinds = p.arg_names[name], p.arg_kinds[name]
        if len(args) != len(kinds):
            wanted = " ".join(n for n, k in zip(names, kinds) if not (name == p.maker and k == p.thing))
            return f"'{name}' takes: {wanted}" if wanted else f"'{name}' takes no arguments"
        state, own = self.shared, None
        for a, k in zip(args, kinds):
            if k == p.thing:
                if name == p.maker:
                    if a is not None:
                        return f"the name of a new {k} is given by the program"
                elif a not in self.things:
                    return f"there is no {a}"
                else:
                    state, _, own = self.things[a]
            elif k in p.minimum:
                if not (str(a).isascii() and str(a).isdigit() and int(a) >= p.minimum[k]):
                    return f"{k} must be a whole number, at least {p.minimum[k]}"
            elif k not in p.open and a not in p.kinds[k]:
                return f"'{a}' is not a {k}"
        e = self._abstract(event)
        m = self.memory
        if e not in m.next[state]:
            return self._needs(name, m.blocked[state].get(e, ()))
        args = dict(zip(names, args))
        failed = [why for c, why in zip(m.conditions[state][e], m.whys[state][e]) if compare(c[3], self._number(c, args, state, own)) == NO]
        if failed:
            return self._needs(name, failed)

    def _needs(self, name, failed):
        """The conditions that failed, in the author's words; the whole condition when it was forgotten which one."""
        if None in failed:
            return "not now"
        text = " and ".join(t for t in self.program.need_order[name] if t in failed) or self.program.guard_text[name][1]
        return f"needs {text}" if text else "not now"

    def _abstract(self, event):
        p = self.program
        return (event[0],) + tuple(THING if k == p.thing else OPEN if k in p.open else a for k, a in zip(p.arg_kinds[event[0]], event[1:]))

    def may(self, event):
        return self._refusal(event) is None

    def happen(self, event):
        """Let an event happen. Returns the name of the thing it made, if any."""
        if isinstance(event, str):
            event = self.read(event)
        why = self._refusal(event)
        if why:
            raise PomnyError(f"refused: {why}")
        m, p, e = self.memory, self.program, self._abstract(event)
        about, name = p.about_thing(e), None
        if about and e[0] != p.maker:
            name = event[1 + p.arg_kinds[e[0]].index(p.thing)]
        weights = m.weights[self.things[name][0] if name else self.shared]

        def step(state, texts):
            k, names = m.next[state][e]
            return k, {a: event[1 + int(b[4:])] if b.startswith("#new") else texts[b] for a, b in names.items()}

        def counted(values, split, rows, parts):
            """The same numbers after the event: what they were before, and what the event adds."""
            values = [sum(a * b for a, b in zip(split(m.pull_back(r, e, parts))[1], values)) for r in rows] if split else [Fraction(0)] * len(rows)
            for (s, when), w in weights.items():
                part = (s, 1 + p.who(e) if m.apart and e[0] != p.sync else 0)
                if when == e and part in parts:
                    w = int(event[1 + p.arg_names[e[0]].index(w[1])]) if isinstance(w, tuple) else w
                    values = [a + r[parts.index(part)] * w for a, r in zip(values, rows)]
            return values

        after = self.shared if about else m.next[self.shared][e][0]
        self.sums = counted(self.sums, m.sum_basis[self.shared].split, m.sum_basis[after].rows, m.parts)
        if about:
            if e[0] == p.maker:
                self.made += 1
                name = f"n{self.made}"
                self.things[name] = (self.shared, self.texts, [])
            touched = [name]
        else:
            if after in m.gone:
                at = [dict(zip(m.gone[after], r)) for r in m.gone_basis[after].rows]
                old = m.gone.get(self.shared, [])
                split = m.gone_basis[self.shared].split if old else lambda x: (x, [])
                self.gone = [sum(a * b for a, b in zip(split([g[m.next[x][e][0]] for x in old])[1], self.gone)) for g in at]
            else:
                self.gone = []
            self.shared, self.texts = step(self.shared, self.texts)
            touched = list(self.things)
        for n in touched:
            was, texts, own = self.things[n]
            state, texts = step(was, texts)
            own = counted(own, m.made[was] and m.own_basis[was].split, m.own_basis[state].rows, m.own_parts)
            if state in m.dead:
                del self.things[n]
                rows, i = m.gone_basis[self.shared].rows, m.gone[self.shared].index(state)
                self.gone = [a + r[i] for a, r in zip(self.gone or [Fraction(0)] * len(rows), rows)]
            else:
                self.things[n] = (state, texts, own)
        return name if e[0] == p.maker else None

    # ---------------------------------------------------------------- questions
    def _number(self, y, args=None, state=None, own=None):
        """own: the numbers of the thing this is about, which is in this state."""
        m = self.memory
        n = y[1] + sum(c * int(args[x[1]]) for (x, _), c in y[2] if x[0] == "arg")
        n += sum(c * m.counted[state][k] for k, c in y[2] if k[0][0] == "count" for state, *_ in self.things.values())
        if own:
            n += sum(a * b for a, b in zip(m.own_basis[state].split(m.sum_row(y, m.own_parts))[1], own))
        if self.gone:
            n += sum(a * b for a, b in zip(m.gone_basis[self.shared].split(m.gone_row(y, self.shared))[1], self.gone))
        return int(n + sum(a * b for a, b in zip(m.sum_basis[self.shared].split(m.sum_row(y))[1], self.sums)))

    def answers(self):
        """{(who, question): possible answers}; more than one answer means nobody can know yet."""
        m, out = self.memory, {}

        def plain(v, texts, *own):
            if isinstance(v, tuple):
                n = self._number(v, None, *own)
                return compare(v[3], n) if v[0] == "compare" else str(n)
            return texts[v] if isinstance(v, str) and v.startswith("#") else v
        for k, vs in m.shared_obs[self.shared].items():
            out[k] = in_order({plain(v, self.texts) for v in vs})
        for name, (state, texts, own) in self.things.items():
            for k, vs in m.thing_obs[state].items():
                if not m.silent(k, vs):
                    out[k[0], k[1].replace(THING, name)] = in_order({plain(v, texts, state, own) for v in vs})
        return out

    def remembers(self):
        """How much is kept right now. A number that is 0 need not be kept."""
        return {"things": len(self.things), "texts": len(self.texts) + sum(len(t) for _, t, _ in self.things.values()), "numbers": sum(n != 0 for ns in (self.gone, self.sums, *(own for *_, own in self.things.values())) for n in ns)}

    def same_as(self, other):
        """No question and no permission, now or later, tells these two worlds apart (names of things aside)."""
        key = lambda w: (w.shared, w.texts, sorted((s, sorted(t.items()), n) for s, t, n in w.things.values()), w.gone or [0] * len(other.gone), w.sums)
        return self.memory is other.memory and key(self) == key(other)


def in_order(answers):
    return tuple(sorted(answers, key=lambda v: (str(v), repr(v))))


def quiet(answers):
    return answers in ((NONE,), (HIDDEN,), (NO,))
