# Trial execution — 2026-12-17

Trial, Dance and Party now compile unchanged to standalone Aver modules and Wasm.
Trial includes shared, doctor, patient and doctor–patient scopes, numeric arguments
and caps, text, creation, name validation, aggregate reads and forgetting. Dance
and Party use the same generator, with no program-specific compiler branches.
No examples or existing engine semantics were changed. No network, commits or
stash were used.

| Program | Generated Aver bytes | Wasm bytes | Cold ms, AOT / engine | Mixed event µs, AOT / engine |
|---|---:|---:|---:|---:|
| Trial | 445,071 | 383,208 | 4.38 / 59.51 | 465.21 / 1287.81 |
| Dance | 93,185 | 123,337 | 1.58 / 14.77 | 160.69 / 348.85 |
| Party | 69,888 | 106,426 | 1.37 / 14.15 | 27.91 / 38.32 |

Sizes include the generated collection machinery and read-only state serializer.
Shared helper source adds 12,891 bytes per isolated output directory. The generic
interpreted-engine comparator is 590,383 Wasm bytes and reads the unchanged Pomny
source at startup. No Binaryen pass was used. Rebuilding with the documented
compiler wrapper reproduced all three delivered source files and Wasm files
byte for byte.

Measurements were sequential on arm64 macOS 27.0, using JavaScriptCore with
`--maxPerThreadStackUsage=250000` for both AOT and the engine. Cold time is the
median of seven fresh processes and includes Wasm compilation, instantiation,
metadata/program loading and initial state creation. File reads, process launch,
and the engine input string transfer are excluded. Mixed event times are medians
of five warmed rounds of `happen` plus a state projection across preconstructed
states and argument lists; returned states escape through a 64-entry ring.
Answer rendering and serialization are outside timing; aggregate maintenance
inside `happen` is included. AOT uses 3,000 calls per round and the engine 300.
Trial uses the supplied 57-attempt demo, Dance and Party their first 174-attempt
random history. Entity counts and event mixes differ between programs, so compare
AOT with engine within each row. These are local measurements, not mobile results.

Accepted / refused event medians in microseconds:

| Program | AOT accepted | Engine accepted | AOT refused | Engine refused |
|---|---:|---:|---:|---:|
| Trial | 503.35 | 1441.12 | 1.26 | 1.65 |
| Dance | 251.85 | 520.35 | 4.42 | 5.00 |
| Party | 47.82 | 64.16 | 0.85 | 1.34 |

**Validation and retained memory.** Every prefix, including initialization and
refusals, compares ordered answers and the exact physical logical stores against
`Company.fly(source, 0)`: shared memory, each stored cell's identity/facts/sums/texts,
people in arrival order, automatic-name counter, aggregate tally, column defaults,
finished exceptions and closed-column boundaries. Derived interpreter machine
caches are excluded from this relation. Landing is disabled, as in the previous
Lights Out/reference Trial stage. Numeric values are compared losslessly; the
validator preserves decimal digits before JavaScript JSON parsing.

| Program | Histories | Attempts | Accepted | Refused | Attempts also checked by Judge |
|---|---:|---:|---:|---:|---:|
| Trial | 21 | 3,464 | 2,087 | 1,377 | 2,296 |
| Dance | 7 | 1,524 | 1,165 | 359 | 1,044 |
| Party | 7 | 2,124 | 1,287 | 837 | 1,044 |

All **7,112 attempts** passed with the small stack. The independent fixed-cast
Judge supplies additional permission/answer checks for 4,384 attempts, using the
existing `Hunt.differ` treatment of omitted quiet answers. Its cast is fixed;
large-scale histories, invalid API inputs and reused names are checked against
the interpreter, without claiming that the Judge models those dynamic identities.
The AOT-to-engine comparison itself is exact, including refusal text and ordering.

The histories exercise amendment/resets, old-state increments, cap saturation,
all three result values, reporting the wrong arm, illness, envelope opening,
second-doctor restrictions, stopping, locking/revealing, Unicode and quoted text,
reserved answer words used as text, automatic names, duplicate/bad/reserved names,
missing/extra arguments, unknown events, malformed/below-minimum numbers, and
stocks of `999999999999999999999999`. Random histories use fixed seeds.

Two scale histories create **96 patients and 64 doctors**, in both arrival orders.
Their 6,144 potential doctor–patient relationships retain **zero explicit pair
memories**, 96 shared column defaults and 323 shared/single/partial template cells.
There is no retained members × books table. A pair is stored when it differs
from its column default; equality removes its exception. Finished-pair markers
and retired-column boundaries prevent deleted relationships from reappearing.
Answer traversal can still enumerate possible pairs, and aggregate maintenance
can therefore cost quadratic time even though retained pair memory is sparse.
The counts above describe logical records, not GC heap bytes.

A separate lifecycle audit checks 24 owed-payload deletion cases. Withdrawal
retains the patient and payload while a safety report is owed; the correct report
removes every occurrence of the identity and payload from current state. Reuse
histories recreate Trial patients twice and Dance/Party guests twice after
forgetting. No patient remains after the completed Trial lifecycle histories;
all guests disappear at the end of the Dance/Party lifecycle histories. Test
traces intentionally retain old snapshots outside the delivered current state.

**Implementation.** `AotScopeExport` expands scopes at compile time. The Python
emitter generates ordinary Aver functions for acyclic predicates, numeric guards,
resets/gains/caps, text selection and the reference conservative forgetting
analysis. It specializes the relevant functions from current `Company` source
against generated scope functions and small immutable metadata. Generated modules
depend only on `AotStore`, `AotTables`, `Numeric` and `MemoryJson`: there is no
parser, rule AST evaluator, state-graph search, Flight or Machine in delivery.
The initial call loads metadata; no Pomny compilation occurs on the device.

Outputs, full traces, source/IR hashes, timing samples, audit and progress are in
`build/aot-trial/`. Each delivered directory contains `source.pomny`, `ir.json`,
`manifest.json`, `compiled.av`, helpers and `compiled.wasm`. Reproduction is in
[aot/README.md](README.md). These generated build outputs are ignored by Git;
compiler, harness, fixtures and this report are ordinary worktree files.

**Post-rebase checks.** Snake and Lights Out were rebuilt and checked before
starting scoped implementation. Snake: 12,738 finite transition slots, 599,170
symbolic numeric equations, 50,952 numeric samples and 61,424 history attempts.
Lights: 25,600 local attempts and 84,320 history attempts. Both passed at the
250,000-byte JSC stack. Their new medians were 26.86 ms / 3.601 µs for Snake and
0.92 ms / 0.741 µs for Lights. `aver/tests.av` passed 20,096 cases, with 1,038 guarded
skips and zero failures. Existing Aver/Lean helper proofs passed. The new witness
and dependency verification passed 19,750 cases, 1,038 guarded skips, zero failures;
each isolated delivered helper suite passed 263 cases, 125 skips, zero failures.

**What remains.** Love and Court need a different `apart` execution mechanism.
Trying their unchanged sources through the same compile-time `Company.fly` path
produced, respectively, the existing ambiguous `number of` diagnostic and the
existing unsupported-`apart` diagnostic. They were not changed or special-cased.
Recursive rule fixed points, future queries and separate participant histories
are rejected by this backend. The shared `Mind` carrier still has empty numeric
or text fields in scopes that do not use them; field specialization and reducing
repeated forgetting/aggregate work are possible optimizations. This stage supplies
execution and differential evidence, not an unbounded-history theorem, an exact
Wasm certificate, or a Trial observer-noninterference proof.
