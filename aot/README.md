# Pomny AOT

Current delivery: [all-example report and measurements](all-report.md).

## General compiler entry

`./pomny aot` accepts an unchanged `.pomny` source and produces both `compiled.av`
and `compiled.wasm`, plus the source, typed IR, hashes and build logs. It selects
finite maps or a source-expanded landing runtime from the language IR. There are
no filename-based compiler branches. The 33 examples in this checkout all build,
including `apart`, recursive words, future queries, numeric/text arguments and
dynamic identities. The [language inventory](language-coverage.md) describes the
coverage and the exact engine memory modes used for comparison.

Checkers, Lights, Meadow, Trial and Water use the same compiled `Company` / `Flight`
/ `Find` / `Machine.landing` path as default `Web.open`, with near distance 40.
Their numeric and text slots migrate at the same transition, and
`Room.overAloft` retires Company views and pair defaults identically. The other
28 examples use finite maps. Both paths are checked against exact default-engine
answers, refusals and retained logical memory.

```sh
rtk proxy perl -e 'alarm 3600; exec @ARGV' ./pomny aot examples/love.pomny \
  --out build/aot-all/love --aver /path/to/local/aver
```

The Aver executable must have the Wasm backend. No network is used. Without
`--exporter`, the compiler runs the build-time exporters with Aver. An offline
native exporter accelerates repeated builds:

```sh
rtk proxy perl -e 'alarm 3600; exec @ARGV' python3 aot/export_schema.py
rtk proxy perl -e 'alarm 3600; exec @ARGV' python3 aot/mapped.py --schema
rtk proxy perl -e 'alarm 3600; exec @ARGV' python3 aot/make_all_witness.py
rtk proxy perl -e 'alarm 3600; exec @ARGV' /path/to/aver compile \
  aver/aotallwitness.av --module-root aver --target rust --name all-witness \
  -o build/aot-all/witness
rtk proxy perl -e 'alarm 3600; exec @ARGV' env CARGO_NET_OFFLINE=true RUSTC_WRAPPER= \
  cargo build --offline --profile iteration --manifest-path build/aot-all/witness/Cargo.toml \
  --target-dir build/aot-all/exporter/target -j 1
rtk proxy perl -e 'alarm 3600; exec @ARGV' ./pomny aot examples/water.pomny \
  --out build/aot-all/water --aver /path/to/aver \
  --exporter build/aot-all/exporter/target/iteration/all-witness
```

All deliveries use `load`, `begin`, `may`, `whyNot`, `happen`, `answers`, `render`,
`stored`, `stat`, `argsEmpty`, and `argPush`. `load` returns immutable metadata;
`begin` returns a new session. Event IDs are listed in `manifest.json`; arguments
are `List<String>`. Refusals preserve the state. Generated modules have no host
imports and require no Pomny parser at runtime.

The mapped lowering also preserves closed-object retirement and apart numeric
and text coordinates. The landing lowering embeds the expanded immutable program
and uses the shared engine implementations of recursive fixed points, future
reachability, landing and retirement; it ships no source parser. Pair memory
preserves shared defaults and sparse exceptions in both lowerings. Scoped states
compute ordered answers on demand through the shared runtime. Updates do not run
an extra answer pass; compiler-fed fixed-point roots, compact Boolean codes and
indexes accelerate both transition and answer hot paths.

Reproduce the broad histories and measurements after compiling all sources:

```sh
rtk proxy perl -e 'alarm 3600; exec @ARGV' /path/to/aver compile aver/aotallengine.av \
  --module-root aver --target wasm-gc -o build/aot-all/engine
rtk proxy perl -e 'alarm 3600; exec @ARGV' python3 aot/check_all.py love --measure
```

Omit the program name to process all examples. The runner compares every prefix
against the engine, uses the independent history judge for short histories,
adds longer histories, runs every Wasm at stack limit 250,000, and appends completed
work to `build/aot-trial/PROGRESS.md`. `--existing` reuses reference traces.
Measurements use seven fresh processes for cold starts and five warmed event
rounds, with the same input states/events for AOT and the engine.
`--measure-only` requires an existing PASS with matching source and Wasm hashes.
It uses the first legal-play history where available, otherwise the supplied
event file or first judge history. Both update-only (`happen`) and update-plus-
answer-rendering timings are recorded, with a result consumer. Argument transfer
is outside both timed intervals.

The earlier spike commands and reports below remain available for their
exhaustive tables, symbolic audits and helper proofs. The general entry point
does not require callers to select one of those historical backends.

The original backend compiles closed, finite Boolean Pomny programs to Aver. Parsing, map derivation,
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

## Numeric maps: Snake

```sh
./pomny compile examples/snake.pomny --numeric --out aot/out/snake
"$AVER" compile aot/out/snake/compiled.av --module-root aot/out/snake \
  --target wasm-gc -o aot/out/snake
python3 aot/symbolic.py aot/out/snake
```

`aot/reproduce_next.py --aver "$AVER" --jsc "$JSC" --lake "$LAKE" --build` builds the native
CLI offline with the iteration profile, then performs emission, symbolic auditing,
reference sampling, long histories, small-stack Wasm validation, measurement and
the required verification suites sequentially. The selected Aver executable must
include the Wasm backend. Set `JSC` to a JavaScriptCore executable and `LAKE` to
the `bin/lake` inside an already installed Lean toolchain matching Aver's generated
`lean-toolchain`. Proof reproduction does not install toolchains or packages.

The numeric backend currently accepts one closed shared map, argument-free events,
constant lowered increments and integral basis coefficients. It rejects dynamic
identities, texts, separate participant state and fractional basis changes. The
state has a situation and a sparse numeric map; there are no text/entity fields.

`AotPlan` checks each numeric expression as a coefficient identity over source
sums. Generated updates compute every new slot from the **old** sparse map, remove
reset terms, add gains, apply `Machine.capLine`, then pack using the **new** threshold.
Ordinary absent slots mean zero. Relative absent slots mean threshold plus ceiling;
an explicit relative zero must remain stored. `AotStore` implements the small
runtime operations, with six universal source laws checked by the Aver proof kernel.

The independent `symbolic.py` checker parses the generated expressions and compares
them with raw final-machine data. It checks all guards, answers, reset/gain
equations, caps and packing operations without choosing numeric sample values.
Its mutation tests reject missing resets, changed gains/caps/defaults, new-state
reads and wrong packing thresholds. The delivered Wasm is checked separately:
every finite table slot, four numeric assignments per situation, and full engine
snapshots at every prefix of 16 long Snake histories. Numeric histories remain
sampling evidence; the source checker and helper proofs are not a Wasm certificate
or a checked induction over histories. See [measurements and counts](report.md).

## Flight functions: Lights Out

```sh
./pomny compile examples/lights.pomny --flight --out aot/out/lights
"$AVER" compile aot/out/lights/compiled.av --module-root aot/out/lights \
  --target wasm-gc -o aot/out/lights
python3 aot/reproduce_next.py --stage lights --aver "$AVER" --jsc "$JSC" --lake "$LAKE"
```

The flight backend compiles fact writes, permissions and answer predicates into
ordinary Aver functions. Acyclic named expressions share generated functions.
There is no rule evaluator, situation table, state-graph search or landing in the
delivered module. `load()` is an inert compatibility handle; `State` has only a
sparse fact store. An untap removes its entry. No event history is retained.

`flight_check.py` checks the generated expression grammar, acyclic call graph,
every fact write, each guard's support and each lamp answer's exact neighborhood
support. It prepares all 512 assignments to the lamps' local sets of three to five
facts. The delivered Wasm checks these against the engine, then checks 16 random
and adversarial histories at every prefix. An independent geometric lamp model
also checks every answer. Reference runs use `Flight.open(source, 0)`: landing is
disabled, and the compared facts are the nonzero entries of its one shared store.
This does not compare the memory layout of the engine's automatic landing mode.

Shared source/model proofs are reproducible with:

```sh
python3 aot/prove_store.py --aver "$AVER" --lake "$LAKE"
```

Eight laws close in Aver's proof kernel. The two sparse-write readback laws need
the independent [Lean proofs](proofs/FactStore.lean), which use the generated
definitions and existing map lemmas. Their named axiom audits exclude `sorryAx`;
the generated unsuccessful proof attempts are not used. These ten laws do not
certify the Wasm bytes or prove a complete flight/history simulation theorem.

The current flight compiler rejects dynamic entities, numeric/text families,
separate histories, recursive fixed points, future queries and closing predicates.
Water requires fixed-point compilation; Meadow requires future-query compilation.

## Scoped execution: Trial, Dance and Party

These compile unchanged to ordinary Aver functions and Wasm. Pair state uses
`Company`'s current shared column defaults, sparse exceptions and retired-pair
markers. Full results and limitations are in [the scoped report](trial-report.md).

Use a local Aver executable built with the Wasm backend:

```sh
rtk proxy perl -e 'alarm 3600; exec @ARGV' python3 aot/compile_scoped.py \
  examples/trial.pomny --out build/aot-trial/trial --aver /path/to/aver --wasm
```

This expands scopes with the compile-time Aver exporter, emits `compiled.av`,
then compiles it. Substitute `dance.pomny` or `party.pomny` for the other tested
examples. It needs no network and does not change the source program. A previously
built native exporter can accelerate expansion with
`--exporter build/aot-trial/witness/target/iteration/scope-witness`.

Reproduce the native reference harness, all three modules, 35 histories, the
lifecycle audit, source verification, small-stack checks and AOT/engine measurements:

```sh
rtk proxy perl -e 'alarm 3600; exec @ARGV' python3 aot/reproduce_scoped.py \
  --aver /path/to/aver --jsc /path/to/jsc
```

Cargo runs offline. Every subprocess has a 3,600-second limit. Revalidate existing
artifacts/traces and rerun measurements with `--existing`. Outputs and logs stay in
`build/aot-trial/`; generated directories bind the unchanged source and exported IR
with hashes. `PROGRESS.md` records each completed history. Do not delete the build
outputs if the exact measured artifacts need to be retained.

The generated API is `load() -> Company` (immutable metadata),
`begin(tables) -> Now`, `may(tables, state, event, args)`,
`whyNot(tables, state, event, args)`, `happen(tables, state, event, args)`,
`answers(tables, state)` and `render(tables, state)`. `stored(state)` serializes the
logical stores for inspection. Event numbers and labels are in `manifest.json`.
`argsEmpty` and `argPush` are convenient Wasm host adapters; Aver callers can pass
`List<String>` directly. Only the returned current state is needed to continue.
Refused attempts preserve it. Host copies and saved traces are outside forgetting.

The reference is `Company.fly(source, 0)`, with landing disabled. Exact comparison
covers ordered answers, refusal messages, facts, numbers, texts, entities,
aggregate tally, column defaults and pair retirement markers. Integers are
compared without JavaScript number rounding. The fixed-cast Judge adds independent
permission/answer checks on a subset; its quiet-answer convention and dynamic-name
limits are described in the report. Source helper laws and sampled histories do
not certify the Wasm or prove all histories.

The backend rejects `apart`, future queries, recursive rule definitions and the
older closed-object execution path. Love and Court therefore need another lowering;
they were not altered to fit this compiler. The original reference-only Trial
baseline remains available in `aot/trial_baseline.py` for comparison with the prior
stage.
