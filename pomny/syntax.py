"""Reading a program: text in, checked expression trees out. Nothing here knows about memory.

Expressions are plain tuples. A pattern is (event, ((argument index, value), ...)).
  ("const", v)  ("arg", name)                an argument without a list of values, known only when the event happens
  ("last", ((event, binds, index), ...))     the argument of the latest matching event
  ("since", patterns, resets)                some pattern happened after every reset; no resets means "ever"
  ("still", patterns)                        some pattern can happen now or one day
  ("if", x, cond)  ("visible", x, cond)      otherwise NONE / otherwise HIDDEN
  ("mode", "surely" | "maybe", x)
  ("count", x)  ("sum", tokens, pattern, resets, env)
"""
import enum
import re
from itertools import product


class Mark(enum.Enum):
    """The language's own answers. They are not strings, so nobody's text can be mistaken for one."""
    NONE, HIDDEN, YES, NO = "none", "hidden", "yes", "no"

    def __str__(self):
        return self.value


NONE, HIDDEN, YES, NO = Mark
THING = "@"        # stands for "some thing made with `new`" while the program is analysed
OPEN = "#"         # stands for "some value" of a kind without a list
TOKEN = re.compile(r">=|<=|[<>]|\w+(?:-\w+)*|-\w+(?:-\w+)*|[-+(),:]")
RESERVED = {"last", "since", "ever", "if", "while", "visible", "and", "or", "not", "is", "surely", "maybe", "number", "sum", "of", "with", "over", "so", "far", "each", "highest", "gap", "new", "like", "until", "always", "apart", "still", "possible"}


class PomnyError(Exception):
    pass


def walk(x):
    """Every expression inside x, x included."""
    if isinstance(x, tuple):
        if x and isinstance(x[0], str):
            yield x
        for y in x:
            yield from walk(y)


def outside_modes(x):
    """Like walk, but does not look inside surely/maybe and counts: those are settled on their own."""
    if isinstance(x, tuple):
        if x and x[0] in ("mode", "count", "sum"):
            return
        if x and isinstance(x[0], str):
            yield x
        for y in x:
            yield from outside_modes(y)


def matches(event, pattern):
    return event[0] == pattern[0] and all(event[1 + i] == v for i, v in pattern[1])


def is_number(text):
    return text.isascii() and text.isdigit()


def is_numeric(x):
    return any(y[0] in ("count", "sum") for y in walk(x))


class Program:
    def __init__(self, source):
        self.kinds, self.open, self.minimum = {}, set(), {}
        self.arg_names, self.arg_kinds, self.guard_text = {}, {}, {}
        self.words, self.endings, self.inside = {}, {}, []
        self.thing = self.maker = self.apart = self.sync = None
        self.line, asks, self.ends_with = 0, [], {}
        lines = list(self._lines(source))
        order = {"kind": 0, "happen": 1}
        for self.line, key, text, phase in sorted(lines, key=lambda l: order.get(l[1], 2)):
            try:
                self._declare(key, text, phase, asks)
            except PomnyError as e:
                raise self._at(e)
        self._finish_kinds()
        self.people = self.kinds[self.apart] if self.apart else [None]
        self.events = [(n,) + c for n, ks in self.arg_kinds.items() for c in product(*[self.kinds[k] for k in ks])]
        self._read_guards()
        self._read_asks(asks)
        self._read_sums()
        self._check()

    def _at(self, e):
        return e if str(e).startswith("line ") else PomnyError(f"line {self.line}: {e}")

    # ---------------------------------------------------------------- lines and blocks
    def _lines(self, source):
        """`key` headings own the indented lines below them; `until X` / `always` own whole sections."""
        phase, shift, key = None, None, None
        for number, raw in enumerate(source.split("\n"), 1):
            text = raw.split("--")[0].rstrip().expandtabs(4)
            if not text.strip():
                continue
            self.line = number
            m = re.fullmatch(r"until (\w+)|always", text)
            if m:
                phase, shift, key = m[1], 0, None
                continue
            indent = len(text) - len(text.lstrip())
            if indent == 0:
                phase = shift = key = None
            if shift is not None:
                shift = shift or indent
                if indent < shift:
                    raise self._at(PomnyError("this line is indented less than the rest of its section"))
                indent, text = indent - shift, text[shift:]
            if indent == 0:
                head, _, rest = text.partition(" ")
                if head not in ("kind", "happen", "word", "ending", "ask", "apart"):
                    raise self._at(PomnyError(f"I don't know '{head}'; a line starts with kind, apart, happen, word, ending, ask, until or always"))
                key = head
                if not rest:
                    continue
                yield number, key, rest.strip(), phase
                key = None
            elif key is None:
                raise self._at(PomnyError("this line is indented, but nothing above it opens a block"))
            else:
                yield number, key, text.strip(), phase

    def _declare(self, key, text, phase, asks):
        if phase and key not in ("happen", "ask"):
            raise PomnyError(f"'{key}' can't be inside 'until'; only happen and ask can")
        if key == "kind":
            name, _, values = [p.strip() for p in text.partition("=")]
            if not re.fullmatch(r"\w+", name) or name in self.kinds or name in RESERVED:
                raise PomnyError(f"'{name}' can't be the name of a new kind")
            m = re.fullmatch(r"(\d+)\.\.(\d*)", values)
            if m and m[2]:
                self.kinds[name] = [str(i) for i in range(int(m[1]), int(m[2]) + 1)]
            elif m or not values:
                self.kinds[name] = [OPEN]
                self.open.add(name)
                if m:
                    self.minimum[name] = int(m[1])
            else:
                self.kinds[name] = [v.strip() for v in values.split(",")]
                bad = [v for v in self.kinds[name] if not re.fullmatch(r"\w+", v)]
                if bad or len(set(self.kinds[name])) < len(self.kinds[name]):
                    raise PomnyError(f"kind {name}: every value must be a different single word")
                for v in (str(NONE), str(HIDDEN)):
                    if v in self.kinds[name]:
                        raise PomnyError(f"kind {name}: '{v}' can't be a value, it already means something in answers")
        elif key == "happen":
            self._declare_event(text, phase)
        elif key == "apart":
            m = re.fullmatch(r"(\w+) +until +(\w+)", text)
            if not m or self.apart:
                raise PomnyError("write it once, as: apart KIND until EVENT")
            self.apart, self.sync = m[1], m[2]
        elif key in ("word", "ending"):
            left, eq, right = text.partition("=")
            if not eq or not right.strip():
                raise PomnyError(f"a {key} needs '=' and a meaning")
            name = self._parse_all(left, lambda p: p.name(definition=True))
            params = [a[0] for _, a in name if a]
            if len(set(params)) < len(params):
                raise PomnyError(f"'{left.strip()}' uses the same name twice; call them apart, like (a:{params[-1]}) and (b:{params[-1]})")
            self._free_names(params, "argument")
            shape = tuple((s, a is not None) for s, a in name)
            if key == "word":
                if shape in self.words:
                    raise PomnyError(f"the word '{left.strip()}' is defined twice")
                if (len(name) == 1 or name[0][1]) and (name[0][0] in self.taken or name[0][0] in RESERVED or is_number(name[0][0])):
                    raise PomnyError(f"'{name[0][0]}' already means something else")
                self.words[shape] = ([a for _, a in name if a], right.strip(), self.line)
            else:
                if len(name) < 2 or name[0][1] and len(name) != 2:
                    raise PomnyError("an ending looks like W-ending, W-of(K)-ending(K) or, for events, E-ending and E(K)-ending")
                if shape[-1] in self.endings:
                    raise PomnyError(f"the ending '-{name[-1][0]}' is defined twice")
                self.endings[shape[-1]] = (name, right.strip(), self.line)
        else:
            asks.append((self.line, text, phase))

    def _declare_event(self, text, phase):
        head, _, guard = text.partition(" if ")
        name, *args = head.replace(": ", ":").split()
        if name in self.arg_names or name in RESERVED or not re.fullmatch(r"\w+", name):
            raise PomnyError(f"'{name}' can't be the name of a new event")
        names, kinds, making = [], [], False
        for a in args:
            if a == "new":
                making = True
                continue
            role, _, kind = a.rpartition(":")
            if kind not in self.kinds:
                raise PomnyError(f"'{kind}' is not a kind")
            if making:
                if self.maker or kind not in self.open or kind in self.minimum or role:
                    raise PomnyError("'new' works once in a program, with a kind that has no list of values")
                self.maker, self.thing, making = name, kind, False
            names.append(role or kind)
            kinds.append(kind)
        if making:
            raise PomnyError("'new' needs a kind after it, like: make new M")
        if len(set(names)) < len(names):
            raise PomnyError(f"'{name}' has two arguments called the same; give one a role, like to:{kinds[-1]}")
        self.arg_names[name], self.arg_kinds[name] = names, kinds
        self.guard_text[name] = (self.line, guard.strip(), phase)

    def _free_names(self, names, what, used=None):
        for n in names:
            if n in (self.arg_names if used is None else used) or n in RESERVED or is_number(n):
                raise PomnyError(f"'{n}' can't be the name of an {what}, it already means something else")

    @property
    def taken(self):
        return {*self.arg_names, *self.kinds, *(n for names in self.arg_names.values() for n in names)}

    def _finish_kinds(self):
        for n, names in self.arg_names.items():
            self._free_names([n], "event", self.kinds)
            self._free_names(names, "argument")
        if self.thing:
            for n, ks in self.arg_kinds.items():
                if ks.count(self.thing) > 1:
                    raise PomnyError(f"'{n}' is about two things at once; for now an event can be about one {self.thing}")
            self.kinds[self.thing] = [THING]
            self.open.discard(self.thing)
        if self.apart:
            if self.sync not in self.arg_names or self.arg_names[self.sync]:
                raise PomnyError(f"apart ... until {self.sync}: '{self.sync}' must be an event without arguments")
            if self.apart not in self.kinds or self.apart in self.open or self.apart == self.thing:
                raise PomnyError(f"apart {self.apart}: it must be a kind with a list of values")
            for n, names in self.arg_names.items():
                if n != self.sync and (self.apart not in names or self.arg_kinds[n][names.index(self.apart)] != self.apart):
                    raise PomnyError(f"'{n}': say who does it, with an argument {self.apart}")

    # ---------------------------------------------------------------- expressions
    def _parse_all(self, text, how, env=None, sub=None):
        p = Parser(self, text, env or {}, sub)
        r = how(p)
        if p.peek() is not None:
            raise PomnyError(f"I don't understand '{p.peek()}' in: {text.strip()}")
        return r

    def parse(self, text, env, sub=None):
        try:
            return self._parse_all(text, lambda p: p.expression(), env, sub)
        except RecursionError:
            raise PomnyError("this is nested too deeply")

    def ended(self, phase):
        if phase not in self.arg_names:
            raise PomnyError(f"until {phase}: there is no such event")
        return ("since", ((phase, ()),), ())

    def known(self):
        """While people are apart, you can't count or touch a thing you have not heard of."""
        return ("mode", "surely", ("since", ((self.maker, ((self.arg_kinds[self.maker].index(self.thing), THING),)),), ()))

    def event_env(self, event):
        ks = self.arg_kinds[event[0]]
        return {n: ("open", n) if k in self.open else v for n, k, v in zip(self.arg_names[event[0]], ks, event[1:])}

    def _read_guards(self):
        """Conditions on numbers are kept apart: they can only be settled while the program runs."""
        self.guards, self.number_guards, self.needs, self.number_needs, self.need_order = {}, {}, {}, {}, {}
        for e in self.events:
            self.line, text, phase = self.guard_text[e[0]]
            if self.apart and e[0] == self.sync and (text or phase):
                raise self._at(PomnyError(f"'{self.sync}' can't have a condition or stand under 'until': before you {self.sync}, nobody knows what the others know; " + ("put the condition on what you do afterwards" if text else "put it under 'always'")))
            try:
                parts = self._conjuncts(self.parse(text, self.event_env(e))) if text else []
                why = [(t, c) for t in self._pieces(text) for c in self._conjuncts(self.parse(t, self.event_env(e)))]
                if [c for _, c in why] != parts:
                    why = [(text, c) for c in parts]
                if phase:
                    why.append((f"not {phase} ever", ("not", self.ended(phase))))
                if self.apart and self.about_thing(e) and e[0] != self.maker:
                    why.append((None, self.known()))
                parts = [c for _, c in why]
            except PomnyError as err:
                raise self._at(err)
            needs_number = lambda c: is_numeric(c) or any(y[0] == "arg" for y in walk(c))
            self.number_guards[e] = [c for c in parts if needs_number(c)]
            self.number_needs[e] = [t for t, c in why if needs_number(c)]
            self.needs[e] = [(t, c) for t, c in why if not needs_number(c)]
            self.need_order[e[0]] = list(dict.fromkeys(t for t, _ in why if t))
            plain = [c for c in parts if not needs_number(c)] or [("const", YES)]
            guard = plain[0]
            for c in plain[1:]:
                guard = ("and", guard, c)
            self.guards[e] = guard
            for c in self.number_guards[e]:
                if c[0] != "cmp":
                    raise PomnyError(f"line {self.line}: a condition on a number must stand on its own, joined with 'and'")

    @staticmethod
    def _pieces(text):
        """'a and (b or c)' -> a, (b or c); a condition that is not a plain list of things to meet stays whole."""
        out, depth = [[]], 0
        for t in re.findall(r"[()]|[^\s()]+|\s+", text):
            depth += (t == "(") - (t == ")")
            if not depth and t in ("or", "while", "visible"):
                return [text]
            if not depth and t == "and":
                out.append([])
            else:
                out[-1].append(t)
        return [p for p in ("".join(o).strip() for o in out) if p]

    def _conjuncts(self, g):
        return self._conjuncts(g[1]) + self._conjuncts(g[2]) if g[0] == "and" else [g]

    def _read_asks(self, asks):
        """questions[who][label] = expression; closes[who, label] = the condition after which the question is gone."""
        self.questions, self.closes = {}, {}
        for self.line, text, phase in asks:
            who, colon, items = [p.strip() for p in text.partition(":")]
            if not colon or not items or not re.fullmatch(r"\w+", who):
                raise PomnyError(f"line {self.line}: write it as: ask WHO : question, question")
            try:
                for item in self._split(items):
                    for person in self.kinds.get(who, [who]):
                        env = {who: person} if who in self.kinds else {}
                        m = re.match(r"each +(\w+)\s*:\s*(.*)", item)
                        if item.startswith("each ") and (not m or m[1] not in self.kinds or m[1] in self.open):
                            raise PomnyError("'each' looks like this: each KIND: question about KIND")
                        for v in self.kinds[m[1]] if m else [None]:
                            full = {**env, m[1]: v} if m else env
                            q = m[2] if m else item
                            label = re.sub(r"(?<![\w-])(?<!number of )\w+(?![\w-]|:| of\b)", lambda n: full.get(n[0], n[0]), q)
                            if m and v not in label:
                                raise PomnyError(f"each {m[1]}: the question does not mention {m[1]}")
                            mine = self.questions.setdefault(person, {})
                            new = label not in mine
                            x = self.parse(q, full)
                            if mine.setdefault(label, x) != x:
                                raise PomnyError(f"'{label}' is asked twice with two meanings")
                            if phase and new:
                                self.closes[person, label] = self.ended(phase)
                            elif phase and (person, label) in self.closes:      # asked in two phases: gone when both are over
                                self.closes[person, label] = ("and", self.closes[person, label], self.ended(phase))
                            elif not phase:
                                self.closes.pop((person, label), None)
            except PomnyError as err:
                raise self._at(err)
        if not self.questions:
            raise PomnyError("nobody asks anything, so there is nothing to remember; add an 'ask'")

    @staticmethod
    def _split(text):
        parts, depth, cur = [], 0, ""
        for c in text:
            depth += (c == "(") - (c == ")")
            if c == "," and not depth:
                parts.append(cur.strip())
                cur = ""
            else:
                cur += c
        parts.append(cur.strip())
        out = []
        for p in parts:                       # "..., while ..." belongs to the question before it
            if out and re.match(r"(visible )?while ", p):
                out[-1] += ", " + p
            else:
                out.append(p)
        return out

    def _read_sums(self):
        """weights[sum, event]: what one event adds to a sum."""
        roots = [x for qs in self.questions.values() for x in qs.values()] + [c for cs in self.number_guards.values() for c in cs]
        self.sums = list(dict.fromkeys(y for x in roots for y in walk(x) if y[0] == "sum"))
        self.weights = {}
        for s in self.sums:
            for e in self.events:
                if matches(e, s[2]):
                    self.weights[s, e] = self.parse(s[1], {**dict(s[4]), **self.event_env(e)})

    # ---------------------------------------------------------------- what is refused, and why
    def uncertain(self, x):
        """Can the answer be "I don't know"?"""
        k = x[0]
        if k in ("mode", "const", "count", "sum", "arg", "open", "still"):
            return False
        if k == "visible":
            return True
        if k in ("last", "since"):
            return self.order_matters(x)
        if k == "highest":
            return any(self.uncertain(y) for _, y in x[1])
        return any(self.uncertain(y) for y in x[1:] if isinstance(y, tuple))

    def order_matters(self, x):
        """Could events done apart give this a different value in a different order?"""
        if not self.apart:
            return False
        if x[0] == "since":
            return bool(x[2])
        return any(p[0] != self.maker for p in x[1])

    def roots(self):
        yield from self.guards.values()
        yield from (c for cs in self.number_guards.values() for c in cs)
        yield from (x for qs in self.questions.values() for x in qs.values())
        yield from self.closes.values()
        yield from self.weights.values()

    def _check(self):
        for e, g in self.guards.items():
            self._decision(g, f"may '{e[0]}' happen?")
        asked = [id(x) for qs in self.questions.values() for x in qs.values()]
        for x in self.roots():
            self._future(x, id(x) in asked)
        for x in self.roots():
            for y in walk(x):
                k = y[0]
                if k in ("if", "visible"):
                    self._decision(y[2], "this 'while'")
                if k == "count":
                    self._decision(y[1], "'number of'")
                if k == "highest":
                    for _, z in y[1]:
                        self._decision(z, "'highest'")
                if k in ("is", "highest", "gap") and any(self._opaque(z) for z in walk(y)):
                    raise PomnyError("a value without a list can be carried around and shown, but not looked into")
                if k in ("and", "or", "not", "mode") and is_numeric(y) or k in ("is", "highest", "gap") and any(z[0] in ("count", "sum", "plus", "minus") for z in walk(y)):
                    raise PomnyError("a number that is counted or added up can be shown, or compared in the condition of an event, but not used inside and, or, not, is, gap, highest, surely or maybe")
                if k == "cmp" and any(self._opaque(z) and z[0] != "arg" for z in walk(y)):
                    raise PomnyError("a value without a list can be carried around and shown, but not compared")
                if k == "const" and y[1] == THING or k == "last" and any(self.arg_kinds[q[0]][q[2]] == self.thing for q in y[1]):
                    raise PomnyError(f"a {self.thing} can't be an answer; ask for something about it")
                if k in ("last", "since", "sum"):
                    self._about_one_thing(y)
        for (s, e), w in self.weights.items():
            if w[0] == "arg":
                if self.arg_kinds[e[0]][self.arg_names[e[0]].index(w[1])] not in self.minimum:
                    raise PomnyError(f"sum of {w[1]}: it must be a number; write its kind like this: kind N = 1..")
            elif any(y[0] == "arg" for y in walk(w)):
                raise PomnyError(f"sum of {s[1]}: use the argument alone")
            elif any(y[0] == "visible" for y in walk(w)):
                raise PomnyError(f"sum of {s[1]}: a hidden value can't be added")
            elif any(y[0] in ("plus", "minus") for y in walk(w)):
                raise PomnyError(f"sum of {s[1]}: split it into separate sums")
            elif self.apart and any(y[0] in ("last", "since") for y in walk(w)):
                raise PomnyError(f"sum of {s[1]}: what it adds depends on an order nobody knows")
            elif is_numeric(w):
                raise PomnyError(f"sum of {s[1]}: a sum of sums is not supported")
        for x in self.roots():
            self._numbers_only(x)
            self._conditions_only(x)
        for e, g in self.guards.items():
            if not self._yes_or_no(g):
                raise PomnyError(f"the condition of '{e[0]}' must be yes or no; compare it with 'is' first")
        for (s, e), w in self.weights.items():
            if not self._number(w, e):
                raise PomnyError(f"sum of {s[1]}: that is not a number")
        for e, cs in self.number_guards.items():
            for c in cs:
                self._numbers_only(c, e)
                self._decision(c, f"may '{e[0]}' happen?", numbers=True)
                culprit = self.apart and not c[4] and self._who_can_break(e, c)
                if culprit:
                    raise PomnyError(f"line {self.guard_text[e[0]][0]}: '{e[0]}' checks a number that {culprit} can change before you {self.sync}, and nobody will notice; add 'so far' to accept that")

    def _number(self, x, event=None):
        """Is this always a number (or none)?"""
        k = x[0]
        if k in ("count", "sum", "gap", "plus", "minus"):
            return True
        if k == "const":
            return is_number(x[1])
        if k == "arg":
            return event is None or self.arg_kinds[event[0]][self.arg_names[event[0]].index(x[1])] in self.minimum
        if k == "last":
            return all((kind := self.arg_kinds[q[0]][q[2]]) in self.minimum or all(is_number(v) for v in self.kinds[kind]) for q in x[1])
        return k in ("if", "visible") and self._number(x[1], event)

    def _yes_or_no(self, x):
        k = x[0]
        return k in ("since", "still", "is", "and", "or", "not", "mode", "cmp") or x == ("const", YES) or k in ("if", "visible") and self._yes_or_no(x[1])

    def _conditions_only(self, x):
        for y in walk(x):
            k = y[0]
            if k == "is" and self._yes_or_no(y[1]):
                raise PomnyError("'is' compares a value, and this is already yes or no; write it on its own, or with 'not'")
            used = y[1:3] if k in ("and", "or") else y[1:2] if k in ("not", "count") else y[2:3] if k in ("if", "visible", "mode") else ()
            if not all(self._yes_or_no(z) for z in used):
                raise PomnyError("only something that is yes or no can be a condition, or be used with and, or, not, surely, maybe; compare it with 'is' first")

    def _numbers_only(self, x, event=None):
        for y in walk(x):
            k = y[0]
            used = y[2:4] if k == "cmp" else y[1:3] if k in ("plus", "minus", "gap") else [z for _, z in y[1]] if k == "highest" else ()
            if not all(self._number(z, event) for z in used):
                raise PomnyError(f"only numbers can be {'compared' if k == 'cmp' else 'ranked' if k == 'highest' else 'added or subtracted'}, and something here is not a number")

    def _opaque(self, x):
        if x[0] == "arg":
            return True
        return x[0] == "last" and any(self.arg_kinds[p[0]][p[2]] in self.open for p in x[1])

    def _decision(self, x, what, numbers=False):
        if not numbers and is_numeric(x):
            raise PomnyError(f"{what} depends on a number here; numbers can only be compared in the condition of an event")
        if self.uncertain(x):
            raise PomnyError(f"{what} the answer can be \"I don't know\"; say what to do then, with surely or maybe")

    def _future(self, x, asked):
        for y in walk(x):
            if y[0] == "count" and any(z[0] == "still" for z in walk(y)):
                raise PomnyError("'still possible' can't be used inside 'number of'")
            if y[0] == "still":
                if not asked:
                    raise PomnyError("'still possible' can only be asked about; what may happen can't depend on what may happen later")
                if self.apart:
                    raise PomnyError("'still possible' does not work together with 'apart' yet")
                if any(q[0] != self.maker and self.thing in self.arg_kinds[q[0]] for q in y[1]):
                    raise PomnyError(f"'still possible' does not work for what happens to a {self.thing} yet")

    def _about_one_thing(self, x):
        if x[0] == "sum":
            if any(v == THING for _, v in x[4]):
                raise PomnyError(f"this sum adds something about one {self.thing}; then say so after 'over' too, like: over {x[2][0]} {self.thing}")
            if self.apart and x[3]:
                raise PomnyError("sum ... since: not supported together with 'apart'")
            if self.about_one(x):
                for q in x[3]:
                    if self.thing in self.arg_kinds[q[0]] and THING not in dict(q[1]).values():
                        raise PomnyError(f"which {self.thing} does '{q[0]}' mean here? write: since last {q[0]} {self.thing}")
            elif any(self.thing in self.arg_kinds[p[0]] for p in x[3]):
                raise PomnyError("sum ... since: the reset can't be about a single thing")
            return
        for p in x[1] + (x[2] if x[0] == "since" else ()):
            kinds = self.arg_kinds[p[0]]
            if self.thing in kinds and kinds.index(self.thing) not in dict(p[1]):
                raise PomnyError(f"which {self.thing} does '{p[0]}' mean here? to ask about all of them use 'number of' or 'sum of'")

    def _who_can_break(self, event, c):
        """While people are apart, could someone else turn this condition false?"""
        def parts(x, k):
            if x[0] in ("plus", "minus"):
                return parts(x[1], k) + parts(x[2], k if x[0] == "plus" else -k)
            return [(x, k)] if x[0] in ("count", "sum") else []
        sign = 1 if c[1][0] == ">" else -1
        net = {}
        for x, k in parts(c[2], sign) + parts(c[3], -sign):
            net[x] = net.get(x, 0) + k
        for x, k in ((x, k) for x, k in net.items() if k):
            if x[0] == "count":
                return "someone else"
            for e in self.events:
                if e[0] != self.sync and self.who(e) != self.who(event) and (x, e) in self.weights:
                    w = self.weights[x, e]
                    size = 1 if w[0] == "arg" else int(w[1]) if w[0] == "const" else None
                    if size is None or size * k < 0:
                        return f"{self.people[self.who(e)]} ({e[0]})"

    # ---------------------------------------------------------------- small questions about events
    def who(self, event):
        """Whose world an event happens in."""
        if not self.apart or event[0] == self.sync:
            return 0
        return self.people.index(event[1 + self.arg_names[event[0]].index(self.apart)])

    def asker(self, person):
        if not self.apart:
            return 0
        if person not in self.people:
            raise PomnyError(f"ask {person}: with 'apart', only {self.apart} can ask")
        return self.people.index(person)

    @staticmethod
    def about_one(s):
        """Is this sum about a single thing? Then that thing carries it."""
        return any(v == THING for _, v in s[2][1])

    def about_thing(self, event):
        return self.thing is not None and self.thing in self.arg_kinds[event[0]]


class Parser:
    def __init__(self, program, text, env, sub):
        self.p, self.text, self.env, self.sub, self.i, self.counting = program, text, env, sub, 0, False
        self.t = TOKEN.findall(text)
        left = TOKEN.sub("", text).strip()
        if left:
            raise PomnyError(f"unexpected '{left[0]}' in: {text.strip()}")

    def peek(self, k=0):
        return self.t[self.i + k] if self.i + k < len(self.t) else None

    def take(self, want=None):
        t = self.peek()
        if t is None or want and t != want:
            raise PomnyError(f"expected {repr(want) if want else 'more'}{f', found {t!r}' if t else ''} in: {self.text.strip()}")
        self.i += 1
        return t

    def skip(self, t):
        if self.peek() == t:
            self.i += 1
            return True
        return False

    # loosest first: X, while C  >  or  >  and  >  comparison  >  + -  >  one term
    def expression(self):
        x = self.either()
        while self.peek() == ",":
            self.take()
            kind = "visible" if self.skip("visible") else "if"
            self.take("while")
            x = (kind, x, self.either())
        return x

    def either(self):
        x = self.both()
        while self.skip("or"):
            x = ("or", x, self.both())
        return x

    def both(self):
        x = self.compare()
        while self.skip("and"):
            x = ("and", x, self.compare())
        return x

    def compare(self):
        if self.skip("not"):
            return ("not", self.compare())
        x = self.term() if self.counting else self.add()
        if self.skip("is"):
            no = self.skip("not")
            x = ("is", x, self.value(self.take()))
            return ("not", x) if no else x
        if not self.counting and self.peek() in (">=", "<=", ">", "<"):
            op, y = self.take(), self.add()
            so_far = self.skip("so")
            if so_far:
                self.take("far")
            return ("cmp", op, x, y, so_far)
        return x

    def add(self):
        x = self.term()
        while self.peek() in ("+", "-"):
            x = ("plus" if self.take() == "+" else "minus", x, self.term())
        return x

    def value(self, t):
        v = self.env.get(t, t)
        if v == THING:
            raise PomnyError(f"'is {t}': things can't be compared")
        if isinstance(v, tuple):
            raise PomnyError(f"'{t}' has no list of values, so it can't be compared with 'is'")
        if not any(v in vs for vs in self.p.kinds.values()):
            raise PomnyError(f"'{t}' is not a value of any kind")
        return v

    def term(self):
        t, p = self.peek(), self.p
        if t == "(":
            self.take()
            outer, self.counting = self.counting, False
            x = self.expression()
            self.take(")")
            self.counting = outer
            return x
        if t in ("surely", "maybe"):
            self.take()
            return ("mode", t, self.compare())
        if t == "number":
            self.take(); self.take("of")
            k = self.take()
            self.take("with")
            if k != p.thing:
                raise PomnyError(f"number of {k}: only for a kind made with 'new'")
            outer, self.env, self.counting = (self.env, self.counting), {**self.env, k: THING}, True
            x = self.either()                                     # "number of M with a(M) >= 3" compares the number
            self.env, self.counting = outer
            return ("count", ("and", p.known(), x) if p.apart else x)
        if t == "sum":
            return self.sum()
        if t == "gap":
            self.take(); self.take("(")
            a = self.add(); self.take(",")
            b = self.add(); self.take(")")
            return ("gap", a, b)
        if t is not None and is_number(t):
            return ("const", self.take())
        if self.peek(1) == "of" and self.peek(2) == "highest":
            k = self.take(); self.take(); self.take()
            if k not in p.kinds or k in p.open or k == p.thing:
                raise PomnyError(f"{k} of highest: {k} must be a kind with a list of values")
            start, outer, out = self.i, self.env, []
            for v in p.kinds[k]:
                self.i, self.env = start, {**outer, k: v}
                out.append((v, self.term()))
            self.env = outer
            return ("highest", tuple(out))
        if self.peek(1) == "of":
            arg = self.take(); self.take()
            self.take("last")
            out = []
            for e, binds in self.patterns():
                if arg not in p.arg_names[e]:
                    raise PomnyError(f"'{e}' has no argument {arg}")
                out.append((e, binds, p.arg_names[e].index(arg)))
            return ("last", tuple(out))
        if self.event(t) and not re.match(r"\(|-\w", self.peek(1) or ""):
            a = self.patterns()
            if self.skip("ever"):
                return ("since", a, ())
            if self.skip("still"):
                self.take("possible")
                return ("still", a)
            if self.peek() in (None, ")", ",", "and", "or", "is"):
                raise PomnyError(f"'{self.event(t)}' is an event, not a word; say what you ask about it, like: {self.event(t)} ever")
            self.take("since"); self.skip("last")
            return ("since", a, self.patterns())
        if t in self.env:
            v = self.env[self.take()]
            return ("arg", v[1]) if isinstance(v, tuple) else ("const", v)
        if t is None or t in RESERVED or not re.match(r"\w", t):
            raise PomnyError(f"expected a word{f', found {t!r}' if t else ''} in: {self.text.strip()}")
        if self.peek(1) in ("ever", "since", "still"):
            self.not_event(t)
        return self.resolve(self.name())

    def sum(self):
        """sum of WEIGHT over EVENT [since last EVENT]"""
        self.take(); self.take("of")
        start, depth = self.i, 0
        while self.peek() != "over" or depth:
            depth += (self.peek() == "(") - (self.peek() == ")")
            self.take()
        weight = self.t[start:self.i]
        self.take("over")
        pattern, = self.patterns(one=True)
        resets = ()
        if self.skip("since"):
            self.skip("last")
            resets = self.patterns()
        env = tuple(sorted((k, v) for k, v in self.env.items() if k in weight and k not in self.p.arg_names[pattern[0]]))
        return ("sum", " ".join(weight).replace("( ", "(").replace(" )", ")").replace(" (", "(").replace(" ,", ","), pattern, resets, env)

    def event(self, t):
        """The event this stands for: its name, or the E of an ending put on an event."""
        if self.sub and t == self.sub[0]:
            return self.sub[2][0][0] if self.p.is_event(self.sub[2]) else None
        return t if t in self.p.arg_names else None

    def not_event(self, t):
        if self.sub and t == self.sub[0]:
            raise PomnyError(f"'{show(self.sub[2])}' is not an event, so this ending does not go on it")
        raise PomnyError(f"'{t}' is not an event, in: {self.text.strip()}")

    def patterns(self, one=False):
        """post M or edit M, also written: post or edit M"""
        out, waiting = [], []
        while True:
            t = self.take()
            e = self.event(t) or self.not_event(t)
            names, binds = self.p.arg_names[e], []
            if self.sub and t == self.sub[0]:
                binds += self.sub[2][0][1] or ()
            while True:
                role = self.peek()
                if role not in names or self.peek(1) == "of":
                    break
                self.take()
                var = self.take() if self.skip(":") else role
                waiting_names = [self.p.arg_names[w] for w in waiting]
                if any(role not in n for n in waiting_names):
                    raise PomnyError(f"'{waiting[0]}' has no argument {role}")
                if var not in self.env:
                    raise PomnyError(f"'{var}' is not known here; leave it out to mean any {var}")
                v = self.env[var]
                if isinstance(v, tuple):
                    raise PomnyError(f"'{var}' has no list of values, so events can't be matched by it")
                if dict(binds).get(role, v) != v:
                    raise PomnyError(f"{role} of '{e}' is given twice")
                if role not in dict(binds):
                    binds.append((role, v))
            if not binds and not one and self.peek() == "or" and self.event(self.peek(1)):
                waiting.append(e)
                self.take()
                continue
            for w in waiting + [e]:
                out.append((w, tuple((self.p.arg_names[w].index(r), v) for r, v in binds)))
            waiting = []
            if one or self.peek() != "or" or not self.event(self.peek(1)):
                return tuple(out)
            self.take()

    def name(self, definition=False):
        """text-of(M)-to(U) -> (("text", None), ("of", "M"), ("to", "U")); in a definition (a:U) names the argument a"""
        out = []
        t = self.take()
        while True:
            parts = t.lstrip("-").split("-")
            out += [(s, None) for s in parts[:-1]]
            arg = None
            if not definition and not out and t in self.p.arg_names and self.skip("("):
                arg = self.event_args(t)
            elif self.skip("("):
                arg = self.take()
                if definition:
                    kind = self.take() if self.skip(":") else arg
                    if kind not in self.p.kinds:
                        raise PomnyError(f"'{kind}' is not a kind")
                    arg = (arg, kind)
                self.take(")")
            out.append((parts[-1], arg))
            if not re.match(r"-\w", self.peek() or ""):
                return tuple(out)
            t = self.take()

    def event_args(self, e):
        """love(U), love(Ola) or pay(from:U, to:Ola) before an ending. What is left out means any."""
        kinds, binds = dict(zip(self.p.arg_names[e], self.p.arg_kinds[e])), []
        while True:
            role = var = self.take()
            if self.skip(":"):
                var = self.take()
            v = self.env.get(var, var)
            if isinstance(v, tuple):
                raise PomnyError(f"'{var}' has no list of values, so events can't be matched by it")
            if role not in kinds:                                 # a bare value: there must be one place for it
                places = [r for r, k in kinds.items() if v in self.p.kinds[k]] if role == var else []
                if len(places) != 1:
                    raise PomnyError(f"'{e}' has no argument {role}" if not places else f"say which argument of '{e}' is {var}, like {places[0]}:{var}")
                role = places[0]
            elif var not in self.env and v not in self.p.kinds[kinds[role]]:
                raise PomnyError(f"'{var}' is not known here; leave it out to mean any {var}")
            if v not in self.p.kinds[kinds[role]]:
                raise PomnyError(f"'{v}' is not a {kinds[role]}, in: {self.text.strip()}")
            if role in dict(binds):
                raise PomnyError(f"{role} of '{e}' is given twice")
            binds.append((role, v))
            if not self.skip(","):
                self.take(")")
                return tuple(binds)

    def resolve(self, name):
        """A word, or a word with endings on it. Endings apply left to right."""
        p = self.p
        name = tuple((s, self.env.get(a, a) if isinstance(a, str) else a) for s, a in name)
        if self.sub and name[0] == (self.sub[0], None):           # W inside the meaning of an ending
            middle, base = self.sub[1], self.sub[2]
            rest = name[1:]
            if tuple((s, a is not None) for s, a in rest[:len(middle)]) != middle:
                raise PomnyError(f"'{self.sub[0]}' must look the same on both sides of '='")
            name = base + rest[len(middle):]
        return self.p.meaning(name)


def show(name):
    return "-".join(s + (f"({', '.join(v for _, v in a) if isinstance(a, tuple) else a})" if a else "") for s, a in name)


def is_event(self, name):
    """Is this a bare event, like love or love(U), with no ending on it?"""
    return len(name) == 1 and name[0][0] in self.arg_names


def meaning(self, name):
    """A word is replaced by what it means, so an answer never depends on the names the author picked."""
    if name in self.inside:
        raise PomnyError(f"'{show(name)}' is defined through itself")
    if len(self.inside) >= 50:
        raise PomnyError(f"'{show(name)}' is more than 50 words deep")
    shape, sub, env = tuple((s, a is not None) for s, a in name), None, {}

    def bind(params, values):
        for (var, kind), v in zip(params, values):
            if v not in self.kinds[kind]:
                raise PomnyError(f"'{v[1] if isinstance(v, tuple) else v}' is not a {kind}, in: {show(name)}")
            env[var] = v
    if shape in self.words:
        params, text, line = self.words[shape]
        bind(params, [a for _, a in name if a is not None])
    elif len(name) > 1 and shape[-1] in self.endings:
        pattern, text, line = self.endings[shape[-1]]
        base, have = name[:-1], dict(name[1:-1])
        for s, _ in pattern[1:-1]:
            if have.get(s) is None:
                raise PomnyError(f"the ending '-{name[-1][0]}' goes only on words with -{s}(...), not on '{show(base)}'")
        if pattern[0][1]:                                         # E(U)-ending takes its U from love(U)
            if not self.is_event(base):
                raise PomnyError(f"'{show(base)}' is not an event, so this ending does not go on it")
            (var, kind), e = pattern[0][1], base[0][0]
            kinds = dict(zip(self.arg_names[e], self.arg_kinds[e]))
            given = [v for r, v in base[0][1] or () if r == var] or [v for r, v in base[0][1] or () if kinds[r] == kind]
            if len(given) != 1:
                raise PomnyError(f"the ending '-{name[-1][0]}' needs to know which {var}, like: {e}({var})-{name[-1][0]}")
            bind([pattern[0][1]], given)
        marked = [(p, have[s]) for s, p in pattern[1:-1]] + [(pattern[-1][1], name[-1][1])] * bool(pattern[-1][1])
        bind([p for p, _ in marked], [v for _, v in marked])
        sub = (pattern[0][0], tuple((s, True) for s, _ in pattern[1:-1]), base)
    elif self.is_event(name):
        raise PomnyError(f"'{show(name)}' is an event, not a word; say what you ask about it, like: {name[0][0]} ever")
    else:
        raise PomnyError(f"I don't know the word '{show(name)}'")
    self.inside.append(name)
    try:
        return self.parse(text, env, sub)
    except PomnyError as e:
        raise e if str(e).startswith("line ") else PomnyError(f"line {line}: {e}")
    finally:
        self.inside.pop()


Program.meaning = meaning
Program.is_event = is_event
