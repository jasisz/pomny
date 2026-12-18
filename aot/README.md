# Pomny AOT

Pomny’s compiler and its validation/reporting tools are written in Aver. The
public command runs the compiler with `aver run`, then the Wasm backend with
`aver compile`:

```sh
AVER=/path/to/aver ./pomny aot examples/love.pomny --out build/aot-love
```

The default `--mode auto` selects the same finite map or expanded/landing form
as `Web.open`. `--mode mapped` and `--mode scoped` force a form;
`--aver-only` stops after writing the Aver package. A refusal is an Aver
`Result.Err` with the parser, expansion, or finite-map diagnostic.

The package contains `compiled.av`, `compiled.wasm`, `ir.json`, the unchanged
`source.pomny`, `manifest.json`, and the imported shared Aver runtime modules.
No Python, native exporter, or generated helper executable is on this path.

## Implementation

- `aver/aotcompiler.av` is the single compiler entry point and representation
  selector.
- `aver/aotmappedencode.av` emits program-dependent byte tables, constants, and
  predicate/value callbacks.
- `aver/aotmappedruntime.av` is the one checked invariant finite-map runtime.
  Generated modules `depends` on it and pass callbacks through the public API;
  no runtime source is pasted into `compiled.av`.
- `aver/aotlandingencode.av` emits the expanded graph and precomputed automatic
  landing data used by the ordinary `Company`/`Machine`/`Flight` path.
- `aver/aotmapexport.av` and `aver/aotscopeexport.av` write the typed IR schema.

Seven-bit table payloads are module-level `Bytes = String.toUtf8("...")`
bindings. Low seven bits occupy UTF-8-safe characters, high bits occupy the
packed plane, and `Bytes.get` reads them. The Wasm backend places the literals
in data segments.

## Compatibility gates

Before extracting the shared runtime, the Aver port was proved byte-identical
to the preserved Python oracle for all 33 examples: `compiled.av`,
`compiled.wasm`, `ir.json`, and copied source all matched. That gate established
the port before the deliberately structure-changing shared-module step. The
post-extraction gates are two-build determinism plus full semantic differential
validation:

```sh
AVER=/Users/szymon.tezewski/PycharmProjects/lumen-rs/target/release/aver \
  aot/check-all

aot/check-exhaustive
aot/check-builds
aot/compare-builds
AOT_CHECK_BASE=build/aot-aver-checks aot/measure-all
aot/report-measurements
aot/repo-audit
```

`check-all` creates demo, 32 independent-Judge, and eight 100-attempt long
histories in Aver; invokes the one thin Wasm loader under JSC stack 250000; and
compares permission, refusal text, ordered answers, and logical kept memory in
Aver at every prefix. `check-exhaustive` enumerates Marriage and Tic-tac-toe
through the loader and has Aver compare the complete reachable graph against
`Web.open`. `check-builds` rebuilds the second copy of every example
after `check-all` made the first and has Aver compare source, IR, and
loader-transported Wasm bytes; `aot/compare-builds` performs the final 99-file
aggregate assertion. `measure-all` records raw host samples, `AotMeasure`
selects the benchmark history and calculates medians, and
`report-measurements` writes both the fresh 33-row table and the preserved
pre-extraction comparison when those samples are available. `repo-audit` feeds the effective `git ls-files`
worktree inventory to Aver, which enforces zero Python and exactly the one
loader JavaScript and writes extension counts.

Repository gates:

```sh
aver verify aver/tests.av --module-root aver -j 1
aver run aver/tests.av --module-root aver
aver run aver/hunt.av --module-root aver -- 1 100 4
aver proof aver/aotstore.av --module-root aver --check-json -o build/aot-store-proof
```

The former hand-written `aot/proofs/FactStore.lean` was deleted. Its write,
reset, and unrelated-slot claims are laws in `aver/aotstore.av`; normal
`aver proof` closes them universally with no sorry or declined obligation.

## Old tool replacement map

All checking, comparison, history generation, profiling interpretation, and
reporting is now Aver. `web/wasm-loader.js` is the sole JavaScript file and only
marshals ABI values, invokes requested exports, times requested calls, or
transports bytes. The browser page’s own inline script remains part of the page.

| Removed file | Replacement command |
|---|---|
| `aot/compile.py` | `./pomny aot PROGRAM.pomny` (`aver/aotcompiler.av`) |
| `aot/compile_scoped.py` | `./pomny aot PROGRAM.pomny --mode scoped` |
| `aot/export_schema.py` | `./pomny aot PROGRAM.pomny` (`AotMapExport` / `AotScopeExport`) |
| `aot/mapped.py` | `./pomny aot PROGRAM.pomny --mode mapped` (`AotMappedEncode`) |
| `aot/mapped_updates.py` | `./pomny aot PROGRAM.pomny --mode mapped` (`AotPlan`) |
| `aot/scoped.py` | `./pomny aot PROGRAM.pomny --mode scoped` (`AotLandingEncode`) |
| `aot/scoped_cases.py` | `./pomny aot PROGRAM.pomny --mode scoped` (`AotLandingEncode`) |
| `aot/symbolic.py` | `./pomny aot PROGRAM.pomny` (`AotData.derive`) |
| `aot/test_symbolic.py` | `aver verify aver/aotdata.av --module-root aver` |
| `aot/make_all_witness.py` | `aver run aver/aotallwitness.av --module-root aver -- plan-suite ...` |
| `aot/make_scope_witness.py` | `aver run aver/aotscopewitness.av --module-root aver -- ...` |
| `aot/check_all.py` | `aot/check-all` |
| `aot/check_scoped.py` | `aot/check-all trial water meadow lights checkers` |
| `aot/check_compiler_equivalence.py` | pre-extraction oracle gate; post-extraction `aot/check-builds` |
| `aot/audit_scoped.py` | `aver verify aver/kepttests.av --module-root aver` and `aot/check-all trial` |
| `aot/flight_check.py` | `aot/check-all lights` |
| `aot/trial_baseline.py` | `aot/check-all trial` |
| `aot/stories.py` | `aot/check-all snake` |
| `aot/reproduce.py` | `aot/check-all` |
| `aot/reproduce_next.py` | `aot/check-all` |
| `aot/reproduce_scoped.py` | `aot/check-all trial water meadow lights checkers` |
| `aot/prove_store.py` | `aver proof aver/aotstore.av --module-root aver --check-json -o build/aot-store-proof` |
| `aot/measure.py` | `aot/measure-all` |
| `aot/measure_next.py` | `aot/measure-all` |
| `aot/measure_scoped.py` | `aot/measure-all trial water meadow lights checkers` |
| `aot/report_all.py` | `aot/report-measurements` (`AotMeasure table` / `compare`) |
| `aot/exhaustive.js` | `aot/check-exhaustive` |
| `aot/generate_histories.js` | `aver run aver/aotallwitness.av --module-root aver -- plan-suite ...` |
| `aot/profile_scoped.js` | `aot/measure-all` (`time` transport, Aver aggregation) |
| `aot/validate.js` | `aot/check-all` |
| `aot/validate_all.js` | `aot/check-all` |
| `aot/validate_mapped_finite.js` | `aot/check-all` |
| `aot/validate_next.js` | `aot/check-all` |
| `aot/validate_scoped.js` | `aot/check-all` |
| `web/memory-check.js` | `aver verify aver/memorytests.av aver/kepttests.av --module-root aver` |
| `web/memory-edge-check.js` | `aver verify aver/kepttests.av aver/captests.av --module-root aver` |
| `web/number-caps-diff.js` | `aver verify aver/captests.av --module-root aver` and `aot/check-all` |
| `web/number-caps-judge.js` | `aver verify aver/captests.av --module-root aver` |
| `web/number-caps-relative.js` | `aver verify aver/captests.av --module-root aver` |
| `web/number-caps-render.js` | `aver verify aver/memorytests.av --module-root aver` |
| `web/number-caps-snake.js` | `aot/check-all snake` |
| `web/memory-ui-fixture.py` | `aver run aver/webfixture.av --module-root aver -- OUTPUT SNAPSHOT.log` |
| `web/memory-ui-check.js` | verified snapshot/renderer contract plus the offline `WebFixture` browser review |

Injected-fault checks are executable and must pass:

```sh
aver run aver/aotvalidate.av --module-root aver -- fault SOURCE PLAN LOADER.tsv
aver run aver/aotartifacts.av --module-root aver -- fault
aver run aver/aotmeasure.av --module-root aver -- fault
aver run aver/webchecks.av --module-root aver -- fault
```

The one remaining capability gap is a browser DOM effect in Aver. Therefore the
old offline animation/layout test is represented by an Aver-built fixture and
manual browser observation; semantic snapshot, landing, malformed-save, cap,
and restore assertions are executable Aver checks. No Python or second
JavaScript checker was retained to hide that gap.

Full results and language coverage are in [all-report.md](all-report.md) and
[language-coverage.md](language-coverage.md).
