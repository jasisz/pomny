#!/usr/bin/env python3
"""Offline, sequential reproduction. Outputs are ignored under aot/out/. Never pushes."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

parser = argparse.ArgumentParser()
parser.add_argument("--aver", default=os.environ.get("AVER", "aver"))
parser.add_argument("--certifier", help="Optional aver-cert executable; checks the marriage package")
parser.add_argument("--skip-verify", action="store_true", help="Skip the two repository verification suites")
args = parser.parse_args()
root = Path(__file__).resolve().parent.parent
os.chdir(root)
env = dict(os.environ, AVER=args.aver, CARGO_NET_OFFLINE="true", RUSTC_WRAPPER="", AVER_CERT_BUILD_JOBS="1")


def run(command, log=None):
    print("+", " ".join(map(str, command)), flush=True)
    if log:
        with open(log, "w") as stream:
            subprocess.run(command, env=env, stdout=stream, stderr=subprocess.STDOUT, check=True)
    else:
        subprocess.run(command, env=env, check=True)


Path("aot/out").mkdir(parents=True, exist_ok=True)
if not args.skip_verify:
    for module in ["pomny", "tests"]:
        run([args.aver, "verify", f"aver/{module}.av", "--module-root", "aver", "-j", "1"], f"aot/out/verify-{module}.log")
run(["./pomny", "build"], "aot/out/native-build.log")
for name, source in [("marriage", "examples/marriage.pomny"), ("tictactoe", "examples/tictactoe.pomny"), ("split", "aot/fixtures/split.pomny")]:
    out = f"aot/out/{name}"
    run(["./pomny", "compile", source, "--out", out])
    flags = ["--certify", "--examples"] if name == "marriage" else []
    run([args.aver, "compile", f"{out}/compiled.av", "--module-root", out, "--target", "wasm-gc", *flags, "-o", out])
    run([sys.executable, "aot/measure.py", out])
    if name == "marriage" and args.certifier:
        run([args.certifier, "verify", f"{out}/compiled.wasm", f"{out}/cert"], f"{out}/certification.log")
run([args.aver, "compile", "aot/probes/indexing.av", "--target", "wasm-gc", "--certify", "-o", "aot/out/indexing"])
