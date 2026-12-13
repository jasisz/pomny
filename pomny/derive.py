"""Deriving the memory: which pasts differ in some answer or permission, now or later, and which are the same.

A state of the analysis is the shared past seen together with at most one thing. Real things then each keep one state.
"""
from collections import deque
from fractions import Fraction

from .meaning import after, interleave, settle, value, write
from .syntax import HIDDEN, NO, NONE, OPEN, THING, YES, PomnyError, matches, outside_modes, walk


class Basis:
    """Independent rows of exact fractions; split(x) writes x with them."""
    def __init__(self):
        self.rows, self.reduced = [], []

    def split(self, x):
        x, c = [Fraction(a) for a in x], [Fraction(0)] * len(self.rows)
        for pivot, row, how in self.reduced:
            if x[pivot]:
                t = x[pivot]
                x = [a - t * b for a, b in zip(x, row)]
                for i, q in enumerate(how):
                    c[i] += t * q
        return x, c

    def add(self, x):
        rest, c = self.split(x)
        pivot = next((i for i, a in enumerate(rest) if a), None)
        if pivot is None:
            return False
        self.reduced.append((pivot, [a / rest[pivot] for a in rest], [-q / rest[pivot] for q in c] + [1 / rest[pivot]]))
        self.rows.append(x)
        return True


def simplest(basis):
    """The same numbers, written so that one which adds nothing is 0 and need not be kept.
    Example: the total, what Ola did since the last meeting, and what Jan did, instead of three different totals."""
    out = Basis()
    for pivot, _, _ in sorted(basis.reduced):
        row = next(list(r) for p, r, _ in basis.reduced if p == pivot)
        for other, r, _ in sorted(basis.reduced):
            if other != pivot and row[other]:
                row = [a - row[other] * b for a, b in zip(row, r)]
        out.add(row)
    return out


class Memory:
    def __init__(self, program, limit=200_000):
        self.program, self.limit = program, limit
        self.apart = len(program.people) if program.apart else 0
        self._registers()
        self._explore()
        self._live_texts()
        self._merge()
        self._dead_things()
        self._numbers()
        for bases in (self.sum_basis, self.gone_basis, self.own_basis):
            for i in bases:
                bases[i] = simplest(bases[i])

    # ---------------------------------------------------------------- what has to be followed
    def _registers(self):
        """Registers settled together in one expression are followed together, so their values never get mixed up."""
        p = self.program
        roots = list(p.roots())
        regs = list(dict.fromkeys(y for x in roots for y in walk(x) if y[0] in ("last", "since")))
        group = {r: r for r in regs}

        def find(r):
            while group[r] != r:
                r = group[r]
            return r
        scopes = roots + [y[2] for x in roots for y in walk(x) if y[0] == "mode"] + [y[1] for x in roots for y in walk(x) if y[0] == "count"]
        for x in scopes:
            together = [y for y in outside_modes(x) if y[0] in ("last", "since")]
            for r in together[1:]:
                group[find(r)] = find(together[0])
        self.groups = [[r for r in regs if find(r) == g] for g in regs if find(g) == g]
        self.place = {r: (i, j) for i, g in enumerate(self.groups) for j, r in enumerate(g)}
        self.counts = list(dict.fromkeys(y for x in roots for y in walk(x) if y[0] == "count"))
        self.writes = {e: [self._writes(e, g) for g in self.groups] for e in p.events}

    @staticmethod
    def _writes(event, group):
        out = []
        for j, r in enumerate(group):
            if r[0] == "last":
                for name, binds, i in r[1]:
                    if matches(event, (name, binds)):
                        out.append((j, f"#new{i}" if event[1 + i] == OPEN else event[1 + i]))
                        break
            elif any(matches(event, q) for q in r[1]):
                out.append((j, YES))
            elif any(matches(event, q) for q in r[2]):
                out.append((j, NO))
        return tuple(out)

    # ---------------------------------------------------------------- one state
    def _views(self, state):
        """views[person][group] = every possible vector of register values, as far as that person can tell."""
        if not self.apart:
            return [[common for common, _ in state[1]]]
        return [[frozenset(self._replay(v, tails[d]) for v in common) for common, tails in state[1]] for d in range(self.apart)]

    @staticmethod
    def _replay(v, tail):
        for w in tail:
            v = write(v, w)
        return v

    def _values(self, x, d, views):
        group = next((self.place[y][0] for y in outside_modes(x) if y[0] in ("last", "since")), None)
        settled = lambda mode, y: settle(mode, self._values(y, d, views))
        number = lambda y: ("linear", 0, (((y, 0 if y[0] == "arg" else d), 1),))
        if group is None:
            return {value(x, None, settled, number)}
        return {value(x, lambda r: v[self.place[r][1]], settled, number) for v in views[d][group]}

    def _step(self, state, event):
        p, d, groups = self.program, self.program.who(event), []
        for (common, tails), changes in zip(state[1], self.writes[event]):
            if not self.apart:
                common = frozenset(write(v, changes) for v in common)
            elif event[0] == p.sync:
                common = frozenset(write(v, changes) for v in interleave(common, tails))
                tails = ((),) * self.apart
            else:
                tails = tails[:d] + (after(tails[d], changes),) + tails[d + 1:]
            groups.append((common, tails))
        names = {}
        for common, tails in groups:
            for v in [x for vec in sorted(common, key=repr) for x in vec] + [x for t in tails for w in t for _, x in w]:
                if isinstance(v, str) and v.startswith("#"):
                    names.setdefault(v, f"#{len(names)}")
        r = lambda v: names.get(v, v)
        groups = tuple((frozenset(tuple(map(r, vec)) for vec in common), tuple(tuple(tuple((i, r(x)) for i, x in w) for w in t) for t in tails)) for common, tails in groups)
        return (state[0] or event[0] == p.maker, groups), {new: old for old, new in names.items()}

    # ---------------------------------------------------------------- every state
    def _explore(self):
        p = self.program
        nobody = ((),) * self.apart
        start = (False, tuple((frozenset([tuple(NONE if r[0] == "last" else NO for r in g)]), nobody) for g in self.groups))
        ids, todo = {start: 0}, deque([start])
        self.made, self.shared_obs, self.thing_obs, self.next, self.weights, self.conditions, self.counted, self.blocked, self.whys = [], [], [], [], [], [], [], [], []
        while todo:
            state = todo.popleft()
            views = self._views(state)
            self.made.append(state[0])
            self.counted.append({(c, d): int(self._values(c[1], d, views) == {YES}) for c in self.counts for d in range(len(views))})
            steps, weights, conditions, blocked, whys = {}, {}, {}, {}, {}
            for e in p.events:
                d = p.who(e)
                if state[0] if e[0] == p.maker else p.about_thing(e) and not state[0]:
                    continue
                if self._values(p.guards[e], d, views) != {YES}:
                    blocked[e] = frozenset(text for text, x in p.needs[e] if self._values(x, d, views) != {YES})
                    continue
                left = [next(iter(self._values(c, d, views))) for c in p.number_guards[e]]
                if NO in left or NONE in left:
                    blocked[e] = frozenset(text for text, v in zip(p.number_needs[e], left) if v in (NO, NONE))
                    continue
                whys[e] = [text for text, v in zip(p.number_needs[e], left) if v != YES]
                conditions[e] = [c for c in left if c != YES]
                for s in p.sums:
                    w = p.weights.get((s, e))
                    if w:
                        v = w if w[0] == "arg" else next(iter(self._values(w, d, views)))
                        if v == NONE:
                            raise PomnyError(f"sum of {s[1]}: there is nothing to add yet when '{e[0]}' happens")
                        weights[s, e] = v if w[0] == "arg" else int(v)
                new, names = self._step(state, e)
                if new not in ids:
                    ids[new] = len(ids)
                    todo.append(new)
                    if len(ids) > self.limit:
                        raise PomnyError(f"this program has more than {self.limit} different situations; that is too many for this version")
                steps[e] = (ids[new], names)
            self.next.append(steps)
            self.weights.append(weights)
            self.conditions.append(conditions)
            self.blocked.append(blocked)
            self.whys.append(whys)
        self.explored = len(ids)
        self._ask(list(ids))

    def _ask(self, states):
        """Every answer in every state. Nothing has to be remembered for the future: it follows from the state."""
        p = self.program
        ahead = {y: self._ahead(y[1]) for qs in p.questions.values() for x in qs.values() for y in walk(x) if y[0] == "still"}

        def told(x, i):
            if not isinstance(x, tuple):
                return x
            return ("const", YES if i in ahead[x] else NO) if x in ahead else tuple(told(y, i) for y in x)
        for i, state in enumerate(states):
            views, obs = self._views(state), {}
            for person, questions in p.questions.items():
                d = p.asker(person)
                for label, x in questions.items():
                    gone = p.closes.get((person, label))
                    if not gone or self._values(gone, d, views) != {YES}:
                        obs[person, label] = tuple(sorted(self._values(told(x, i) if ahead else x, d, views), key=repr))
            self.thing_obs.append({k: v for k, v in obs.items() if THING in k[1]})
            self.shared_obs.append({k: v for k, v in obs.items() if THING not in k[1]})

    def _ahead(self, patterns):
        """The states from which one of these events can happen, now or after something else."""
        p, size = self.program, range(len(self.next))

        def reach(sure):
            """Walking backwards. sure: without any step that depends on a number."""
            back, good = [[] for _ in size], []
            for i in size:
                for e, (k, _) in self.next[i].items():
                    if sure and self.conditions[i][e]:
                        continue
                    if any(matches(e, q) for q in patterns):
                        good.append(i)
                    if not p.about_thing(e):                      # what happens to one thing changes nothing for the others
                        back[k].append(i)
            seen, todo = set(good), deque(good)
            while todo:
                for i in back[todo.popleft()]:
                    if i not in seen:
                        seen.add(i)
                        todo.append(i)
            return seen
        sure = reach(True)
        if any(not self.made[i] for i in reach(False) - sure):
            raise PomnyError(f"'{' or '.join(dict.fromkeys(q[0] for q in patterns))} still possible' depends on a number, and that can't be answered yet")
        return sure

    def _live_texts(self):
        """A text is kept only while somebody can still be shown it."""
        about = self.program.about_thing
        size = range(len(self.next))
        texts = lambda obs: {v for vs in obs.values() for v in vs if isinstance(v, str) and v.startswith("#")}

        def needed(obs, follow):
            live, back = [texts(o) for o in obs], [[] for _ in size]
            for i in size:
                for e, (k, names) in self.next[i].items():
                    if follow(e):
                        back[k].append((i, names))
            todo = deque(i for i in size if live[i])
            while todo:
                k = todo.popleft()
                for i, names in back[k]:
                    more = {names[a] for a in live[k] if not names[a].startswith("#new")} - live[i]
                    if more:
                        live[i] |= more
                        todo.append(i)
            return live
        thing = needed(self.thing_obs, lambda e: True)
        shared = needed(self.shared_obs, lambda e: not about(e))
        self.live = [thing[i] if self.made[i] else thing[i] | shared[i] for i in size]

    def _merge(self):
        """Two situations are one when no answer and no permission, now or later, tells them apart."""
        about, size = self.program.about_thing, range(len(self.next))
        mine = lambda i, table: sorted(((k, v) for k, v in table[i].items() if not self.made[i] or about(k if isinstance(k[0], str) else k[1])), key=repr)
        steps = [sorted(((e, k, tuple(sorted((a, names[a]) for a in self.live[k]))) for e, (k, names) in self.next[i].items()), key=lambda s: repr(s[0])) for i in size]

        def number(keys):
            seen = {}
            return [seen.setdefault(k, len(seen)) for k in keys], len(seen)
        cls, n = number(repr((self.made[i], sorted(self.thing_obs[i].items(), key=repr), () if self.made[i] else sorted(self.shared_obs[i].items(), key=repr), [s[0] for s in steps[i]], mine(i, self.conditions), mine(i, self.weights), list(self.counted[i].values()))) for i in size)
        while True:
            cls, m = number((cls[i], tuple((cls[k], t) for _, k, t in steps[i])) for i in size)
            if m == n:
                break
            n = m
        first = {}
        for i in size:
            first.setdefault(cls[i], i)
        pick = [first[c] for c in range(n)]
        for i in size:                        # a reason is given only when it is the same for every past that looks like this
            at = first[cls[i]]
            for e in self.blocked[at]:
                self.blocked[at][e] &= self.blocked[i].get(e, frozenset())
            for e, texts in self.whys[at].items():
                if self.whys[i].get(e) != texts:
                    self.whys[at][e] = [""] * len(texts)
        self.next = [{e: (cls[k], {a: names[a] for a in self.live[k]}) for e, (k, names) in self.next[i].items()} for i in pick]
        for t in ("made", "thing_obs", "shared_obs", "weights", "conditions", "counted", "live", "blocked", "whys"):
            setattr(self, t, [getattr(self, t)[i] for i in pick])
        self.start = cls[0]
        self.situations = n

    # ---------------------------------------------------------------- things nobody can see or touch again
    def silent(self, key, answers):
        """Is this what you would hear about a thing that never existed?"""
        person, label = key
        if answers == (HIDDEN,):
            return True
        return answers in ((NONE,), (NO,)) and not any(y[0] == "visible" for y in walk(self.program.questions[person][label]))

    def _dead_things(self):
        about, size = self.program.about_thing, range(len(self.next))
        for i in size:
            for k, v in self.thing_obs[i].items():
                if not self.made[i] and not self.silent(k, v):
                    raise PomnyError(f"'{k[1].replace(THING, self.program.thing)}' has an answer even for a {self.program.thing} that was never made; add 'while' to say when it makes sense")
        dead = {i for i in size if self.made[i] and all(self.silent(k, v) for k, v in self.thing_obs[i].items()) and not any(about(e) for e in self.next[i])}
        while True:
            smaller = {i for i in dead if all(k in dead for k, _ in self.next[i].values())}
            if smaller == dead:
                break
            dead = smaller
        self.dead = dead

    # ---------------------------------------------------------------- numbers: the fewest that still give every answer
    def _numbers(self):
        p, about, size = self.program, self.program.about_thing, range(len(self.next))
        pairs, todo = set(), [(i, k) for i in size if not self.made[i] for e, (k, _) in self.next[i].items() if e[0] == p.maker]
        while todo:
            pair = todo.pop()
            if pair in pairs:
                continue
            pairs.add(pair)
            shared, thing = pair
            for e, (k, _) in self.next[thing].items():
                if about(e):
                    todo.append((shared, k))
                elif e in self.next[shared]:
                    todo.append((self.next[shared][e][0], k))
        self.gone = {}
        for shared, thing in sorted(pairs):
            if thing in self.dead:
                self.gone.setdefault(shared, []).append(thing)
        numbers = lambda obs: {v for vs in obs.values() for v in vs if isinstance(v, tuple)}
        needed = [numbers(self.shared_obs[i]) | {c for cs in self.conditions[i].values() for c in cs} for i in size]
        for shared, thing in pairs:
            needed[shared] |= numbers(self.thing_obs[thing]) | {c for e, cs in self.conditions[thing].items() if about(e) for c in cs}
        self.parts = [(s, d) for s in p.sums if not p.about_one(s) for d in range(1 + self.apart)]
        self.own_parts = [(s, d) for s in p.sums if p.about_one(s) for d in range(1 + self.apart)]
        self.gone_basis = {i: Basis() for i in self.gone}
        self.sum_basis = {i: Basis() for i in size if not self.made[i]}
        todo, before = deque(), {}
        for i in self.sum_basis:
            for e, (k, _) in self.next[i].items():
                if not about(e):
                    before.setdefault(k, []).append((i, e))
            for y in sorted(needed[i], key=repr):
                if i in self.gone and self.gone_basis[i].add(self.gone_row(y, i)):
                    todo.append((0, i, len(self.gone_basis[i].rows) - 1))
                if self.sum_basis[i].add(self.sum_row(y)):
                    todo.append((1, i, len(self.sum_basis[i].rows) - 1))
        while todo:
            kind, k, j = todo.popleft()
            at = None if kind else dict(zip(self.gone[k], self.gone_basis[k].rows[j]))
            for i, e in before.get(k, []):
                if kind:
                    new = self.sum_basis[i].add(self.pull_back(self.sum_basis[k].rows[j], e))
                else:
                    new = i in self.gone and self.gone_basis[i].add([at[self.next[x][e][0]] for x in self.gone[i]])
                if new:
                    todo.append((kind, i, len((self.sum_basis if kind else self.gone_basis)[i].rows) - 1))
        self._own_numbers(numbers)

    def _own_numbers(self, numbers):
        """The numbers each thing carries itself. They are gone when the thing is."""
        about, before, todo = self.program.about_thing, {}, deque()
        self.own_basis = {i: Basis() for i in range(len(self.next)) if self.made[i]}
        for i, basis in self.own_basis.items():
            for e, (k, _) in self.next[i].items():
                before.setdefault(k, []).append((i, e))
            needed = numbers(self.thing_obs[i]) | {c for e, cs in self.conditions[i].items() if about(e) for c in cs}
            for y in sorted(needed, key=repr):
                if basis.add(self.sum_row(y, self.own_parts)):
                    todo.append((i, len(basis.rows) - 1))
        while todo:
            k, j = todo.popleft()
            for i, e in before.get(k, []):
                if self.own_basis[i].add(self.pull_back(self.own_basis[k].rows[j], e, self.own_parts)):
                    todo.append((i, len(self.own_basis[i].rows) - 1))

    def gone_row(self, number, shared):
        """How much each kind of forgotten thing still adds to this number."""
        return [sum(c * self.counted[x][k] for k, c in number[2] if k[0][0] == "count") for x in self.gone.get(shared, [])]

    def sum_row(self, number, parts=None):
        """Everyone knows what was shared at the last meeting and what they did on their own since."""
        parts = self.parts if parts is None else parts
        row = dict.fromkeys(parts, 0)
        for (x, d), c in number[2]:
            if (x, 0) in row:
                row[x, 0] += c
                if self.apart:
                    row[x, 1 + d] += c
        return [row[q] for q in parts]

    def pull_back(self, row, event, parts=None):
        """The same number, written with the sums from just before the event."""
        parts = self.parts if parts is None else parts
        at = dict(zip(parts, row))
        return [0 if any(matches(event, q) for q in s[3]) else at[s, 0] if self.apart and event[0] == self.program.sync else at[s, d] for s, d in parts]
