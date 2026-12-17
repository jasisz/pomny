# General AOT delivery

This checkout contains **33**, not 36, `.pomny` files under `examples/`. All 33
unchanged programs compile through `./pomny aot` to standalone Aver and Wasm GC
modules. Their answers, refusal messages and retained stores match the selected
main-engine execution mode on the histories described below.

**The strict “everything on main, with identical default-engine kept memory” goal
is not finished.** Checkers, Lights, Meadow, Trial and Water use compiled direct
scopes and match `Company.fly(source, 0)`. They do not reproduce `Web.open`'s
automatic near-end landing at 40 situations. Landing changes the retained
representation, so the exact-memory comparisons here must not be presented as
equality to default `Web.open` for those five programs. This is an implementation
gap, not a principled impossibility result. The compiler prints that boundary for
direct deliveries and records it in each manifest.

Completing that contract requires the generated runtime to reproduce
`Flight.landed` / `Find.from` at the same transition points, then
`Machine.landing`'s numeric-coordinate and text-slot migration. It also needs
`Room.overAloft`'s resulting retirement decisions for Company views and pair
defaults. Those transitions are not implemented by the current direct backend.

The other 28 use the engine's finite maps, derived at build time. Their reference
is `Company.open(source, 200000)`. The memory comparison includes situation IDs,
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
delivered. Numeric updates become slot assignments proved representable by exact
rational reconstruction during compilation. A generic numeric-coordinate helper
remains available for unsupported coordinate plans; no such fallback was needed
in the 33 examples or 23 supplementary fixtures. Direct scopes compile recursive
words to least fixed points and future questions to search over compiled
successors. Both backends keep Company's shared-default pair representation.

Every delivered Wasm has zero host imports. Refused builds return a diagnostic
and do not publish partial artifacts. Main's existing language restrictions and
200,000-situation limit still apply to programs needing finite derivation; direct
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
`build/aot-trial/PROGRESS.md` records each completed example and check. Seven
representative programs were rebuilt independently with byte-identical Aver and
Wasm outputs. The ordinary CLI was also checked without a native exporter, and
invalid-source/forced-backend failures were checked for clear refusal and absence
of published artifacts.

These are differential and exhaustive finite checks, not a universal theorem over
all unbounded histories, and the final modules have not been Wasm-certified.
No examples were edited. No commits, stash, network access or credential reads
were used. The base is `main` da7c684 with the existing AOT commits through
38f3815; this delivery remains uncommitted in the `aot` worktree.

## Measurements

Measured on macOS 27.0 with the system JavaScriptCore and local Aver 0.40.0-dev.
All runs use stack limit 250,000. The generic interpreter Wasm is
594,099 bytes. Cold time is the median of seven fresh JSC
processes and includes Wasm compile, instantiate, load and begin. File reading,
process launch and source transfer are excluded. Both sides use the reference
engine mode specified above; this is not a timing of default `Web.open`.

Event timings are medians of five warmed rounds over the same prepared input
states and arguments. The runner uses the first legal-play history where present,
otherwise the supplied event file or first judge history. Update time measures
`happen` plus a result consumer. The final column adds answer rendering inside
Wasm. Argument transfer and JavaScript decoding are excluded; returned results
remain observable in a bounded ring. The final measurements ran sequentially
after validation/build jobs finished. Samples and corpus paths are preserved in
`build/aot-all/final-results.json` and each program's `checks.json`.

Direct AOT defers some answer work that the flight engine performs during an
update, so update-only speedups are not end-to-end speedups. The event-plus-answer
column accounts for that work. Cold starts are faster in 33/33 cases;
event-plus-answer medians are faster in 32/33. Small timing differences
should not be treated as robust speedups.

In every timing pair, **AOT / engine**. “Yes*” means compiled and checked against
`fly(source, 0)`; default-engine automatic memory landing remains unimplemented.
“Yes” means compiled and checked against the finite-map engine.

| Example | AOT | Wasm bytes | Cold ms | Update µs | Update + answers µs |
|---|---|---:|---:|---:|---:|
| bank | Yes | 163,100 | 3.139 / 30.345 | 0.775 / 1.346 | 10.747 / 11.847 |
| bills | Yes | 156,409 | 3.457 / 21.606 | 10.414 / 12.590 | 29.850 / 31.929 |
| boxes | Yes | 148,028 | 2.172 / 14.303 | 0.684 / 0.863 | 9.819 / 9.844 |
| cards | Yes | 157,621 | 3.400 / 30.771 | 0.400 / 0.513 | 27.319 / 29.776 |
| chat | Yes | 252,422 | 5.747 / 309.656 | 0.471 / 0.551 | 21.030 / 23.249 |
| chat_offline | Yes | 190,857 | 4.232 / 1,010.355 | 0.768 / 0.894 | 19.810 / 23.125 |
| checkers | Yes* | 3,869,681 | 13.071 / 628.160 | 4.253 / 8,447.891 | 823.746 / 9,096.379 |
| coffee | Yes | 145,560 | 2.001 / 9.229 | 0.551 / 0.692 | 3.659 / 3.852 |
| court | Yes | 162,540 | 3.078 / 113.686 | 0.610 / 0.800 | 6.915 / 8.157 |
| dance | Yes | 150,491 | 3.360 / 30.413 | 9.373 / 10.657 | 30.949 / 32.833 |
| door | Yes | 341,493 | 6.471 / 38.370 | 0.856 / 3.454 | 21.032 / 24.340 |
| flight | Yes | 144,419 | 2.143 / 12.538 | 0.620 / 0.714 | 10.340 / 10.650 |
| fridge | Yes | 137,681 | 2.614 / 18.693 | 0.387 / 0.433 | 5.725 / 6.491 |
| grammar | Yes | 140,931 | 2.893 / 24.745 | 0.871 / 1.109 | 18.466 / 20.349 |
| letter | Yes | 135,358 | 2.339 / 18.654 | 0.500 / 0.590 | 2.207 / 2.345 |
| lights | Yes* | 231,436 | 2.621 / 68.199 | 0.370 / 522.596 | 128.907 / 609.202 |
| love | Yes | 740,566 | 12.543 / 585.188 | 3.032 / 1.205 | 42.892 / 42.983 |
| marriage | Yes | 132,690 | 1.865 / 9.073 | 0.392 / 0.482 | 4.005 / 4.207 |
| meadow | Yes* | 481,236 | 3.403 / 54.923 | 0.785 / 155.454 | 516.885 / 554.820 |
| merge | Yes | 137,113 | 2.790 / 18.708 | 0.426 / 0.519 | 6.767 / 7.242 |
| party | Yes | 147,751 | 2.211 / 14.858 | 0.720 / 0.831 | 9.296 / 9.774 |
| purse | Yes | 148,422 | 2.534 / 12.663 | 0.971 / 1.634 | 6.842 / 7.582 |
| purse_shared_safely | Yes | 153,701 | 2.329 / 14.973 | 0.878 / 3.495 | 13.977 / 16.474 |
| robot | Yes | 171,870 | 4.305 / 37.117 | 0.667 / 0.698 | 6.498 / 6.802 |
| route | Yes | 253,258 | 5.532 / 52.453 | 0.906 / 0.891 | 7.440 / 7.531 |
| rows | Yes | 4,117,033 | 36.895 / 745.846 | 2.386 / 0.664 | 25.922 / 25.417 |
| servers | Yes | 159,320 | 3.454 / 23.244 | 1.161 / 1.838 | 13.542 / 14.657 |
| shopping | Yes | 160,320 | 4.392 / 47.188 | 0.680 / 0.887 | 14.667 / 16.347 |
| snake | Yes | 4,585,081 | 74.081 / 530.864 | 16.731 / 626.910 | 998.510 / 1,502.439 |
| tictactoe | Yes | 2,662,150 | 36.938 / 5,201.246 | 0.233 / 0.247 | 68.294 / 81.444 |
| trial | Yes* | 383,739 | 5.948 / 74.101 | 576.306 / 1,616.929 | 757.479 / 1,831.292 |
| water | Yes* | 1,491,516 | 7.609 / 50.769 | 0.382 / 17,091.521 | 16,372.209 / 17,942.080 |
| wedding | Yes | 136,465 | 2.080 / 22.349 | 0.358 / 0.417 | 14.455 / 14.725 |
