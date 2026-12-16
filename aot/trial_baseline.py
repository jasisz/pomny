#!/usr/bin/env python3
"""Reference-only Trial baseline and scope inventory; this does not compile Trial.

Uses a fixed cast of three patients and three doctors in the independent judge.
Only valid argument shapes and fresh explicit creation names are generated.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--aver", default=os.environ.get("AVER", "aver"))
parser.add_argument("--native", default="build/aot-trial/target/iteration/trial-witness")
parser.add_argument("--build", action="store_true")
parser.add_argument("--prepare-only", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parent.parent
os.chdir(root)
out = Path("aot/out/trial-baseline")
out.mkdir(parents=True, exist_ok=True)


def fixture(line):
    words = line.split(" ")
    event, values = words[0], words[1:]
    came = []
    if event in ("hire", "screen"):
        button, given, came = event, values, values
    elif event in ("deliver",):
        button, given = f"{event} {values[0]} #N", values[1:]
    elif event in ("enrol", "report"):
        button, given = f"{event} @ {values[1]}", values[:1]
    elif event in ("measure",):
        button, given = f"{event} @ @ {values[2]}", values[:2]
    elif event in ("confirm", "object"):
        button, given = f"{event} @ @", values
    elif event in ("mild", "severe"):
        values = [values[0], " ".join(values[1:])]
        button, given = f"{event} @ ##T", values
    elif values:
        assert len(values) == 1, line
        button, given = f"{event} @", values
    else:
        button, given = event, []
    assert not any("|" in value or "\t" in value for value in values)
    return "\t".join([line, button, "|".join(given), event, "|".join(values), "|".join(came)])


demo = [line.strip() for line in Path("examples/trial.events").read_text().splitlines() if line.strip()]
owed = [
    "hire Adam", "hire Beata", "approve", "deliver drug 1000000000000",
    "deliver placebo 1000000000000", "start", "screen Ewa", "inform Ewa",
    "consent Ewa", "fit Ewa", "enrol Ewa drug", "dose Ewa", "mild Ewa no",
    "mild Ewa hidden", "severe Ewa żółw 🐢 and a long note", "withdraw Ewa",
    "report Ewa placebo", "report Ewa drug", "screen Jan", "inform Jan",
    "consent Jan", "fit Jan", "enrol Jan placebo", "dose Jan", "tomorrow",
    "dose Jan", "tomorrow", "dose Jan", "measure Adam Jan better",
    "confirm Adam Jan", "confirm Beata Jan", "withdraw Jan", "close", "lock", "reveal",
]
histories = {"demo": demo, "owed": owed}
for name, lines in histories.items():
    (out / f"{name}.tsv").write_text("\n".join(map(fixture, lines)) + "\n")
if args.prepare_only:
    raise SystemExit(0)
env = dict(os.environ, CARGO_NET_OFFLINE="true", RUSTC_WRAPPER="")


def run(name, command):
    started = time.perf_counter()
    with (out / f"{name}.log").open("w") as log:
        subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    return time.perf_counter() - started


if args.build:
    run("native-emit", [args.aver, "compile", "aver/aottrialwitness.av", "--module-root", "aver", "--target", "rust", "--name", "trial-witness", "-o", "build/aot-trial"])
    run("native-build", ["cargo", "build", "--offline", "--profile", "iteration", "--manifest-path", "build/aot-trial/Cargo.toml", "--target-dir", "build/aot-trial/target", "-j", "1"])
results = {}
traces = {}
for name, lines in histories.items():
    elapsed = run(name, [args.native, "examples/trial.pomny", str(out / f"{name}.tsv"), str(out / name)])
    trace = json.loads((out / f"{name}-trace.json").read_text())
    assert len(trace) == len(lines) + 1
    traces[name] = trace
    assert [row["event"] for row in trace[1:]] == lines
    for row in trace:
        assert all(scope["form"] == "facts" for scope in row["memory"]["scopes"]), "reference unexpectedly landed"
    results[name] = {"attempts": len(lines), "accepted": sum(row["may"] for row in trace[1:]),
                     "refused": sum(not row["may"] for row in trace[1:]), "referenceSeconds": elapsed,
                     "maxEntities": max(len(row["memory"]["entities"]) for row in trace),
                     "maxPairs": max(int(row["memory"]["pairs"]) for row in trace)}
by_event = {row["event"]: row for row in traces["owed"]}


def answer(event, who, label):
    return next(row["answers"] for row in by_event[event]["answers"] if row["who"] == who and row["label"] == label)


def entities(event):
    return {row["name"] for row in by_event[event]["memory"]["entities"]}


assert answer("mild Ewa no", "doctors", "note-of(Ewa)") == ['"no"']
assert answer("mild Ewa hidden", "doctors", "note-of(Ewa)") == ['"hidden"']
assert "Ewa" in entities("withdraw Ewa")
assert int(by_event["withdraw Ewa"]["memory"]["pairs"]) == 0
assert answer("withdraw Ewa", "pharmacy", "to-report(Ewa)") == ["yes"]
assert answer("withdraw Ewa", "doctors", "note-of(Ewa)") == ["none"]
# Flight still retains the actual payload while this person is owed a report.
assert "żółw" in by_event["withdraw Ewa"]["saved"]
assert not by_event["report Ewa placebo"]["may"]
assert by_event["report Ewa drug"]["may"] and "Ewa" not in entities("report Ewa drug")
assert "żółw" not in by_event["report Ewa drug"]["saved"] and "Ewa" not in by_event["report Ewa drug"]["saved"]
assert answer("report Ewa drug", "board", "harm(drug)") == ["1"]
assert not by_event["confirm Adam Jan"]["may"] and by_event["confirm Beata Jan"]["may"]
assert "Jan" not in entities("withdraw Jan")
assert answer("reveal", "world", "left") == ["2"]
assert by_event["lock"]["may"] and by_event["reveal"]["may"]
summary = {"status": "PASS", "scope": "reference Company/Judge baseline only; no compiled Trial runtime",
           "sourceSha256": hashlib.sha256(Path("examples/trial.pomny").read_bytes()).hexdigest(),
           "histories": results, "scopes": json.loads((out / "demo-scopes.json").read_text())}
(out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
