# General AOT delivery

This checkout contains **33**, not 36, `.pomny` files under `examples/`. All 33
unchanged programs compile through `./pomny aot` to standalone Aver and Wasm GC
modules. Their answers, refusal messages and retained stores match the selected
default-engine execution on the histories described below, including automatic
memory landing.

Checkers, Lights, Meadow, Trial and Water encode the reader-expanded program as
one compact module-level byte graph and execute the shared `Company` / `Flight` /
`Find` path with the default near distance of 40. Consequently `Flight.landed` calls
`Find.from` at the same transition points, `Machine.landing` migrates numeric
coordinates and text slots, and `Room.overAloft` makes the same Company-view and
pair-default retirement decisions as `Web.open`. Meadow's legal histories land
after 15--23 accepted transitions. Trial crosses from far to near at transition
79 in the long corpus and exercises text retirement and pair-default removal.
Checkers, Lights and Water remain far in the reachable long histories because
their reversible reachable graphs still exceed 40 situations; their repeated
`Find.from` decisions nevertheless match the default engine exactly.

The other 28 use the engine's finite maps, derived at build time and encoded as
module-level byte tables. Their equivalent reference path is
`Company.open(source, 200000)`. The memory comparison includes situation IDs,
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
delivered in that backend. Numeric updates become compact plans proved
representable by exact rational reconstruction during compilation. A generic
numeric-coordinate helper remains available for unsupported coordinate plans; no
such fallback was needed in the 33 examples or 23 supplementary fixtures. The
mapped emitter detects machines whose proved transitions all share one update
body and calls that body directly instead of generating situation/event dispatch;
this is a general IR property, not a Rows-specific branch.

Every mapped table is a module-level `Bytes = String.toUtf8("...")` binding.
Transition targets use fixed-width base-128 digits. Arbitrary binary tables use
one seven-bit source character per low byte plus a packed high-bit plane, so the
Aver source survives UTF-8 one-to-one. Quotes, backslashes, braces and named
controls use Aver's literal escapes. `AotBytes` reads the payload with `Bytes.get`.
Sparse detail records avoid a dense offset table when there are at most 16
exceptions; Rows has only two. At `load`, the payload is decoded once into the
engine's native `Machine.World`, `Machine.Spot`, numeric-layout and bounds
vectors. Hot transitions and answers therefore use ordinary compiled objects;
the shipped representation remains data, not thousands of list-construction
instructions.

The landing backend similarly interns the expanded `Program`, `Lives`, `Room`
and `Company` graph into fixed-width 24-bit records and reconstructs it once.
It delivers neither source text nor a parser. Recursive fixed points, future
queries, exact landing and retirement continue to use the shared semantics.
Compiler-fed fields are optional: decoded programs carry direct act/button
vectors, bounded one-past Boolean bytecode, fixed-point root vectors and Company
route tables; ordinary engine-parsed programs leave those fields empty and use
the same functions' original fallbacks. When `Machine.finished` creates a finite
landed machine, it creates one dense state-by-event step vector. `Machine.may`
and `Machine.happenAllowed` then read that vector instead of searching a spot's
step list. No per-program copy of Company, Flight, Machine or Lives is generated.
Both backends keep Company's shared-default pair representation.

## Shared landed-runtime performance

An accepted no-view event now checks permission once. `Company.happenAlone`
calls `Room.tryHappen`; after one `Flight.may` / `Machine.may`, the shared
`Flight.happenAllowed` path calls `Lives.stepAllowed` and
`Machine.happenAllowed`. The old path checked the same condition again in both
`Lives.step` and `Machine.happen`. A refusal returns `Option.None` without
allocating a replacement `Company.Now`. Company events with views likewise find
the call, deciding memory and counts once rather than reconstructing them through
`whyNot` and update separately. Answers are computed only when requested; an
update no longer performs an eager answer pass.

The per-event profile explains the remaining costs:

* Checkers' timed 20-event trace is entirely refused. Each attempt performs one
  `Room.tryHappen -> Flight.may -> Machine.may` chain and zero source updates,
  `Find.from` calls or answer passes. This is why update fell from the old
  20.5 us result to 0.187 us.
* Each accepted Far event in Lights, Meadow and Water performs one permission
  check, one `Lives.stepAllowed`, one `Machine.happenAllowed`, and one bounded
  `Find.from`. While the reachable map is still larger than the near limit,
  `Find.from` stops after discovering the 41st situation; the fallback then
  performs one `Lives.showsMade`, future calculation and `Machine.glance`.
  Meadow's three accepted demo rows took 0.98--1.22 ms AOT versus
  1.20--1.73 ms engine; its one refusal took about 0.00055 ms. After Meadow
  lands, the same shared path performs dense-vector permission/update lookups.
* Trial's heaviest rows still have 15--17 Company cell memories, of which
  11--12 are Far at the expensive points. `lock` took 22.3 ms AOT versus
  30.9 ms engine, `close` 13.2 versus 16.2 ms, and the heaviest `confirm`
  6.24 versus 7.30 ms. The work is repeated bounded `Find.from` over those
  live views until their normal `Machine.landing` transition; landed views then
  use the shared dense vector.
* Water evaluates 486 selectors per explored world. Eighty-one fixed-point roots
  share one 81-line definition graph. `Lives.fixedAll` solves all roots once per
  world and the question-root vector reads those results; this is the inherent
  part of Water's growing 1.18--21.09 ms per-event demo profile. Answer rendering
  remains about 0.61--0.68 ms. The decoder also caches the shared definition
  vector by byte offset, so cold load constructs it once rather than 81 times.

The final aggregate rows below show all five scoped programs faster than the
fresh default engine for cold start, update, and update plus answers. The largest
remaining semantic work is Water's fixed point, Meadow's future reachability,
and Trial's multiple still-Far Company views; none is replaced by generated
example-specific engine code.

Every delivered Wasm has zero host imports. Refused builds return a diagnostic
and do not publish partial artifacts. Main's existing language restrictions and
200,000-situation limit still apply to programs needing finite derivation; landing
future search can be exponential. The [language coverage inventory](language-coverage.md)
lists every README form and all 22 `Grammar.Expr` constructors, the six
`Program.Said` constructors, three `Program.Thing` constructors and nine
`Lives.Word` constructors. Having a lowering for each construct is not a universal
equivalence theorem or a guarantee of affordable compilation for every input.

## Compact size results

The requested large-table programs no longer contain generated integer-list
tables. Raw bytes below are the compiler's binary payload before the seven-bit
UTF-8 transport; total Wasm also includes the common runtime, types, exported API
and compiled predicates.

| Example | Raw table/graph | Wasm before | Wasm after | Cold ms before / after |
|---|---:|---:|---:|---:|
| tictactoe | 357,883 | 2,662,150 | 550,337 | 36.138 / 29.316 |
| snake | 346,133 | 4,585,081 | 900,535 | 75.676 / 33.333 |
| rows | 174,685 | 2,958,175 | 366,956 | 32.572 / 18.242 |
| checkers | 170,910 | 1,452,134 | 604,799 | 173.980 / 179.749 |

Rows' final object sections are 141,817 bytes of code and 197,910 bytes of data;
Checkers' are 287,946 and 223,940 bytes respectively. `wasm-tools print` shows
`array.new_data` for the module-level byte bindings. Thus the large payload is
in passive data segments and is not embedded as instruction sequences. The
remaining difference from raw payload is executable runtime/type/API code;
Snake additionally has 209 compiled expression predicates, and Checkers carries
the flight, landing and Company retirement runtime. Checkers' transported graph
now also includes the general indexes used by the shared runtime; its total Wasm
still falls by 58.4%.

## Validation

All delivered Wasm checks use JSC `--maxPerThreadStackUsage=250000`.

* Each example has 32 seeded histories checked against the main engine and the
  independent history-based `Judge`, plus eight 100-attempt engine histories.
  The judge histories contain 20 attempts, or seven for `apart` programs because
  the independent interleaving enumeration grows rapidly. Together with the 24
  supplied event files, this is **1,344 histories and 44,448 attempts**.
  All **24 supplied `.events` files** also pass the independent judge at every
  prefix, using their actual identities, numeric arguments and texts.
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
  20,122 passed; 1,038 guarded skips; zero failures
aver run aver/tests.av --module-root aver
  PASS
aver run aver/hunt.av --module-root aver -- 1 100 4
  58 programs played; 42 refused; 3,120 matching steps
```

Logs and per-program hashes/results are under `build/aot-final4/`; supplementary
fixtures/results are in `aot/fixtures/language/` and
`build/aot-final4-features/`.
`build/aot-trial/PROGRESS.md` records each completed example and check. All 33
programs were built twice into `build/aot-final4` and
`build/aot-final4-repeat`; every `compiled.av` and `compiled.wasm` pair is
byte-identical. Wedding's final Wasm hash is
`bfc78efd549a81905c109e89982e7a525af6128407cfdd0d762b02669391e378`. The earlier
`same bytes=False` compared artifacts produced before and after compiler changes,
not two builds from one compiler revision.

These are differential and exhaustive finite checks, not a universal theorem over
all unbounded histories, and the final modules have not been Wasm-certified.
No examples were edited. No commits, stash, network access or credential reads
were used. This stage started from the author's local AOT commit `5641845`; the
changes described here remain uncommitted in the `aot` worktree.

## Measurements

Measured on macOS 27.0 with the system JavaScriptCore and local Aver 0.40.0-dev.
All runs use stack limit 250,000. The generic interpreter Wasm is
611,073 bytes. Cold time is the median of seven fresh JSC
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
`build/aot-final4/final-results.json` and each program's `checks.json`.

Scoped AOT state computes answers on demand through the shared runtime. Its
update path performs no extra answer pass; the final column is the end-to-end
update plus public answer/render comparison.
Cold starts are faster in 33/33 cases;
event-plus-answer medians are faster in 20/33. Small timing differences
should not be treated as robust speedups.

In every timing pair, **AOT / engine**. “Yes” means compiled and checked against
the default engine, including exact automatic-landing memory where applicable.

| Example | AOT | Wasm bytes | Cold ms | Update µs | Update + answers µs |
|---|---|---:|---:|---:|---:|
| bank | Yes | 195,150 | 3.573 / 25.437 | 1.539 / 1.045 | 9.403 / 9.054 |
| bills | Yes | 195,026 | 3.759 / 18.191 | 7.801 / 8.421 | 24.485 / 24.415 |
| boxes | Yes | 188,295 | 2.707 / 13.312 | 0.953 / 0.732 | 7.923 / 7.758 |
| cards | Yes | 163,990 | 3.234 / 26.788 | 0.222 / 0.401 | 22.976 / 23.893 |
| chat | Yes | 203,380 | 7.008 / 244.322 | 0.290 / 0.447 | 17.120 / 18.479 |
| chat_offline | Yes | 196,212 | 4.505 / 801.316 | 1.313 / 0.729 | 17.359 / 17.798 |
| checkers | Yes | 604,799 | 179.749 / 670.957 | 0.187 / 0.194 | 692.597 / 712.999 |
| coffee | Yes | 186,929 | 2.507 / 8.368 | 0.898 / 0.549 | 3.154 / 3.029 |
| court | Yes | 191,060 | 3.584 / 92.704 | 1.011 / 0.619 | 6.103 / 5.930 |
| dance | Yes | 169,964 | 3.338 / 28.938 | 4.410 / 6.546 | 22.898 / 25.374 |
| door | Yes | 209,167 | 7.832 / 34.310 | 2.567 / 2.401 | 19.589 / 19.540 |
| flight | Yes | 175,677 | 2.198 / 10.574 | 0.390 / 0.602 | 8.467 / 8.583 |
| fridge | Yes | 160,442 | 3.085 / 15.994 | 0.217 / 0.339 | 4.712 / 4.835 |
| grammar | Yes | 164,681 | 3.041 / 20.426 | 0.519 / 0.897 | 15.004 / 15.194 |
| letter | Yes | 161,513 | 2.796 / 16.601 | 0.328 / 0.441 | 1.597 / 1.764 |
| lights | Yes | 419,558 | 19.090 / 55.786 | 520.494 / 558.281 | 586.330 / 624.194 |
| love | Yes | 326,474 | 11.951 / 434.560 | 1.449 / 1.010 | 33.438 / 34.030 |
| marriage | Yes | 159,489 | 2.005 / 8.514 | 0.214 / 0.367 | 2.851 / 3.002 |
| meadow | Yes | 464,040 | 17.822 / 42.752 | 600.027 / 920.379 | 890.603 / 1,227.356 |
| merge | Yes | 160,957 | 2.785 / 16.985 | 0.234 / 0.382 | 5.500 / 5.698 |
| party | Yes | 188,539 | 2.606 / 13.091 | 0.865 / 0.701 | 7.754 / 7.670 |
| purse | Yes | 187,754 | 2.617 / 11.259 | 2.027 / 1.278 | 6.508 / 5.984 |
| purse_shared_safely | Yes | 189,470 | 2.639 / 13.254 | 2.683 / 2.684 | 13.440 / 12.840 |
| robot | Yes | 199,725 | 3.809 / 31.368 | 0.847 / 0.563 | 5.457 / 5.306 |
| route | Yes | 207,707 | 5.980 / 44.603 | 1.012 / 0.727 | 6.142 / 5.919 |
| rows | Yes | 366,956 | 18.242 / 577.418 | 0.379 / 0.555 | 19.025 / 21.018 |
| servers | Yes | 192,287 | 3.514 / 20.534 | 2.049 / 1.465 | 11.970 / 11.767 |
| shopping | Yes | 167,383 | 4.287 / 39.522 | 0.403 / 0.718 | 12.679 / 12.755 |
| snake | Yes | 900,535 | 33.333 / 418.149 | 52.414 / 498.744 | 848.268 / 1,182.336 |
| tictactoe | Yes | 550,337 | 29.316 / 4,006.049 | 0.225 / 0.351 | 55.806 / 63.803 |
| trial | Yes | 490,961 | 31.627 / 85.046 | 2,915.200 / 3,439.150 | 2,947.710 / 3,400.100 |
| water | Yes | 447,591 | 18.686 / 44.469 | 6,620.427 / 6,948.130 | 7,269.231 / 7,445.928 |
| wedding | Yes | 161,442 | 2.956 / 18.952 | 0.227 / 0.331 | 11.809 / 11.791 |
