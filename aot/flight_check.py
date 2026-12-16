#!/usr/bin/env python3
"""Audit the emitted Lights DAG's support sets and writes; prepare local truth cases and histories.

No global state graph is enumerated. Each lamp reads at most five Boolean facts.
The engine supplies the expected observations for each local input assignment.
"""
import argparse
import json
from pathlib import Path
import random
import re


def functions(source, kind):
    return {int(i): body.strip() for i, body in
            re.findall(r"^fn " + kind + r"(\d+)\([^\n]*\n(.*?)(?=\nfn |\Z)", source, re.M | re.S)}


def audit(meta, ref, source):
    assert meta["mode"] == "flight" and meta["situations"] == 0
    assert meta["facts"] == 25 and meta["events"] == ref["events"]
    assert "AotTables.u16" not in source and "Vector.fromList" not in source
    words = functions(source, "w")
    reads = {}
    for i in sorted(words):
        body = words[i]
        fact = re.fullmatch(r"Numeric.get\(facts, (\d+)\) == (-?\d+)", body)
        if fact:
            assert int(fact[1]) < meta["facts"]
            reads[i] = {int(fact[1])}
        elif body in ("true", "false"):
            reads[i] = set()
        else:
            assert re.fullmatch(r"Bool\.(?:not\(w\d+\(facts\)\)|(?:and|or)\(w\d+\(facts\), w\d+\(facts\)\))", body)
            ids = [int(n) for n in re.findall(r"w(\d+)\(facts\)", body)]
            assert all(n < i for n in ids), "cyclic generated expression DAG"
            reads[i] = set().union(*(reads[n] for n in ids))
    assert len(words) == meta["wordFunctions"]
    slots, changes = {}, functions(source, "change")
    for e, name in enumerate(meta["events"]):
        match = re.fullmatch(r"(tap|untap) (\d+) (\d+)", name)
        assert match
        assert len(ref["acts"][e]) == 1
        slot, value = ref["acts"][e][0]
        assert value == (1 if match[1] == "tap" else 0)
        coordinate = (int(match[2]), int(match[3]))
        assert coordinate not in slots or slots[coordinate] == slot
        slots[coordinate] = slot
        assert changes[e].splitlines() == [f"f0 = AotStore.fact(facts, {slot}, {value})", "    f0"], "fact update differs from raw engine writes"
        assert reads[meta["guards"][e]] == {slot}, "guard has an unexpected dependency"
    assert len(slots) == len(set(slots.values())) == 25
    cases = []
    answers = functions(source, "q")
    for i, q in enumerate(meta["questions"]):
        match = re.fullmatch(r"light\((\d+)\)-by\((\d+)\)", q["label"])
        assert match
        x, y = map(int, match.groups())
        neighbors = {(a,b) for a,b in [(x,y), (x-1,y), (x+1,y), (x,y-1), (x,y+1)] if 1 <= a <= 5 and 1 <= b <= 5}
        dependencies = sorted(slots[c] for c in neighbors)
        body = answers[i]
        lines = body.splitlines()
        assert len(lines) == 3
        assert re.fullmatch(r'a0 = AotStore.choose\(w\d+\(facts\), "(?:yes|no)", \[\]\)', lines[0])
        assert re.fullmatch(r'    a1 = AotStore.choose\(w\d+\(facts\), "(?:yes|no)", a0\)', lines[1])
        assert lines[2] == "    AotStore.unique(a1)"
        ids = [int(n) for n in re.findall(r"w(\d+)\(facts\)", body)]
        assert set().union(*(reads[n] for n in ids)) == set(dependencies), "lamp answer depends on the wrong facts"
        for bits in range(1 << len(dependencies)):
            mask = sum(1 << slot for j, slot in enumerate(dependencies) if bits & (1 << j))
            cases.append({"question": i, "support": dependencies, "mask": mask})
    return cases


def stories(meta):
    ids = {e:i for i,e in enumerate(meta["events"])}
    cells = [(x,y) for x in range(1,6) for y in range(1,6)]
    histories, descriptions = [], []
    for seed in range(16):
        rng = random.Random(1771 + seed)
        order = cells[:]
        rng.shuffle(order)
        def event(action, point):
            return ids[f"{action} {point[0]} {point[1]}"]
        attempts = [event("untap", c) for c in order]
        attempts += [event("tap", c) for c in order for _ in range(2)]
        attempts += [event("untap", c) for c in order[::-1] for _ in range(2)]
        for i in range(4096):
            e = rng.randrange(50)
            attempts.append(e)
            if i % 16 == 0:
                attempts += [e, -1, 50]
            if i % 64 == 0:
                cell = order[(i // 64) % 25]
                attempts += [event("tap", cell), event("untap", cell), event("tap", cell), event("untap", cell)]
        attempts += [event("untap", c) for c in cells]
        histories.append(attempts)
        descriptions.append({"seed": seed, "attempts": len(attempts), "endsEmpty": True})
    return histories, descriptions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    meta = json.loads((args.out / "manifest.json").read_text())
    ref = json.loads((args.out / "reference.json").read_text())
    cases = audit(meta, ref, (args.out / "compiled.av").read_text())
    (args.out / "cases.txt").write_text("\n".join(str(c["mask"]) for c in cases) + "\n")
    (args.out / "cases.json").write_text(json.dumps(cases, indent=2) + "\n")
    histories, descriptions = stories(meta)
    (args.out / "histories.txt").write_text("\n".join(" ".join(map(str, h)) for h in histories) + "\n")
    (args.out / "histories.json").write_text(json.dumps(descriptions, indent=2) + "\n")
    result = {"facts": 25, "writes": 50, "guards": 50, "answers": 25, "localCases": len(cases), "histories": len(histories), "attempts": sum(map(len, histories))}
    (args.out / "structure.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
