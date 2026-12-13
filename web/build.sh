#!/bin/sh
# Compiles the engine to WebAssembly and puts it into docs/index.html. Needs aver in PATH, or AVER=path/to/aver.
set -e
cd "$(dirname "$0")/.."
aver=${AVER:-aver}
"$aver" compile aver/web.av --module-root aver --target wasm-gc --optimize size -o build
"$aver" run aver/page.av --module-root aver -- build/web.optimized.wasm
