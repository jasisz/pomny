# Pomny AOT spike

This compiles closed, finite Boolean Pomny programs to Aver. Parsing, map derivation,
future-query evaluation and minimisation run at compile time. The delivered module
depends only on `AotTables` and `MemoryJson`, and its Wasm has no host imports.

```sh
export AVER=/path/to/aver
# Optional, much faster for deriving larger maps; uses the existing native CLI.
CARGO_NET_OFFLINE=true RUSTC_WRAPPER= ./pomny build
./pomny compile examples/marriage.pomny --out aot/out/marriage
"$AVER" compile aot/out/marriage/compiled.av --module-root aot/out/marriage \
  --target wasm-gc --certify --examples -o aot/out/marriage
python3 aot/measure.py aot/out/marriage

./pomny compile examples/tictactoe.pomny --out aot/out/tictactoe
"$AVER" compile aot/out/tictactoe/compiled.av --module-root aot/out/tictactoe \
  --target wasm-gc -o aot/out/tictactoe
python3 aot/measure.py aot/out/tictactoe
```

`aot/reproduce.py --aver /path/to/aver` runs verification, native compilation,
emission, Wasm compilation and validation sequentially, with Cargo offline.
An optional `--certifier /path/to/aver-cert` checks the marriage package. All
generated output is under `aot/out/`, ignored by the existing `out/` gitignore rule.
`JSC` can select a JavaScriptCore executable. Every measurement uses
`--maxPerThreadStackUsage=250000`.

## Runtime and tables

Call `load()` once and keep its immutable `Tables` separate from each session's
`State`. Call `start()`, then `may(tables, state, event)`,
`happen(tables, state, event)` and `answers(tables, state)`. Event numbers and
labels are in `manifest.json`. A refused attempt returns the old state.
`view` is a JSON presentation of `answers`; `state` and `partN` expose the
correspondence for validation and host storage.

`State.At(Int, ...)` has exactly one situation identifier per independent part.
There are no numeric, text, history or entity fields in this subset. The tables
store targets plus one (zero means refusal), three 16-bit cells per 48-bit word;
answer tags occupy twelve 4-bit lanes per word. Words are grouped into 64-word
Vector chunks, dispatched in groups of 32 chunks. Initialization uses sequential
tail calls; no literal contains more than 64 table elements. No table is rebuilt
by `start`, `may`, `happen` or `answers`.

The supported answer alphabet distinguishes absent questions, `no`, `yes`, both
Boolean orders, `hidden`, and `none`. Unsupported answers, numeric/text arguments,
dynamic entities, `apart`, oversized parts and ambiguous question ownership are
rejected. There is no flight fallback. The general derivation limit is 200,000
situations per part; the output encoding requires fewer than 65,535.

## What is checked

`AotData` extracts transitions and answer tags directly from the final machine's
spots. It separately emits `reference.json` by calling `Machine.may`,
`Machine.happen` and `Machine.answers` for every situation and every event attempt.
`Board.begin` and `Board.answers` supply the initial correspondence and answers.
The relation is equality of each generated situation ID with its reference
`Memory.at`, with the reference's other fields empty.

`validate.js` compares the actual delivered Wasm's permissions, successors and
answers before and after **every** event attempt, including refusals. It also
checks initialization, reachability, invalid events, independent parts, resets,
long play and terminal forgetting. It refuses products above 200,000 states.
`results.json` contains hashes, measurements and complete play traces. See
[the measured report](report.md) for timing definitions and the distinction
between table payload bytes and GC heap usage.

## Certification boundary

Run `aver-cert verify aot/out/marriage/compiled.wasm aot/out/marriage/cert` to check
the exact bytes. The measured package credits four helpers and three source laws;
two laws have source bridges. Required API credit is **0/5** for `start`, `load`,
`may`, `happen`, `answers`. Aver declines the special state representation,
indexed operations and some initialization plans; [the report](report.md) names
the concrete blockers. Aver was not modified. Translation validation does not
prove parsing, earlier map construction or an unbounded history theorem.

**Honest claim:** These Pomny programs were compiled ahead of time into Aver
modules retaining only situation identifiers, and every delivered finite-table
situation and event attempt was checked against the Pomny reference machine.

The next step is to admit the actual state/indexed-table representation and its
source bridges in Aver, then connect the finite correspondence check to a reusable
induction over event histories. That is a further theorem, not a claim of this spike.
