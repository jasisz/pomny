#!/usr/bin/env python3
"""Gate helper laws with the Aver kernel and independent, axiom-audited Lean proofs.

Pass an already installed lake binary. The generated project has no package
dependencies, and this script never installs a toolchain or downloads a package.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--aver", default=os.environ.get("AVER", "aver"))
parser.add_argument("--lake", default=os.environ.get("LAKE"), required=os.environ.get("LAKE") is None)
parser.add_argument("--out", type=Path, default=Path("aot/out/store-proofs"))
args = parser.parse_args()
root = Path(__file__).resolve().parent.parent
os.chdir(root)
out = args.out.resolve()
out.mkdir(parents=True, exist_ok=True)
lake = Path(args.lake).expanduser().resolve()
assert lake.is_file(), "--lake must name an installed executable"
assert lake.parent.joinpath("lean").is_file(), "use the installed toolchain's lake, not an installer shim"
assert lake.parent.parent.joinpath("lib", "lean").is_dir(), "--lake must be inside an installed Lean toolchain"
env = dict(os.environ, LEAN_NUM_THREADS="1")
common = [args.aver, "proof", "aver/aotstore.av", "--module-root", "aver"]
result = subprocess.run([*common, "--backend", "aver", "--check-json", "-o", str(out / "aver")], capture_output=True, text=True, env=env)
(out / "aver.log").write_text(result.stdout + result.stderr)
data = json.loads(result.stdout)
closed = {name for name, how in data["closed_by"].items() if how == "steps"}
needed = {"clip.exact", "clip.saturation", "read.ordinaryDefault", "read.relativeDefault", "relative.omittedAbove", "relative.retainedBelow", "choose.selected", "choose.omitted"}
assert needed <= closed, "a previously proved helper law is open"
open_laws = set(data["closed_by"]) - closed
assert open_laws <= {"fact.written", "fact.other"} and result.returncode in (0, 1)
assert not data["steps_rejected"]
assert data["universal_laws"] == len(closed) and data["open_laws"] == len(open_laws)
project = out / "lean"
with (out / "lean-export.log").open("w") as log:
    subprocess.run([*common, "-o", str(project)], stdout=log, stderr=subprocess.STDOUT, env=env, check=True)
assert "require " not in (project / "lakefile.lean").read_text(), "proof must remain dependency-free"
shutil.copyfile(root / "aot/proofs/FactStore.lean", project / "FactStore.lean")
with (out / "lean-build.log").open("w") as log:
    subprocess.run([str(lake), "build"], cwd=project, stdout=log, stderr=subprocess.STDOUT, env=env, check=True)
proof = subprocess.run([str(lake), "env", "lean", "FactStore.lean"], cwd=project, capture_output=True, text=True, env=env, check=True)
(out / "fact-proof.log").write_text(proof.stdout + proof.stderr)
audits = dict(re.findall(r"'(factWritten|factOther)' depends on axioms: \[([^]]*)\]", proof.stdout))
assert set(audits) == {"factWritten", "factOther"}, "both named proofs need an axiom audit"
for name, axioms in audits.items():
    assert {a.strip() for a in axioms.split(",") if a.strip()} <= {"propext", "Classical.choice", "Quot.sound"}, (name, axioms)
summary = {"status": "PASS", "averKernelLaws": sorted(closed), "leanLaws": sorted(audits), "leanAxioms": audits,
           "sourceSha256": hashlib.sha256(Path("aver/aotstore.av").read_bytes()).hexdigest(),
           "modelSha256": hashlib.sha256((project / "AotStore.lean").read_bytes()).hexdigest(),
           "scope": "source/model laws only; no Wasm source bridge or history theorem"}
(out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
