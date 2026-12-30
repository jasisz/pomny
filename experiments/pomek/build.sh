#!/bin/sh
# Pomek as one page: docs/pomek/index.html
set -e
cd "$(dirname "$0")/../.."
aver=${AVER:-aver}
out=build/pomek
./pomny compile experiments/pomek/pomek.pomny --out $out
cp experiments/pomek/egg.av experiments/pomek/sprites.av $out/
"$aver" compile $out/egg.av --module-root $out --target wasm-gc --optimize size -o $out/wasm
mkdir -p docs/pomek
{
  sed '/"WASM"/,$d' experiments/pomek/page.html
  printf 'const wasm="'
  base64 < $out/wasm/egg.optimized.wasm | tr -d '\n'
  sed -n '/"WASM"/,$p' experiments/pomek/page.html | sed '1s/^const wasm="WASM//'
} > docs/pomek/index.html
