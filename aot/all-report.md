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
queries, exact landing and retirement continue to use the shared semantics. When
`Machine.finished` creates a finite landed machine, it also creates a dense
state-by-event step vector once; post-landing permission and update paths use
that compiled table rather than searching the general engine map. Both backends
keep Company's shared-default pair representation.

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
| tictactoe | 357,883 | 2,662,150 | 544,004 | 36.138 / 29.330 |
| snake | 346,133 | 4,585,081 | 894,154 | 75.676 / 34.022 |
| rows | 174,685 | 2,958,175 | 360,577 | 32.572 / 17.770 |
| checkers | 167,466 | 1,452,134 | 633,815 | 173.980 / 231.303 |

Rows' final object sections are 135,899 bytes of code and 197,910 bytes of data;
Checkers' are 321,423 and 220,004 bytes respectively. `wasm-tools print` shows
`array.new_data` for the module-level byte bindings. Thus the large payload is
in passive data segments and is not embedded as instruction sequences. The
remaining difference from raw payload is executable runtime/type/API code;
Snake additionally has 209 compiled expression predicates, and Checkers carries
the flight, landing and Company retirement runtime. Checkers cold start increases
because its 191,390-byte transported graph is decoded once; its total Wasm still
falls by 56.4%.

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

Logs and per-program hashes/results are under `build/aot-stage2/`; supplementary
fixtures/results are in `aot/fixtures/language/` and
`build/aot-stage2-features/`.
`build/aot-trial/PROGRESS.md` records each completed example and check. All 33
programs were built twice into `build/aot-stage2` and
`build/aot-stage2-repeat`; every `compiled.av` and `compiled.wasm` pair is
byte-identical. Wedding's final Wasm hash is
`38d4a3750166685098e48d2ff5437aee9be6d0a388a0e6a1d0b3845bbbae505b`. The earlier
`same bytes=False` compared artifacts produced before and after compiler changes,
not two builds from one compiler revision. Invalid-source/forced-backend failures
were checked for clear refusal and absence of published artifacts.

These are differential and exhaustive finite checks, not a universal theorem over
all unbounded histories, and the final modules have not been Wasm-certified.
No examples were edited. No commits, stash, network access or credential reads
were used. This stage started from the author's local AOT commit `95041b4`; the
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
each program's `build/aot-stage2/PROGRAM/checks.json`.

Scoped AOT state caches ordered answers after `begin` and every `happen`, so its
update time includes answer computation and the final column adds only the public
answer/render path. The event-plus-answer column is the end-to-end comparison.
Cold starts are faster in 32/33 cases; update medians are faster in 15/33 and
event-plus-answer medians in 16/33. Small timing differences should not be
treated as robust speedups.

Rows demonstrates the intended uniform-machine path: its compact payload is
decoded once, its uniform numeric body is called directly, and it measures
0.378 µs/update versus 0.532 µs for the engine. Snake's cached native numeric
layouts remove repeated answer-time byte decoding: it measures 53.212/502.407 µs
for update and 847.701/1,190.234 µs with answers. Tic-tac-toe is likewise faster
in both hot columns.

The scoped numbers need a different reading. Meadow and Trial cross the landing
boundary in the validation corpora; after `Machine.landing`, their finite steps
come from the dense vector constructed by `Machine.finished`. Meadow's remaining
cost is the required future-query search for `still possible`, and Trial's is its
Company/view work; their end-to-end medians are 1,318/1,261 µs and 3,850/3,665 µs.
Checkers, Lights and Water do not land in the reachable measured histories—their
reversible graphs remain above 40—so their rows measure the Far flight path, not
the landed table. Checkers is nevertheless answer-inclusive parity
(708/714 µs). Water spends its time in the required recursive fixed-point
settlement and repeated future/landing test; it is 9,575/7,506 µs end to end.
Lights is 655/634 µs. Those semantic searches are inherent to the accepted main
programs; the finite step lookup itself is no longer routed through the general
map after landing.

In every timing pair, **AOT / engine**. “Yes” means compiled and checked against
the default engine, including exact automatic-landing memory where applicable.

| Example | AOT | Wasm bytes | Cold ms | Update µs | Update + answers µs |
|---|---|---:|---:|---:|---:|
| bank | Yes | 188,763 | 3.420 / 23.767 | 1.554 / 1.062 | 9.657 / 9.209 |
| bills | Yes | 188,664 | 3.869 / 17.961 | 8.689 / 9.516 | 26.002 / 25.481 |
| boxes | Yes | 181,908 | 2.404 / 12.802 | 1.050 / 0.726 | 8.072 / 7.921 |
| cards | Yes | 157,657 | 3.352 / 28.914 | 0.230 / 0.404 | 23.375 / 23.613 |
| chat | Yes | 197,001 | 7.316 / 247.475 | 0.287 / 0.445 | 17.705 / 18.793 |
| chat_offline | Yes | 189,825 | 4.581 / 815.535 | 1.249 / 0.740 | 17.161 / 17.881 |
| checkers | Yes | 633,815 | 231.303 / 674.068 | 20.484 / 0.201 | 708.143 / 714.067 |
| coffee | Yes | 180,542 | 2.211 / 8.147 | 0.869 / 0.556 | 3.150 / 2.965 |
| court | Yes | 184,676 | 3.628 / 91.193 | 1.033 / 0.605 | 6.171 / 5.933 |
| dance | Yes | 163,608 | 3.265 / 27.852 | 5.300 / 7.771 | 23.990 / 26.109 |
| door | Yes | 202,783 | 7.150 / 33.662 | 2.675 / 2.455 | 20.053 / 19.398 |
| flight | Yes | 169,298 | 2.282 / 11.245 | 0.369 / 0.598 | 8.268 / 8.810 |
| fridge | Yes | 154,109 | 2.877 / 16.236 | 0.219 / 0.338 | 4.700 / 4.849 |
| grammar | Yes | 158,339 | 3.542 / 20.204 | 0.500 / 0.870 | 14.946 / 15.180 |
| letter | Yes | 155,180 | 2.686 / 15.909 | 0.315 / 0.480 | 1.598 / 1.749 |
| lights | Yes | 451,545 | 28.461 / 55.742 | 584.385 / 568.488 | 655.280 / 633.875 |
| love | Yes | 320,087 | 11.992 / 431.397 | 1.383 / 0.972 | 32.623 / 33.834 |
| marriage | Yes | 153,156 | 1.836 / 8.355 | 0.208 / 0.390 | 2.857 / 2.994 |
| meadow | Yes | 467,620 | 23.750 / 42.820 | 1,009.137 / 947.925 | 1,318.210 / 1,261.167 |
| merge | Yes | 154,624 | 2.617 / 16.647 | 0.229 / 0.386 | 5.640 / 5.691 |
| party | Yes | 182,152 | 2.505 / 12.662 | 0.845 / 0.678 | 7.791 / 7.689 |
| purse | Yes | 181,367 | 2.782 / 11.313 | 2.020 / 1.300 | 6.603 / 6.079 |
| purse_shared_safely | Yes | 183,083 | 2.723 / 12.578 | 2.833 / 2.717 | 13.210 / 13.056 |
| robot | Yes | 193,338 | 3.851 / 31.784 | 0.878 / 0.574 | 5.424 / 5.318 |
| route | Yes | 201,323 | 6.440 / 44.136 | 1.023 / 0.709 | 6.119 / 5.968 |
| rows | Yes | 360,577 | 17.770 / 581.888 | 0.378 / 0.532 | 19.189 / 20.034 |
| servers | Yes | 185,939 | 3.485 / 20.282 | 2.215 / 1.431 | 12.042 / 11.820 |
| shopping | Yes | 161,044 | 4.357 / 40.109 | 0.401 / 0.697 | 12.646 / 12.755 |
| snake | Yes | 894,154 | 34.022 / 420.585 | 53.212 / 502.407 | 847.701 / 1,190.234 |
| tictactoe | Yes | 544,004 | 29.330 / 4,020.325 | 0.227 / 0.347 | 56.021 / 64.623 |
| trial | Yes | 461,879 | 31.616 / 84.706 | 3,841.501 / 3,739.651 | 3,849.539 / 3,665.190 |
| water | Yes | 476,912 | 514.120 / 45.363 | 8,512.061 / 7,014.031 | 9,574.880 / 7,505.540 |
| wedding | Yes | 155,109 | 2.715 / 18.651 | 0.214 / 0.331 | 11.751 / 11.714 |
