#!/usr/bin/env python3
"""Validate emitted Wasm and record sizes, hashes, fresh-process cold starts and play traces."""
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
parser.add_argument("--jsc", default=os.environ.get("JSC", "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"))
args = parser.parse_args()
root = Path(__file__).resolve().parent.parent
out = args.out.resolve()


def run(mode=None):
    cmd = [args.jsc, "--maxPerThreadStackUsage=250000", str(root / "aot/validate.js"), "--", str(out)]
    if mode:
        cmd.append(mode)
    result = subprocess.run(cmd, check=True, capture_output=True, text=True)
    # Some JSC releases return zero even after quit(1); require the JSON success marker.
    data = json.loads(result.stdout)
    if (mode is None and data.get("status") != "PASS") or data.get("status") == "FAIL":
        raise RuntimeError(result.stdout)
    return data


report = run()
report["coldSamples"] = [run("cold")["cold"] for _ in range(7)]
report["coldMedianMs"] = statistics.median(s["totalMs"] for s in report["coldSamples"])
report["eventMedianNs"] = statistics.median(report["eventNs"])
meta = json.loads((out / "manifest.json").read_text())
source = (out / "compiled.av").read_text()
chunks = re.findall(r"Vector\.fromList\(\[([0-9,]*)\]\)", source)
lengths = [len(c.split(",")) if c else 0 for c in chunks]
assert max(lengths, default=0) <= 64, "oversized table literal"
words = sum(p["transitionWords"] + p["answerWords"] for p in meta["parts"])
assert sum(lengths) == words, "literal payload differs from the declared table size"
report["largestTableLiteral"] = max(lengths, default=0)
modules = {"Compiled": "compiled.av", "AotTables": "aottables.av", "MemoryJson": "memoryjson.av"}
for name, filename in modules.items():
    text = (out / filename).read_text()
    deps = re.search(r"depends\s*\[([^]]*)\]", text)
    assert deps is not None, "missing explicit dependency boundary"
    assert all(d.strip() in modules for d in deps[1].split(",") if d.strip()), "unexpected engine dependency"
report["dependencyModules"] = list(modules)
report["tableWordBytes"] = sum(p["transitionWords"] + p["answerWords"] for p in meta["parts"]) * 8
report["tableEncodingBytes"] = sum(p["transitionWords"] + p["answerWords"] for p in meta["parts"]) * 6
report["tableByteScope"] = "logical word values only; excludes boxed Int carriers, Vector references/headers and temporary lists; six-byte encoding is a payload bit count, not a separately delivered file"
report["artifacts"] = {
    name: {"bytes": (out / name).stat().st_size, "sha256": hashlib.sha256((out / name).read_bytes()).hexdigest()}
    for name in ["source.pomny", "compiled.av", "aottables.av", "memoryjson.av", "compiled.wasm", "reference.json", "manifest.json"]
}
report["host"] = {"jsc": args.jsc, "stackBytes": 250000, "machine": os.uname().machine, "system": os.uname().release}
(out / "results.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps({k: report[k] for k in ["status", "situations", "attempts", "allowed", "refused", "invalidAttempts", "tableWordBytes", "tableEncodingBytes", "coldMedianMs", "eventMedianNs"]}, indent=2))
print("Artifacts, hashes, measurements and complete play traces:", out / "results.json")
