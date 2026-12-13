"""Small random programs. Many make no sense and get refused; the rest must answer like the full history."""
import random


def random_program(seed):
    r = random.Random(seed)
    people = ["Ola", "Jan", "Ewa"][:r.choice([2, 2, 3])]
    apart, things, texts = r.random() < .6, r.random() < .5, r.random() < .4
    out = [f"kind U = {', '.join(people)}", "kind C = red, blue", "kind D = 1, 2, 3", "kind N = 1.."]
    out += ["kind M"] * things + ["kind T"] * texts + ["apart U until sync"] * apart
    events = {"a": ["U"], "b": ["U", "C"], "c": ["U", "N"], "g": ["U", "D"]}
    if things:
        events["d"] = ["U", "new M"] + ["T"] * texts
        events["e"] = ["U", "M"]
        if r.random() < .5:
            events["f"] = ["U", "M", "N"]
    if apart:
        events["sync"] = []

    def pattern(scope, names=None):
        e = r.choice(names or [n for n in events if n != "sync" or r.random() < .3])
        binds = []
        for k in events[e]:
            k = k.split()[-1]
            if k == "M" and not names or k in scope and k in "UCD" and r.random() < .5:
                if k not in scope:
                    return pattern(scope, names)
                binds.append(k)
        return " ".join([e] + binds)

    def yes(scope, deep):
        k = r.choice(["ever", "since", "since", "is", "is", "than"] + ["and", "or", "not", "mode", "mode"] * (deep > 0))
        if k == "ever":
            return f"({pattern(scope)} ever)"
        if k == "since":
            return f"({pattern(scope)} since last {pattern(scope)})"
        if k == "is":
            return r.choice([f"(C of last {pattern(scope, ['b'])} is {r.choice(['red', 'blue'])})", f"(U of last {pattern(scope, ['a', 'b'])} is {r.choice(people)})"])
        if k == "than":
            return f"({small(scope)} {r.choice(['>=', '<=', '>', '<'])} {small(scope)})"
        if k == "not":
            return f"(not {yes(scope, deep - 1)})"
        if k == "mode":
            return f"{r.choice(['surely', 'maybe'])}({yes(scope, deep - 1)})"
        return f"({yes(scope, deep - 1)} {k} {yes(scope, deep - 1)})"

    def small(scope):
        """A number that is known while the program is analysed."""
        k = r.choice(["last", "last", "gap", "digit"])
        if k == "gap":
            return f"gap({small(scope)}, {small(scope)})"
        return f"(D of last {pattern(scope, ['g'])})" if k == "last" else r.choice("123")

    def number(scope, deep=1):
        if "M" in scope and r.random() < .7:                      # a number that belongs to one thing
            u = r.choice(["", " U"])
            back = f" since last e{r.choice(['', ' U'])} M" if not apart and r.random() < .4 else ""
            if "f" in events:
                return f"sum of {r.choice('NN1')} over f{u} M{back}"
            return f"sum of 1 over {r.choice('de')}{u} M{back}"
        k = r.choice(["sum", "sum", "one", "weight"] + ["count"] * 2 * things + ["both"] * 2 * deep)
        if k == "both":
            return f"{number(scope, 0)} {r.choice('+-')} {r.choice([number(scope, 0), small(scope)])}"
        if k == "weight":
            return f"sum of {r.choice(['D', 'gap(D, 2)', 'gap(D, ' + small([]) + ')'])} over {pattern([s for s in scope if s != 'M'], ['g'])}"
        if k == "count":
            return f"number of M with {'surely' if apart else ''}({yes(scope + ['M'], 1)})"
        if k == "one":
            return f"sum of 1 over {pattern([s for s in scope if s != 'M'], ['a', 'b'])}"
        back = f" since last {pattern([], ['a', 'b'])}" if not apart and r.random() < .4 else ""
        return f"sum of N over {pattern([s for s in scope if s != 'M'], ['c'] + ['f'] * ('f' in events))}{back}"

    out.append("happen")
    for e, args in events.items():
        guard = ""
        scope = [a.split()[-1] for a in args if a.split()[-1] in ("U", "C", "D")] + (["M"] if e in "ef" else [])
        if e != "sync" and r.random() < .5:
            guard = " if " + (f"surely({yes(scope, 1)})" if apart else yes(scope, 1))
        if e in "cf" and r.random() < .5:
            guard = f" if {number(scope)} >= N" + " so far" * apart
        out.append("    " + " ".join([e] + args) + guard)
    out += ["ask", f"    U : {yes(['U'], 2)}", f"    U : {number(['U'])}", f"    U : U of highest (D of last g U)"][:r.choice([3, 4])]
    if things:
        alive = f"(d M since last e M)"
        shown = f"T of last d M, while maybe {alive}" if texts else f"U of last d M, while maybe {alive}"
        out.append(f"    U : each M: {shown}" + r.choice(["", f", visible while a U since last d M"]))
        if r.random() < .5:
            out.append(f"    U : each M: {number(['U', 'M'])}, while surely (d M since last e M)")
    return "\n".join(out) + "\n"
