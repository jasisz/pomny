#!/usr/bin/env python3
"""Check emitted numeric expressions as identities, independently of numeric samples.

Consumes raw Machine data, not the emitter's internal plans. Parses a deliberately
small expression grammar; never executes generated source. Fractions make the
basis check exact. This is translation validation, not a proof of the front end.
"""
import argparse
import ast
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import re


def poly(constant=0, terms=()):
    result = Counter(dict(terms))
    result["constant"] += Fraction(constant)
    return tuple(sorted(((str(k), Fraction(v)) for k, v in result.items() if v), key=str))


def add(a, b):
    result = dict(a)
    for k, v in b:
        result[k] = result.get(k, 0) + v
    return poly(terms=result.items())


def scale(a, factor):
    return poly(terms=((k, v * factor) for k, v in a))


def scalar(a):
    assert all(k == "constant" for k, _ in a), "nonlinear product"
    return dict(a).get("constant", 0)


def coefficient_expression(parts, row, known=0):
    wanted = Counter()
    for (kind, source), weight in parts:
        assert kind == "sum"
        wanted[source] += weight
    reconstructed = Counter()
    terms = []
    for i, line in enumerate(row["lines"]):
        if not line:
            continue
        source, side, pivot = line[0]
        assert side == 0 and pivot != 0
        coefficient = Fraction(wanted[source], pivot)
        if coefficient:
            terms.append((str(i), coefficient))
            for source, side, weight in line:
                assert side == 0
                reconstructed[source] += coefficient * weight
    assert {k: v for k, v in reconstructed.items() if v} == {k: v for k, v in wanted.items() if v}, "source-sum identity"
    return poly(known, terms)


def expression(text, row):
    replacements = {"Numeric.get": "get", "AotStore.read": "read", "AotStore.clip": "clip",
                    "Bool.and": "both", "Bool.or": "either", "AotStore.yesNo": "yesno",
                    "String.fromInt": "string", "AotStore.unique": "unique", "true": "True", "false": "False"}
    for old, new in replacements.items():
        text = text.replace(old, new)
    bounds = {slot: (threshold, ceiling) for slot, threshold, ceiling in row["bounds"]}

    def visit(node):
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool):
                return ("bool", node.value)
            if isinstance(node.value, str):
                return ("literal", node.value)
            assert isinstance(node.value, int)
            return poly(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return scale(visit(node.operand), -1)
        if isinstance(node, ast.BinOp):
            a, b = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Add):
                return add(a, b)
            if isinstance(node.op, ast.Mult):
                return scale(b, scalar(a))
        if isinstance(node, ast.Compare):
            assert len(node.ops) == len(node.comparators) == 1
            names = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!="}
            return (names[type(node.ops[0])], add(visit(node.left), scale(visit(node.comparators[0]), -1)))
        if isinstance(node, ast.List):
            return tuple(visit(x) for x in node.elts)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name, args = node.func.id, node.args
            if name in ("get", "read"):
                assert isinstance(args[0], ast.Name) and args[0].id == "numbers", "read must use old state"
                index = int(scalar(visit(args[1])))
                assert 0 <= index < len(row["lines"])
                if name == "get":
                    assert len(args) == 2 and index not in bounds, "ordinary zero used for relative field"
                else:
                    assert len(args) == 4
                    assert bounds[index] == (scalar(visit(args[2])), scalar(visit(args[3]))), "wrong moving default"
                return poly(terms=[(str(index), 1)])
            values = tuple(visit(a) for a in args)
            if name == "clip":
                return ("clip", values[0], scalar(values[1]))
            if name in ("both", "either", "yesno", "string", "unique"):
                return (name, *values)
        raise AssertionError("outside the checked numeric grammar: " + ast.dump(node))

    return visit(ast.parse(text, mode="eval").body)


def guard(values, row, any_=False):
    def check(value):
        tag = value[0]
        if tag in ("all", "any"):
            return guard(value[1], row, tag == "any")
        if tag in ("<", "<=", ">", ">=", "==", "!="):
            return (tag, coefficient_expression(value[1], row, value[2]))
        return ("bool", True)
    if not values:
        return ("bool", any_ is False)
    if len(values) == 1:
        return check(values[0])
    return ("either" if any_ else "both", check(values[0]), guard(values[1:], row, any_))


def answer(values, row):
    result = []
    for value in values:
        if value[0] == "word":
            result.append(("literal", value[1]))
        elif value[0] == "count":
            result.append(("string", coefficient_expression(value[1], row, value[2])))
        else:
            result.append(("yesno", guard([value], row)))
    return ("unique", tuple(result))


def functions(source, kind):
    return {int(i): body.strip().splitlines() for i, body in
            re.findall(r"^fn " + kind + r"(\d+)\([^\n]*\n(.*?)(?=\nfn |\Z)", source, re.M | re.S)}


def validate(reference, meta, source):
    assert meta["events"] == reference["events"]
    assert meta["start"] == reference["start"]
    rows = reference["rows"]
    guards, updates, answers = (functions(source, k) for k in ("guard", "update", "answer"))
    counts = Counter()
    n_events = len(meta["events"])
    for at, row in enumerate(rows):
        bounds = {i: (t, c) for i, t, c in row["bounds"]}
        assert all(t not in bounds for t, _ in bounds.values()), "relative threshold chain"
        by_event = {s["event"]: s for s in row["steps"]}
        for event in range(n_events):
            index = at * n_events + event
            target = meta["targets"][index] - 1
            counts["finiteAttempts"] += 1
            if event not in by_event:
                assert target == -1
                counts["finiteRefusals"] += 1
                continue
            step = by_event[event]
            assert target == step["target"]
            assert expression(guards[meta["guards"][index]][0], row) == guard(step["limits"], row), (at, event, "guard")
            body = [line.strip() for line in updates[meta["updates"][index]]]
            next_row = rows[target]
            size = len(next_row["lines"])
            assert len(body) == 2 * size + 1, (at, event, "update length")
            next_bounds = {i: (t, c) for i, t, c in next_row["bounds"]}
            resets = set(reference["resets"][event])
            for slot, line in enumerate(next_row["lines"]):
                before = [[["sum", s], w] for s, side, w in line if s not in resets]
                assert all(side == 0 for s, side, w in line)
                old = coefficient_expression(before, row)
                gain = 0
                for src, amount in step["adds"]:
                    if amount[0] == "word":
                        value = int(amount[1])
                    else:
                        assert amount[:2] == ["count", []]
                        value = amount[2]
                    gain += sum(w for s, side, w in line if s == src) * value
                cap = -1
                if len(line) == 1 and line[0][1:] == [0, 1]:
                    cap = reference["caps"][line[0][0]]
                name, expr = body[slot].split(" = ", 1)
                assert name == f"v{slot}"
                assert expression(expr, row) == ("clip", add(old, poly(gain)), cap), (at, event, slot, "update identity")
                prev = "{}" if slot == 0 else f"n{slot-1}"
                if slot in next_bounds:
                    threshold, ceiling = next_bounds[slot]
                    expected = f"n{slot} = AotStore.relative({prev}, {slot}, v{slot}, v{threshold}, {ceiling})"
                    counts["relativePacks"] += 1
                else:
                    expected = f"n{slot} = Numeric.put({prev}, {slot}, v{slot})"
                    counts["zeroDefaultPacks"] += 1
                assert body[size + slot] == expected, (at, event, slot, "new-threshold packing")
                counts["numericEquations"] += 1
                counts["cappedEquations"] += cap >= 0
                counts["resetEquations"] += any(s in resets for s, _, _ in line)
            assert body[-1] == (f"n{size-1}" if size else "{}")
            counts["symbolicTransitions"] += 1
        for q, value in enumerate(row["answers"]):
            aid = meta["answers"][at * len(row["answers"]) + q]
            assert expression(answers[aid][0], row) == answer(value, row), (at, q, "answer")
            counts["symbolicAnswers"] += 1
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    reference = json.loads((args.out / "reference.json").read_text())
    meta = json.loads((args.out / "manifest.json").read_text())
    source = (args.out / "compiled.av").read_text()
    result = validate(reference, meta, source)
    (args.out / "symbolic.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
