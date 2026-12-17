#!/usr/bin/env python3
"""Offline, sequential reproduction of Snake or Lights. Outputs stay under out/."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

parser = argparse.ArgumentParser()
parser.add_argument("--aver", default=os.environ.get("AVER", "aver"))
parser.add_argument("--native", default="build/native/target/iteration/pomny")
parser.add_argument("--jsc", default=os.environ.get("JSC", "jsc"))
parser.add_argument("--lake", default=os.environ.get("LAKE"), required=os.environ.get("LAKE") is None)
parser.add_argument("--stage", choices=["snake", "lights"], default="snake")
parser.add_argument("--resume-from", help="Resume at a previously failed step label; prior artifacts must exist")
parser.add_argument("--build", action="store_true", help="Build the native CLI offline with the iteration profile")
args = parser.parse_args()
root = Path(__file__).resolve().parent.parent
os.chdir(root)
env = dict(os.environ, CARGO_NET_OFFLINE="true", RUSTC_WRAPPER="")
Path("aot/out").mkdir(parents=True, exist_ok=True)
timing_path = Path(f"aot/out/{args.stage}/timings.json")
timings = json.loads(timing_path.read_text()) if args.resume_from and timing_path.exists() else {}


def run(label, command):
    if args.resume_from and label != args.resume_from:
        return
    args.resume_from = None
    print(label, flush=True)
    started = time.perf_counter()
    with open(f"aot/out/{label}.log", "w") as stream:
        subprocess.run(command, env=env, stdout=stream, stderr=subprocess.STDOUT, check=True)
    timings[label] = time.perf_counter() - started


if args.build:
    run("native-emit", [args.aver, "compile", "aver/pomny.av", "--module-root", "aver", "--target", "rust", "--name", "pomny", "-o", "build/native"])
    run("native-build", ["cargo", "build", "--offline", "--profile", "iteration", "--manifest-path", "build/native/Cargo.toml", "--target-dir", "build/native/target", "-j", "1"])
name = args.stage
out = f"aot/out/{name}"
flag = "--numeric" if name == "snake" else "--flight"
run(f"{name}-emission", [args.native, "compile", f"examples/{name}.pomny", flag, "--out", out])
if name == "snake":
    run("symbolic-validator-tests", [sys.executable, "aot/test_symbolic.py"])
    run("snake-symbolic", [sys.executable, "aot/symbolic.py", out])
    run("snake-stories", [sys.executable, "aot/stories.py", out])
    run("snake-samples", [args.native, "aot-samples", "examples/snake.pomny", "--out", out])
    run("snake-histories", [args.native, "aot-witness", "examples/snake.pomny", "--events", f"{out}/histories.txt", "--out", out])
else:
    run("lights-structure", [sys.executable, "aot/flight_check.py", out])
    run("lights-samples", [args.native, "aot-flight-samples", "examples/lights.pomny", "--cases", f"{out}/cases.txt", "--out", out])
    run("lights-histories", [args.native, "aot-flight-witness", "examples/lights.pomny", "--events", f"{out}/histories.txt", "--out", out])
run(f"{name}-wasm", [args.aver, "compile", f"{out}/compiled.av", "--module-root", out, "--target", "wasm-gc", "-o", out])
run(f"{name}-measure", [sys.executable, "aot/measure_next.py", out, "--jsc", args.jsc])
for label, module, module_root in [(f"{name}-generated", f"{out}/compiled.av", out), (f"{name}-pomny", "aver/pomny.av", "aver"), (f"{name}-tests", "aver/tests.av", "aver")]:
    run("verify-" + label, [args.aver, "verify", module, "--module-root", module_root, "-j", "1"])
run("store-proofs", [sys.executable, "aot/prove_store.py", "--aver", args.aver, "--lake", args.lake])
if args.resume_from:
    parser.error("unknown resume label: " + args.resume_from)
Path(f"{out}/timings.json").write_text(json.dumps(timings, indent=2) + "\n")
print(f"{name} complete; results and verification logs are under aot/out.")
