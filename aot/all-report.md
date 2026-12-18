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
It invokes `aver run aver/aotcompiler.av` to read and lower the source, select a
backend from the IR and finite derivation budget, export the schema, pack tables,
and emit an Aver package. It then invokes the same executable's `aver compile`
Wasm backend. There is no Python process, import, native exporter, generated
helper, or example-name branch on the compiler path.

`aver/aotmappedencode.av` implements constant/function interning, exact rational
numeric plans, predicates, table construction, seven-bit Bytes packing and Aver
source emission. `aver/aotlandingencode.av` implements graph interning,
fixed-width references, fixed-point definitions, fast-word vectors, Company
routes and the same Bytes transport for expanded landing programs.
`aver/aotmapexport.av` and `aver/aotscopeexport.av` serialize the typed IR.
Invariant mapped execution and serialization live in the real checked
`aver/aotmappedruntime.av` module. Generated modules depend on it and pass
program-specific predicate/value callbacks through the public boundary; no
runtime source is pasted into `compiled.av`, and no `.txt` file holds Aver
code. The checked-in
`AotAllWitness`, `AotScopeWitness` and specialized witnesses are Aver modules and
compile directly without a Python source-generation step.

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

### Aver migration and exact-byte proof

Before removing the previous generator, its complete output was saved under
`build/aot-python-oracle/`. The public `./pomny aot` path then rebuilt every one
of the 33 examples into `build/aot-aver-equivalence/`. For every example:

* `compiled.av` is byte-identical to the Python oracle;
* `compiled.wasm` is byte-identical to the Python oracle;
* `ir.json` is byte-identical to the Python oracle; and
* `source.pomny` is byte-identical to the unchanged example.

The automatic Aver selector chose the same five scoped programs (Checkers,
Lights, Meadow, Trial and Water) and 28 mapped programs. The sequential public
build and comparison took 545.32 seconds. That byte gate was run before the
deliberate shared-runtime extraction changed module structure. Post-extraction,
`aot/check-builds` rebuilds every program and `AotArtifacts` compares source,
IR, and loader-transported Wasm bytes in Aver.

After this gate, the Python emitters and generators were deleted:
`compile.py`, `compile_scoped.py`, `mapped.py`, `mapped_updates.py`, `scoped.py`,
`scoped_cases.py`, `symbolic.py`, `export_schema.py`, `make_all_witness.py`, and
`make_scope_witness.py`, together with obsolete wrappers that invoked them.
All remaining Python tools and specialized JavaScript validators were then
ported or replaced by Aver programs and removed. The working tree has zero
`.py` files and exactly one `.js`: `web/wasm-loader.js`, a thin cross-host
ABI/byte/timing transport with no Pomny expected behavior.

Aver's standard `Disk`, `String` and `Bytes` capabilities do not expose SHA-256.
The smallest working Aver compiler writes the artifacts and records that metadata
gap in `manifest.json`; exact validation compares transported bytes directly.
Hashing does not affect the byte-identical generated source, IR, or Wasm, and
Python was not reintroduced to fill the gap.

End-to-end wall time, including Wasm compilation, is:

| Example | Python baseline | Aver compiler | Aver / Python |
|---|---:|---:|---:|
| Marriage (small) | 5.67 s | 3.13 s | 0.55x |
| Tic-tac-toe (large) | 91.62 s | 119.26 s | 1.30x |

### Aver-only repository inventory

The removed compiler files are `compile.py`, `compile_scoped.py`, `mapped.py`,
`mapped_updates.py`, `scoped.py`, `scoped_cases.py`, `symbolic.py`,
`export_schema.py`, `make_all_witness.py`, and `make_scope_witness.py`. The
remaining Python validators, reproducers, measurement/report tools, stories,
symbolic test, proof wrapper and browser-fixture builder were also removed.
All eight AOT validator/history/profiler JavaScript files and all eight Web
checker JavaScript files were removed. The hand-written Lean proof,
`scoped_snapshot.av` fragment and the three `.txt` mapped-runtime templates were
removed as well. The exhaustive old-file-to-Aver-command map is in
`aot/README.md`.

The added checked modules are `AotCompiler`, `AotMappedEncode`,
`AotLandingEncode`, `AotMappedRuntime`, `AotValidate`, `AotArtifacts`,
`AotMeasure`, `WebChecks`, and `WebFixture`. The added extensionless shell entry
points are `check-all`, `check-exhaustive`, `check-builds`, `compare-builds`, `measure-all`,
`report-measurements`, and `repo-audit`. `web/wasm-loader.js` is the only added
JavaScript and the only JavaScript file in the effective tree.

`aot/repo-audit` enumerates `git ls-files --cached --others`, excludes paths
deleted in this uncommitted worktree, and lets Aver enforce policy and count the
effective files:

| Extension | Files |
|---|---:|
| none | 9 |
| `.av` | 90 |
| `.js` | 1 |
| `.py` | 0 |
| `.txt` | 0 |
| `.gitignore` | 1 |
| `.md` | 8 |
| `.pomny` | 57 |
| `.events` | 27 |
| `.api` | 1 |
| `.svg` | 3 |
| `.toml` | 1 |
| `.nojekyll` | 1 |
| `.html` | 2 |
| `.sh` | 1 |

That is 202 files. The browser page’s application script remains inline in
`web/page.html`, as requested; it is not a second loader or checker file.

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
| tictactoe | 357,883 | 2,662,150 | 551,169 | 36.138 / 25.886 |
| snake | 346,133 | 4,585,081 | 901,401 | 75.676 / 31.394 |
| rows | 174,685 | 2,958,175 | 367,641 | 32.572 / 17.798 |
| checkers | 170,910 | 1,452,134 | 604,799 | 173.980 / 177.867 |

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
  `begin` and `happen`, without an unchecked state-construction API. The final
  rerun uses `aot/check-exhaustive`: the loader enumerates ABI observations and
  Aver performs all graph and default-engine assertions.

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

After the compiler migration, Python/JavaScript tool removal and shared-runtime
extraction, a native executable compiled from `aver/aotallwitness.av` freshly
regenerated the 1,344 histories and the Aver validator checked all 44,448
attempts against default `Web.open` at JSC stack 250,000. All 33 passed. The
repository suites above were rerun on the final engine source: 20,122
verification cases passed, zero failed, 1,038 were guarded skips; the executable
test suite exited successfully; Hunt reported 58 played, 42 refused and 3,120
equal steps. `WebChecks` also passed seven focused public save, restore, landing,
snapshot and malformed-record checks.

`aver proof aver/aotstore.av --module-root aver --check-json` closed all 11 laws
universally with no sorry or declined obligation. The three claims formerly in
hand-written `aot/proofs/FactStore.lean` are now the Aver laws `written`,
`reset`, and `other`; the Lean file was deleted.

Fresh packages are under `build/aot-aver-checks/`; preserved pre-extraction
packages are under `build/aot-aver-equivalence/` and second builds are under
`build/aot-aver-determinism/two/`. Aver compared `compiled.av`, transported
Wasm bytes, and `ir.json` for every program: **99/99 exact comparisons passed**.
Wedding is included. `build/aot-trial/PROGRESS.md` records each completed
example and gate.

These are differential and exhaustive finite checks, not a universal theorem over
all unbounded histories, and the final modules have not been Wasm-certified.
No examples were edited. No commits, stash, network access or credential reads
were used. The compiler migration started from Pomny main `d453e14` on branch
`aot-in-aver`; the changes described here remain uncommitted.

## Measurements

Measured on macOS 27.0 with the system JavaScriptCore and local Aver 0.40.0-dev.
All runs use stack limit 250,000. The generic interpreter Wasm is 594,744 bytes.
Cold time is the median of seven fresh JSC processes and includes Wasm compile,
instantiate, load and begin. File reading, process launch and source transfer are
excluded. Both sides use exactly the default `Web.open` selection.

`AotMeasure` selects the first complete history from each already validated
suite and writes a small benchmark plan; JavaScript only transports the calls
and raw nanoseconds. Event timings are medians of five warmed rounds over the
same prepared states and arguments. Mapped programs use 20,000 calls per sample,
except Snake (1,000); Checkers and Lights use 1,000, Meadow 500, Trial 300 and
Water 200 because their individual operations are millisecond-scale. Update
measures `happen` plus a result consumer. The final column adds answer rendering
inside Wasm. Returned results remain observable in a bounded ring. All runs were
sequential after build and validation work. Raw samples and Aver-generated
tables are under `build/aot-aver-checks/` and `build/aot-aver-before/`.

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
| bank | Yes | 195,982 | 3.409 / 22.790 | 2.029 / 1.391 | 11.129 / 10.545 |
| bills | Yes | 195,751 | 3.283 / 17.636 | 10.009 / 10.240 | 27.492 / 27.512 |
| boxes | Yes | 189,044 | 2.333 / 12.228 | 1.627 / 1.247 | 9.665 / 9.241 |
| cards | Yes | 164,681 | 3.344 / 26.496 | 0.398 / 0.612 | 24.242 / 24.123 |
| chat | Yes | 204,239 | 6.490 / 243.207 | 0.589 / 0.692 | 18.838 / 18.857 |
| chat_offline | Yes | 197,003 | 4.498 / 810.245 | 1.660 / 1.149 | 18.677 / 18.576 |
| checkers | Yes | 604,799 | 177.867 / 674.992 | 0.811 / 1.216 | 693.223 / 714.362 |
| coffee | Yes | 187,666 | 2.118 / 7.413 | 1.440 / 1.020 | 4.522 / 3.920 |
| court | Yes | 191,796 | 3.458 / 90.707 | 1.440 / 1.098 | 7.684 / 6.725 |
| dance | Yes | 170,682 | 3.079 / 25.535 | 6.214 / 8.901 | 24.982 / 27.762 |
| door | Yes | 209,989 | 6.621 / 30.715 | 3.814 / 2.992 | 21.266 / 20.456 |
| flight | Yes | 176,368 | 2.229 / 10.334 | 0.847 / 0.993 | 9.578 / 9.736 |
| fridge | Yes | 161,105 | 2.911 / 15.462 | 0.394 / 0.568 | 5.766 / 5.925 |
| grammar | Yes | 165,342 | 3.079 / 19.704 | 0.719 / 1.069 | 15.928 / 16.215 |
| letter | Yes | 162,183 | 2.672 / 15.579 | 0.647 / 0.814 | 2.195 / 2.381 |
| lights | Yes | 419,558 | 18.535 / 55.515 | 547.905 / 588.883 | 614.461 / 654.706 |
| love | Yes | 327,361 | 11.451 / 431.042 | 2.221 / 1.314 | 34.128 / 34.230 |
| marriage | Yes | 160,165 | 1.799 / 7.669 | 0.399 / 0.612 | 3.679 / 3.855 |
| meadow | Yes | 464,040 | 16.659 / 41.372 | 651.313 / 994.668 | 916.634 / 1,252.658 |
| merge | Yes | 161,614 | 2.671 / 16.273 | 0.395 / 0.601 | 6.544 / 6.717 |
| party | Yes | 189,289 | 2.648 / 12.810 | 1.481 / 1.185 | 9.409 / 9.074 |
| purse | Yes | 188,470 | 2.511 / 10.764 | 2.570 / 1.657 | 8.150 / 7.328 |
| purse_shared_safely | Yes | 190,247 | 2.602 / 12.711 | 4.059 / 3.107 | 14.850 / 14.221 |
| robot | Yes | 200,602 | 3.705 / 28.823 | 1.397 / 0.995 | 6.934 / 6.548 |
| route | Yes | 208,569 | 5.668 / 42.669 | 1.313 / 0.934 | 7.707 / 7.016 |
| rows | Yes | 367,641 | 17.798 / 579.485 | 0.770 / 1.018 | 20.321 / 20.846 |
| servers | Yes | 193,028 | 3.527 / 19.631 | 2.646 / 1.753 | 13.518 / 12.874 |
| shopping | Yes | 168,048 | 4.058 / 38.515 | 0.640 / 0.816 | 13.464 / 13.657 |
| snake | Yes | 901,401 | 31.394 / 417.772 | 75.019 / 507.049 | 875.894 / 1,207.589 |
| tictactoe | Yes | 551,169 | 25.886 / 4,011.588 | 0.391 / 0.550 | 56.153 / 62.833 |
| trial | Yes | 490,961 | 29.238 / 83.170 | 3,108.756 / 3,980.962 | 3,209.256 / 4,065.509 |
| water | Yes | 447,591 | 17.936 / 43.736 | 6,629.980 / 6,969.370 | 7,246.850 / 7,561.824 |
| wedding | Yes | 162,101 | 2.547 / 18.345 | 0.375 / 0.522 | 12.557 / 12.701 |

### Shared-runtime extraction before / after

The preserved pre-extraction Wasm and the final shared-module Wasm were
measured with the same Aver-selected plans, loader and call counts in the same
uncontended session. The five scoped modules do not use the mapped runtime and
are byte-identical; they were nevertheless independently remeasured, so their
small timing deltas are pure run-to-run noise.
Standalone mapped Wasm still links its dependency, so module boundaries add
657–887 bytes rather than making the final executable smaller. The material
architectural result is that generated `compiled.av` contains only
program-dependent data/functions and imports one checked runtime source. Hot
timing deltas are small; they include measurement noise as well as the shared
function boundary.

| Example | Wasm bytes before / after | Cold ms before / after | Update µs before / after | Update + answers µs before / after |
|---|---:|---:|---:|---:|
| bank | 195,150 / 195,982 | 3.567 / 3.409 | 2.018 / 2.029 | 11.021 / 11.129 |
| bills | 195,026 / 195,751 | 3.400 / 3.283 | 9.900 / 10.009 | 27.372 / 27.492 |
| boxes | 188,295 / 189,044 | 2.436 / 2.333 | 1.609 / 1.627 | 9.646 / 9.665 |
| cards | 163,990 / 164,681 | 3.293 / 3.344 | 0.385 / 0.398 | 24.162 / 24.242 |
| chat | 203,380 / 204,239 | 6.559 / 6.490 | 0.586 / 0.589 | 18.767 / 18.838 |
| chat_offline | 196,212 / 197,003 | 4.446 / 4.498 | 1.626 / 1.660 | 18.795 / 18.677 |
| checkers | 604,799 / 604,799 | 174.441 / 177.867 | 0.797 / 0.811 | 676.722 / 693.223 |
| coffee | 186,929 / 187,666 | 2.172 / 2.118 | 1.426 / 1.440 | 4.502 / 4.522 |
| court | 191,060 / 191,796 | 3.303 / 3.458 | 1.410 / 1.440 | 7.682 / 7.684 |
| dance | 169,964 / 170,682 | 3.203 / 3.079 | 6.099 / 6.214 | 24.833 / 24.982 |
| door | 209,167 / 209,989 | 6.624 / 6.621 | 3.798 / 3.814 | 21.063 / 21.266 |
| flight | 175,677 / 176,368 | 2.227 / 2.229 | 0.837 / 0.847 | 9.611 / 9.578 |
| fridge | 160,442 / 161,105 | 2.833 / 2.911 | 0.387 / 0.394 | 5.747 / 5.766 |
| grammar | 164,681 / 165,342 | 3.060 / 3.079 | 0.711 / 0.719 | 15.895 / 15.928 |
| letter | 161,513 / 162,183 | 2.596 / 2.672 | 0.641 / 0.647 | 2.160 / 2.195 |
| lights | 419,558 / 419,558 | 18.811 / 18.535 | 534.833 / 547.905 | 599.561 / 614.461 |
| love | 326,474 / 327,361 | 11.310 / 11.451 | 2.203 / 2.221 | 33.983 / 34.128 |
| marriage | 159,489 / 160,165 | 1.794 / 1.799 | 0.389 / 0.399 | 3.636 / 3.679 |
| meadow | 464,040 / 464,040 | 16.756 / 16.659 | 636.854 / 651.313 | 897.026 / 916.634 |
| merge | 160,957 / 161,614 | 2.680 / 2.671 | 0.393 / 0.395 | 6.519 / 6.544 |
| party | 188,539 / 189,289 | 2.397 / 2.648 | 1.469 / 1.481 | 9.329 / 9.409 |
| purse | 187,754 / 188,470 | 2.488 / 2.511 | 2.529 / 2.570 | 8.046 / 8.150 |
| purse_shared_safely | 189,470 / 190,247 | 2.614 / 2.602 | 4.086 / 4.059 | 14.852 / 14.850 |
| robot | 199,725 / 200,602 | 3.647 / 3.705 | 1.369 / 1.397 | 6.891 / 6.934 |
| route | 207,707 / 208,569 | 5.505 / 5.668 | 1.302 / 1.313 | 7.605 / 7.707 |
| rows | 366,956 / 367,641 | 17.523 / 17.798 | 0.752 / 0.770 | 20.103 / 20.321 |
| servers | 192,287 / 193,028 | 3.373 / 3.527 | 2.624 / 2.646 | 13.480 / 13.518 |
| shopping | 167,383 / 168,048 | 3.995 / 4.058 | 0.623 / 0.640 | 13.406 / 13.464 |
| snake | 900,535 / 901,401 | 31.046 / 31.394 | 74.519 / 75.019 | 872.061 / 875.894 |
| tictactoe | 550,337 / 551,169 | 25.829 / 25.886 | 0.389 / 0.391 | 56.418 / 56.153 |
| trial | 490,961 / 490,961 | 29.382 / 29.238 | 3,045.806 / 3,108.756 | 3,134.043 / 3,209.256 |
| water | 447,591 / 447,591 | 17.689 / 17.936 | 6,476.273 / 6,629.980 | 7,103.144 / 7,246.850 |
| wedding | 161,442 / 162,101 | 2.567 / 2.547 | 0.365 / 0.375 | 12.497 / 12.557 |

## aot-opt2: shared mapped hot paths (2026-12-18)

This round started from Pomny main `e724cef` and remeasured the 14-program
union implicated by the previous table before changing code. The regression
reproduced: twelve named mapped programs were slower on update, and thirteen
of the fourteen were slower on update plus answers.

Phase timing separated `may`, `whyNot`, `happen`, `render`, and `stored` using
the existing thin loader. For Coffee, for example, render was effectively tied
(2.590 vs 2.571 us), while `happen` was 0.963 vs 0.656 us. Building a dense
transition index alone did not move that result. The dominant fixed cost was
decoding the compact numeric-plan Bytes on every event: that representation is
excellent for large plans, but loses to the already-decoded shared
`Machine` representation for small plans.

The retained changes stay on the golden-middle architecture:

- `Machine_Table.numericGeneric` is a compile-time-selected data flag. Plans
  up to 10,000 packed bytes use shared `machine_afterGeneric`; larger plans
  keep the compact shared table evaluator. No program gets a private copy of
  engine logic. Door's 6,912-byte plan moved from 3.157 vs 2.817 us to 2.206
  vs 2.780 us in the cutoff experiment.
- Mapped worlds build the shared dense step vector once at load. Both ordinary
  permission checks and the fused checked-update path read the same index.
- A Company with no views is known at compile time, so generated entry points
  call shared `company_*Alone` functions. This removes repeated shape checks,
  avoids allocating a new Company wrapper for refusals, and lets Binaryen
  discard the unused view runtime. Representative small Wasm modules lost
  about 30 KB.
- Known `Program.Part` tags, sums, and coefficients are emitted as scalar Aver
  constants into shared `machine_countedSum` and `machine_countedNumber`
  helpers. This is the requested constants experiment: Binaryen no longer sees
  a rebuilt tagged list that shared code scans four times. On Court, the
  isolated constant form reduced update+answers from 6.331 to 6.194 us and
  Wasm from 163,591 to 160,299 bytes; the general empty-forgotten-count fast
  path then produced 5.858 vs 5.905 us at 100,000 calls. The final high-count
  result below is 5.792 vs 5.906 us. The experiment was therefore retained.

A separate one-part Company wrapper experiment moved timings only within noise
and is not selected by the generator. No plain-engine fallback was needed.
The optional Aver-compiler optimization was not pursued after profiling found
the runtime causes above; Tic-tac-toe remains the known large compiler case.

### Final validation

- Full exact differential: all 33 examples, 1,344 histories and 44,448
  attempts, including supplied events, long histories, independent Judge,
  answers, refusal text, kept memory, automatic landing, and JSC stack 250000.
- Exhaustive public-Wasm graphs: Marriage 2 states/4 attempts; Tic-tac-toe
  4,523 states/81,414 attempts.
- Two-build determinism: 99/99 exact comparisons of generated Aver, IR, and
  Wasm bytes.
- `aver verify aver/tests.av`: 20,122 passed, zero failed, 1,038 guarded skips.
  `aver run aver/tests.av` passed. Hunt `1 100 4`: 58 programs, 3,120 matching
  steps. `aver proof aver/aotstore.av`: all 11 laws universal, zero sorries.
- Repository audit: 202 effective files, zero Python, one JavaScript (the thin
  Wasm loader). No examples changed.

### Final 33-row measurement

All measurements are sequential and uncontended. Mapped programs use 50,000
calls per sample; Bank and Court were rechecked at 200,000 calls because their
first combined medians were within noise. The five millisecond-scale scoped
programs use 1,000 calls. Each event result is the median of five warmed
samples; cold start is the median of seven fresh JSC processes. Raw samples and
the Aver-generated table are in `build/aot-opt2-final/`.

In every pair below, **AOT / default engine**. AOT is faster in all 33 cold,
update, and update-plus-answer rows. Therefore the requested short table of
rows where AOT is not faster is empty.

| Example | Wasm bytes | Cold ms AOT / engine | Update us AOT / engine | Update + answers us AOT / engine |
|---|---:|---:|---:|---:|
| bank | 162206 | 3.533 / 24.303 | 0.898 / 1.047 | 9.132 / 9.221 |
| bills | 190794 | 3.316 / 17.883 | 6.397 / 9.089 | 23.482 / 26.241 |
| boxes | 154103 | 2.349 / 12.380 | 0.777 / 0.897 | 8.038 / 8.405 |
| cards | 151449 | 3.429 / 26.004 | 0.321 / 0.504 | 23.464 / 24.161 |
| chat | 182762 | 7.288 / 246.503 | 0.453 / 0.568 | 17.960 / 18.485 |
| chat_offline | 165089 | 4.702 / 823.137 | 0.824 / 0.892 | 16.942 / 18.091 |
| checkers | 604799 | 181.123 / 679.172 | 0.823 / 1.203 | 697.755 / 715.600 |
| coffee | 152837 | 2.137 / 7.402 | 0.661 / 0.755 | 3.409 / 3.515 |
| court | 159296 | 3.579 / 90.725 | 0.681 / 0.702 | 5.792 / 5.906 |
| dance | 187442 | 3.473 / 26.707 | 5.060 / 7.945 | 23.714 / 26.694 |
| door | 175181 | 6.821 / 30.103 | 2.254 / 2.837 | 19.533 / 19.823 |
| flight | 155178 | 2.232 / 10.415 | 0.566 / 0.759 | 8.743 / 9.077 |
| fridge | 147891 | 2.941 / 14.940 | 0.325 / 0.455 | 5.141 / 5.293 |
| grammar | 152119 | 3.147 / 19.554 | 0.536 / 0.912 | 15.059 / 15.644 |
| letter | 148967 | 2.693 / 15.983 | 0.505 / 0.617 | 2.099 / 2.196 |
| lights | 419558 | 18.617 / 55.109 | 555.350 / 597.861 | 631.120 / 673.068 |
| love | 295361 | 13.106 / 434.618 | 1.064 / 1.171 | 32.379 / 33.602 |
| marriage | 146960 | 1.953 / 7.748 | 0.342 / 0.489 | 3.342 / 3.461 |
| meadow | 464040 | 17.026 / 42.495 | 637.480 / 986.021 | 896.934 / 1241.499 |
| merge | 148399 | 2.758 / 16.602 | 0.322 / 0.501 | 5.961 / 6.098 |
| party | 157420 | 2.393 / 12.378 | 0.700 / 0.841 | 7.775 / 8.247 |
| purse | 153630 | 2.366 / 10.757 | 1.197 / 1.422 | 6.411 / 6.564 |
| purse_shared_safely | 155440 | 2.526 / 12.530 | 2.692 / 2.899 | 13.381 / 13.427 |
| robot | 165669 | 3.825 / 29.540 | 0.644 / 0.727 | 5.663 / 5.771 |
| route | 174332 | 5.981 / 43.151 | 0.586 / 0.784 | 6.233 / 6.373 |
| rows | 346953 | 24.603 / 581.120 | 0.542 / 0.758 | 19.453 / 20.340 |
| servers | 158190 | 3.516 / 20.594 | 1.192 / 1.567 | 11.794 / 12.177 |
| shopping | 154823 | 4.323 / 39.022 | 0.467 / 0.734 | 12.631 / 13.123 |
| snake | 895953 | 33.600 / 422.772 | 56.377 / 517.159 | 1057.872 / 1183.109 |
| tictactoe | 537837 | 30.716 / 4024.673 | 0.327 / 0.439 | 55.727 / 61.832 |
| trial | 490961 | 29.489 / 83.348 | 3184.768 / 4070.173 | 3243.962 / 4112.337 |
| water | 447591 | 18.714 / 44.785 | 6902.905 / 7250.226 | 7431.367 / 7790.521 |
| wedding | 148887 | 2.688 / 18.515 | 0.303 / 0.430 | 12.047 / 12.124 |

| Rows where AOT is not faster | Cold | Update | Update + answers |
|---|---:|---:|---:|
| None | 0 | 0 | 0 |
