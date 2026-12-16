#!/usr/bin/env python3
"""Sequential small-stack validation and measurements for numeric/flight delivery."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import statistics
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument("out", type=Path)
parser.add_argument("--jsc", default=os.environ.get("JSC", "jsc"))
args = parser.parse_args()
out = args.out.resolve()


def run(mode=None):
    command = [args.jsc, "--maxPerThreadStackUsage=250000", str(Path(__file__).with_name("validate_next.js")), "--", str(out)]
    if mode:
        command.append(mode)
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    if data.get("status") == "FAIL" or (mode is None and data.get("status") != "PASS"):
        raise RuntimeError(result.stdout)
    return data


report = run()
report["coldSamples"] = [run("cold")["cold"] for _ in range(7)]
report["coldMedianMs"] = statistics.median(s["totalMs"] for s in report["coldSamples"])
for name in ["event", "accepted", "refused"]:
    report[name + "MedianNs"] = statistics.median(report[name + "Ns"])
modules = {"Compiled": "compiled.av", "AotStore": "aotstore.av", "AotTables": "aottables.av", "Numeric": "numeric.av", "MemoryJson": "memoryjson.av"}
for name, filename in modules.items():
    text = (out / filename).read_text()
    deps = re.search(r"depends\s*\[([^]]*)\]", text)
    assert deps is None or all(d.strip() in modules for d in deps[1].split(",") if d.strip()), "engine dependency in delivery"
source = (out / "compiled.av").read_text()
chunks = re.findall(r"Vector\.fromList\(\[([0-9,]*)\]\)", source)
lengths = [len(c.split(",")) if c else 0 for c in chunks]
assert max(lengths, default=0) <= 64
report["tableWordBytes"] = sum(lengths) * 8
report["largestTableLiteral"] = max(lengths, default=0)
report["dependencyModules"] = list(modules)
report["artifacts"] = {p.name: {"bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                       for p in (out / name for name in [*modules.values(), "compiled.wasm", "reference.json", "manifest.json", "source.pomny"])}
report["host"] = {"stackBytes": 250000, "machine": os.uname().machine, "system": os.uname().release}
(out / "results.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps({k: report[k] for k in ["status", "finiteAttempts", "numericSampleAttempts", "localFactAttempts", "historyAttempts", "allowed", "refused", "tableWordBytes", "coldMedianMs", "eventMedianNs", "acceptedMedianNs", "refusedMedianNs"]}, indent=2))
