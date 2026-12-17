# General AOT delivery

This checkout contains **33**, not 36, `.pomny` files under `examples/`. All 33
unchanged programs compile through `./pomny aot` to standalone Aver and Wasm GC
modules. Their answers, refusal messages and retained stores match the selected
default-engine execution on the histories described below, including automatic
memory landing.

Checkers, Lights, Meadow, Trial and Water embed the reader-expanded program as
immutable Aver constants and execute the shared `Company` / `Flight` / `Find`
path with the default near distance of 40. Consequently `Flight.landed` calls
`Find.from` at the same transition points, `Machine.landing` migrates numeric
coordinates and text slots, and `Room.overAloft` makes the same Company-view and
pair-default retirement decisions as `Web.open`. Meadow's legal histories land
after 15--23 accepted transitions. Trial crosses from far to near at transition
79 in the long corpus and exercises text retirement and pair-default removal.
Checkers, Lights and Water remain far in the reachable long histories because
their reversible reachable graphs still exceed 40 situations; their repeated
`Find.from` decisions nevertheless match the default engine exactly.

The other 28 use the engine's finite maps, derived at build time. Their equivalent
reference path is `Company.open(source, 200000)`. The memory comparison includes situation IDs,
numeric slots (including explicit relative zeros), text slots, live and retired
objects, shared pair defaults, sparse pair exceptions, finished pairs, closed
columns and counters. Immutable program tables and Wasm heap allocation are not
part of the per-session logical memory comparison.

## Compiler

`./pomny aot SOURCE --out DIRECTORY --aver LOCAL_AVER` is the general entry point.
It uses the main reader and lowering at build time, selects a backend using the
IR and finite derivation budget, and emits `compiled.av`, `compiled.wasm`, source,
IR, hashes and logs. There are no example-name branches. `--exporter` accepts the
offline native exporter for faster builds; it is optional. Historical spike
scripts remain for their old reports, but callers no longer need to choose among
them.

Mapped expressions become functions; no `Program.Said` AST or source parser is
delivered in that backend. Numeric updates become slot assignments proved
representable by exact rational reconstruction during compilation. A generic
numeric-coordinate helper remains available for unsupported coordinate plans; no
such fallback was needed in the 33 examples or 23 supplementary fixtures. The
mapped emitter detects machines whose proved transitions all share one update
body and calls that body directly instead of generating situation/event dispatch;
this is a general IR property, not a Rows-specific branch. The
landing backend delivers neither source text nor a parser: it reconstructs the
expanded `Program`, `Lives`, `Room` and `Company` values as constants, then uses
the compiled shared engine implementation for recursive fixed points, future
queries, landing and retirement. Both backends keep Company's shared-default pair
representation.

Every delivered Wasm has zero host imports. Refused builds return a diagnostic
and do not publish partial artifacts. Main's existing language restrictions and
200,000-situation limit still apply to programs needing finite derivation; landing
future search can be exponential. The [language coverage inventory](language-coverage.md)
lists every README form and all 22 `Grammar.Expr` constructors, the six
`Program.Said` constructors, three `Program.Thing` constructors and nine
`Lives.Word` constructors. Having a lowering for each construct is not a universal
equivalence theorem or a guarantee of affordable compilation for every input.

## Validation

All delivered Wasm checks use JSC `--maxPerThreadStackUsage=250000`.

* Each example has 32 seeded histories checked against the main engine and the
  independent history-based `Judge`, plus eight 100-attempt engine histories.
  The judge histories contain 20 attempts, or seven for `apart` programs because
  the independent interleaving enumeration grows rapidly. Together with the 24
  supplied event files, this is **1,344 histories and 44,448 attempts**.
  All **24 supplied `.events` files** also pass the independent judge at every
  prefix, using their actual identities, numeric arguments and texts. Their
  256-attempt traces agree exactly with the previously generated engine traces.
* Six game/board programs also have eight 128-attempt histories biased toward
  legal moves: **6,144 attempts**, including 817 accepted Checkers moves, 927
  accepted Water edits and completed Meadow games.
* **23 supplementary language fixtures** exercise the main regression programs,
  recursive cycles and negative dependencies between strata, chained future
  queries, phases, counts and numeric Boolean conditions: **7,212 attempts**.
  Another 12 raw API attempts cover missing, extra, malformed, zero, negative and
  24-digit numeric arguments, unknown events, Unicode and answer-tag text.
* The earlier Trial corpus also passes the unified module: **21 histories,
  3,464 attempts**, including creation/retirement, identity reuse, arbitrary text
  and the 96-patient/64-doctor scale case. Its 6,144 potential pairs retain zero
  explicit pair memories and 96 shared defaults at the checked scale snapshot.
* Exhaustive public-API traversal passes for Marriage (two states/four attempts)
  and Tic-tac-toe (4,523 states/81,414 attempts). States are reached through
  `begin` and `happen`, without an unchecked state-construction API.

The history counts above total **1,738 histories and 61,280 attempts**, separately
from the 81,418 exhaustive attempts. These counts refer to corpus entries; some histories overlap. Repeated validation
and benchmark replays are not counted again. Answers are compared in order, and integer memory values are
parsed losslessly. The independent judge retains full histories and has its own
semantics; its future search uses depth four and its dynamic Company comparisons
use a fixed cast. Quiet/absent answers are compared using main's `Hunt.differ`.
The exact AOT-to-engine comparison does not make that quiet-answer adjustment.

The required final suites pass:

```text
aver verify aver/tests.av --module-root aver
  20,096 passed; 1,038 guarded skips; zero failures
aver run aver/tests.av --module-root aver
  PASS
aver run aver/hunt.av --module-root aver -- 1 100 4
  58 programs played; 42 refused; 3,120 matching steps
```

Logs and per-program hashes/results are under `build/aot-all/`; supplementary
fixtures/results are in `aot/fixtures/language/` and `build/aot-features/`.
`build/aot-trial/PROGRESS.md` records each completed example and check. All 33
programs were built twice into separate clean output roots; every `compiled.av`
and `compiled.wasm` pair is byte-identical. Wedding's Wasm hash is
`3043d73505693c6c9253b9bfc8bc62c17bc12f5f04e5c817bda45be750b5cf27`. The earlier
`same bytes=False` compared artifacts produced before and after compiler changes,
not two builds from one compiler revision. The ordinary CLI was also checked
without a native exporter, and
invalid-source/forced-backend failures were checked for clear refusal and absence
of published artifacts.

These are differential and exhaustive finite checks, not a universal theorem over
all unbounded histories, and the final modules have not been Wasm-certified.
No examples were edited. No commits, stash, network access or credential reads
were used. This work started from the author's local AOT commit `a4930c5`; the
changes described here remain uncommitted in the `aot` worktree.

## Measurements

Measured on macOS 27.0 with the system JavaScriptCore and local Aver 0.40.0-dev.
All runs use stack limit 250,000. The generic interpreter Wasm is
594,744 bytes. Cold time is the median of seven fresh JSC
processes and includes Wasm compile, instantiate, load and begin. File reading,
process launch and source transfer are excluded. Both sides use the reference
engine selected by default `Web.open`: the scoped comparison calls the equivalent
`Company.fly(source, 40)` path, and the mapped comparison calls the equivalent
finite `Company.open(source, 200000)` path, avoiding a second selector pass.

Event timings are medians of five warmed rounds over the same prepared input
states and arguments. The runner uses the first legal-play history where present,
otherwise the supplied event file or first judge history. Update time measures
`happen` plus a result consumer. The final column adds answer rendering inside
Wasm. Argument transfer and JavaScript decoding are excluded; returned results
remain observable in a bounded ring. The final measurements ran sequentially
after validation/build jobs finished. Samples and corpus paths are preserved in
`build/aot-all/final-results.json` and each program's `checks.json`.

Scoped AOT state caches ordered answers after `begin` and every `happen`, so its
update time includes answer computation and the final column adds only the public
answer/render path. The event-plus-answer column is the end-to-end comparison.
Cold starts are faster in 32/33 cases;
event-plus-answer medians are faster in 30/33. Small timing differences
should not be treated as robust speedups.

In every timing pair, **AOT / engine**. “Yes” means compiled and checked against
the default engine, including exact automatic-landing memory where applicable.

| Example | AOT | Wasm bytes | Cold ms | Update µs | Update + answers µs |
|---|---|---:|---:|---:|---:|
| bank | Yes | 163,100 | 3.969 / 47.197 | 0.826 / 1.295 | 11.288 / 11.808 |
| bills | Yes | 156,409 | 3.268 / 31.624 | 11.571 / 13.549 | 32.075 / 33.102 |
| boxes | Yes | 148,028 | 2.287 / 28.247 | 0.837 / 0.869 | 11.016 / 10.671 |
| cards | Yes | 157,621 | 3.911 / 41.117 | 0.424 / 0.533 | 27.708 / 30.321 |
| chat | Yes | 252,422 | 5.793 / 321.184 | 0.526 / 0.550 | 20.768 / 23.226 |
| chat_offline | Yes | 190,857 | 4.518 / 1,067.087 | 0.922 / 0.933 | 20.940 / 23.543 |
| checkers | Yes | 1,452,134 | 173.980 / 844.731 | 100,635.972 / 104,059.260 | 98,344.263 / 103,972.400 |
| coffee | Yes | 145,560 | 1.908 / 8.575 | 0.552 / 0.678 | 3.491 / 3.714 |
| court | Yes | 162,540 | 3.259 / 111.929 | 0.601 / 0.783 | 6.821 / 7.435 |
| dance | Yes | 150,491 | 3.364 / 31.632 | 9.061 / 10.470 | 30.559 / 33.173 |
| door | Yes | 341,493 | 6.251 / 41.862 | 0.855 / 3.381 | 20.822 / 24.203 |
| flight | Yes | 144,419 | 1.931 / 11.463 | 0.601 / 0.720 | 10.192 / 10.537 |
| fridge | Yes | 137,681 | 2.561 / 19.207 | 0.330 / 0.429 | 5.705 / 6.059 |
| grammar | Yes | 140,931 | 3.148 / 24.297 | 0.867 / 1.076 | 18.407 / 19.305 |
| letter | Yes | 135,358 | 2.080 / 19.506 | 0.510 / 0.590 | 2.059 / 2.205 |
| lights | Yes | 434,355 | 19.166 / 73.907 | 619.959 / 658.094 | 691.659 / 740.553 |
| love | Yes | 740,566 | 11.717 / 547.433 | 2.974 / 1.229 | 42.151 / 42.894 |
| marriage | Yes | 132,690 | 1.910 / 9.229 | 0.372 / 0.469 | 3.624 / 3.871 |
| meadow | Yes | 516,464 | 19.361 / 50.424 | 622.678 / 567.706 | 1,283.616 / 1,281.094 |
| merge | Yes | 137,113 | 2.580 / 19.452 | 0.385 / 0.483 | 6.788 / 7.136 |
| party | Yes | 147,751 | 2.026 / 13.807 | 0.710 / 0.837 | 9.352 / 9.618 |
| purse | Yes | 148,422 | 2.203 / 13.111 | 0.956 / 1.593 | 6.947 / 7.540 |
| purse_shared_safely | Yes | 153,701 | 2.122 / 14.584 | 0.897 / 3.465 | 13.766 / 16.097 |
| robot | Yes | 171,870 | 4.386 / 34.969 | 0.558 / 0.720 | 6.311 / 6.651 |
| route | Yes | 253,258 | 5.656 / 51.938 | 0.858 / 0.883 | 7.096 / 7.449 |
| rows | Yes | 2,958,175 | 32.572 / 719.166 | 0.655 / 0.657 | 23.685 / 25.255 |
| servers | Yes | 159,320 | 3.192 / 23.774 | 1.089 / 1.754 | 13.378 / 14.554 |
| shopping | Yes | 160,320 | 3.853 / 46.086 | 0.642 / 0.863 | 14.453 / 16.377 |
| snake | Yes | 4,585,081 | 75.676 / 514.344 | 16.292 / 623.416 | 976.376 / 1,490.022 |
| tictactoe | Yes | 2,662,150 | 36.138 / 5,196.958 | 0.229 / 0.248 | 69.919 / 80.816 |
| trial | Yes | 502,870 | 31.948 / 102.382 | 4,572.690 / 4,740.981 | 4,495.481 / 4,797.012 |
| water | Yes | 610,838 | 61.190 / 54.027 | 14,962.341 / 14,677.981 | 15,973.540 / 15,185.930 |
| wedding | Yes | 136,465 | 2.110 / 19.248 | 0.300 / 0.334 | 11.834 / 12.021 |
