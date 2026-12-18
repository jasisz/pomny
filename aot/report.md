# Measured spike — 2026-12-16

Both examples run end to end through Pomny emission, Aver compilation and
JavaScriptCore with `--maxPerThreadStackUsage=250000`. No example program or Aver
compiler/runtime source was changed. Outputs, complete traces, reference witnesses and hashes are in
`out/<program>/`. No network was used.

| Measurement | Marriage | Tic-tac-toe |
|---|---:|---:|
| Situations | 2 | 4,523 |
| Event attempts compared | 4 | 81,414 |
| Accepted / refused | 2 / 2 | 16,167 / 65,247 |
| Additional invalid-event checks | 6 | 13,569 |
| Generated module source | 2,855 B | 290,740 B |
| Wasm, without Binaryen | 15,236 B | 789,337 B |
| Table words | 3 | 34,677 |
| Table integer-value bytes, at 8 B/word | 24 B | 277,416 B |
| Packed payload bits, expressed as bytes | 18 B | 208,062 B |
| Median cold start, seven fresh processes | 0.82 ms | 14.00 ms |
| Median event call | 199.7 ns | 187.9 ns |

The tic-tac-toe helpers add 6,631 source bytes. Its compiler/derivation/witness
run took 5.906 seconds using the native Pomny CLI. Exhaustive Wasm validation
takes about nine seconds. Cold samples ranged from 10.14 to 15.78 ms; event
samples ranged from 182.6 to 194.1 ns. These are local arm64 macOS measurements,
not an on-device mobile result.

Cold time includes Wasm compilation, instantiation, `load()` and `start()`,
excluding file reads and process launch. Event time includes `happen`, a state
projection, unboxing and JS/Wasm calls, excluding answer rendering. Input states
and event carriers are preconstructed, and attempts include refusals. Table byte
counts describe integer values, **not total heap allocation**: boxed Int carriers,
Vector references/headers and initialization lists are additional. Six bytes per
48-bit word is the logical payload size, not a separately delivered file.

Every situation's answers and every event's permission, corresponding successor
and successor answers agree with the reference APIs. All 4,523 rows are reachable.
The isolated delivered dependency closure is `Compiled`, `AotTables`, `MemoryJson`;
Wasm imports are empty. Table literals contain at most 64 words. A separate
two-part fixture (`State.At(Int, Int)`, two situations each) passes all 12 attempts
and 12 invalid attempts over its four product states.

## Kept state and forgetting

These are actual Wasm play traces; each number is the **entire current logical
state**, `State.At(number)`:

| Game | State trace |
|---|---|
| X wins row 1 | `0 → 1 → 10 → 83 → 341 → 1122` |
| X wins row 2 | `0 → 2 → 18 → 140 → 515 → 1122` |
| O wins column 2 | `0 → 1 → 12 → 96 → 412 → 1271 → 2253` |
| Draw | `0 → 1 → 12 → 100 → 430 → 1269 → 2535 → 3812 → 4365 → 4522` |

Exactly three table situations are terminal: X win `1122`, O win `2253`, draw
`4522`. Each refuses every event and reports all 18 board-cell answers as
`hidden`; only the two winner answers remain visible. Distinct X-winning boards
have the same retained state. This describes the current state; the demonstration
host intentionally saves traces, and those historical copies are outside the
forgetting claim.

## What certification established

`aver compile --certify --examples` produced the marriage package. An offline
build of the independent verifier checked it with one Lean worker, including the
final fresh kernel replay:

```text
CERTIFIED (4 certified functions, level L1;
  law-claims: 3 of 3 credited;
  bridged-laws: 2 of 2 credited;
  source-bridges: 4 of 4 credited)
```

The exact marriage Wasm SHA-256 is
`0e972258b0327ca283d1d395f921fd347e6a0585363547a7872e036a4ade3c23`.
The proof build took 172.8 s, witness check 1.2 s, audit 8.9 s, and final replay
73.3 s. The supplied compiler emitted schema 10; the repository guide still
described schema 9.

The credited functions are `AotTables_digit`, `AotTables_follow`,
`AotTables_values`, and `AotTables_answer`. `digit` has an adequate bridge
(correct if it returns); the other three have exact source bridges. The two
bridged laws are `AotTables.follow.refusedKeeps` and
`AotTables.follow.acceptedTarget`. `happen.refusal` is a credited universal source
law with **no bridge to the generated API's bytes**. L1 retains the verifier's
explicit integer runtime-contract premises.

Required API byte credit is **0/5** for `start`, `load`, `may`, `happen`, `answers`.
Concrete Aver-side blockers, preserved in the manifests:

- `start`, `state`, `part0`, `may`, `happen`, `answers`, `target0`: `type State has
  a special representation` for the one-constructor state representation.
- The isolated `vectorGet` and `mapGet` probes: `Call Builtin(Vector.get)` and
  `Call Builtin(Map.get)`. Thus indexing also blocks a representation workaround.
- `next0Load` and `said0Load`: plans call function indices that the optimized
  module does not contain. The report describes their inlined callees as absent.
- JSON presentation additionally encounters `BufFinalize`, `StrCode1`,
  `String.charAt`, `String.join`, tuple and raw-i64 limitations.

There is **no claim of certified whole-program behavior**, and no history-induction
theorem in this spike. Translation validation is against the final Pomny reference
machine, after its future-query handling and merging.

## Verification

- Changed modules and dependencies, via `aver verify aver/pomny.av`: 19,463 passed,
  948 guarded cases skipped, **0 failures**.
- `aver verify aver/tests.av`: 19,863 passed, 948 guarded cases skipped,
  **0 failures**.
- Generated tic-tac-toe module and helpers: 69 passed, 44 guarded cases skipped,
  **0 failures**.
- Exhaustive Wasm checks, cold starts, 1,000 reset/long-play sessions per program,
  and the win/draw demonstrations passed at the requested stack limit.

**Honest claim:** These Pomny programs were compiled ahead of time into Aver
modules retaining only situation identifiers, and every delivered finite-table
situation and event attempt was checked against the Pomny reference machine.

Next: admit the actual state/indexed-table representation and its source bridges
in Aver, then prove a reusable history induction from the finite correspondence
validator. No Aver changes were made here.


## Snake — numeric mapped stage

Completed before starting the flight stage, using the same 250,000-byte JSC stack.
The 66-situation map has 193 events, 129 questions and a 130-slot numeric layout:
one exact growth counter, 65 constant-capped fields and 64 relative fields. The
retained state contains one situation plus non-default numeric entries. At most
64 entries were retained in the tested histories (the initial explicit relative
zeros); this is not a measurement of Map/GC allocation overhead.

| Measurement | Snake |
|---|---:|
| Generated module | 2,797,730 B |
| Wasm | 3,898,099 B |
| Shared helper sources | 11,771 B |
| Table integer-value bytes | 124,608 B |
| Unique guard / update / answer functions | 193 / 193 / 130 |
| Median cold start, seven fresh processes | 30.94 ms |
| Median mixed event call | 5.962 µs |
| Accepted event call | 10.276 µs |
| Refused event call | 0.272 µs |
| Full Wasm validation plus benchmark run | 51.56 s |

Cold timing definitions match the earlier spike. Event timings use preconstructed
states and event carriers from real histories and include one situation projection,
JS/Wasm calls and retaining returned states in a 256-entry ring. Complete sparse
entries are inspected outside timing. All three event distributions use 2,048-entry
index schedules; the mixed schedule is 52.93% accepted. Five interleaved rounds
use 20,000 mixed/refused calls and 10,000 accepted calls after warmup. Table bytes
exclude boxed integers, vectors, Map nodes and GC overhead. Largest table literal:
64 words. This first lowering emits all numeric assignments in each of 193 shared
update functions; its 2.8 MB source size is an optimization opportunity.

Exhaustive and symbolic checks:

- All **12,738** finite situation/event slots, including **8,129** finite refusals;
  the actual Wasm target, guard and update table indices were checked. All **8,514**
  answer table indices were checked. Another 198 invalid-event attempts passed.
- All **4,609** candidate transitions were audited symbolically against raw final
  machine data: **599,170** slot equations, **299,585** cap applications,
  **15,072** equations with resets, **294,976** relative packs and **304,194** ordinary
  zero-default packs. Guard and answer expressions were audited too. Coefficient
  reconstruction uses exact arithmetic, not test values. Every read uses the old
  layout; packing refers to the updated threshold.
- Six universal helper source laws passed `aver proof --backend aver --check-json`:
  `clip.exact`, `clip.saturation`, `read.ordinaryDefault`, `read.relativeDefault`,
  `relative.omittedAbove`, `relative.retainedBelow`. Zero open laws. This is source
  proof credit, not a source bridge to delivered Wasm.
- Mutation tests reject a lost reset, wrong increment, lost cap, ordinary-zero
  substitution for a relative read, wrong moving default, new-state read, wrong
  packing threshold and wrong transition target.

Sampling against the actual engine:

- **50,952** event attempts: four numeric assignments at every finite situation,
  including zero, mixed boundary values, 20 and values around 10^12. Permissions,
  exact retained sparse entries, successor situations and current answers agree.
- **61,424** attempts across **16** deterministic histories: **33,456** accepted and
  **27,968** refused. Each grows to length **20**, then makes **32** laps through all
  64 cells, with repeated starts, attempts onto food/current cells, nonadjacent
  moves, invalid event numbers and an arbitrary suffix. Every prefix compares
  the complete numeric state and all answers with `Board`/`Machine`; explicit
  relative zero entries are included. Resets start from the same immutable tables.

Verification at this stage: changed modules/dependencies **19,608 passed**, 1,012
when-skips; `aver/tests.av` **20,008 passed**, 1,012 skips; generated module/helpers
**201 passed**, 99 skips. **Zero failures** in all three suites.

**Honest claim:** Snake runs from an ahead-of-time finite map and compiled numeric
functions. Every finite table slot was checked, every emitted numeric rule was
validated symbolically, and the delivered Wasm agreed with the engine on the
reported numeric samples and long histories. The front-end derivation, a checked
history induction and complete exact-byte API certification remain outside this
claim. Existing Aver state/indexing bridge limitations have not been changed.

## Lights Out — flight functions

Completed after Snake. Compilation calls `Program.make` and emits ordinary Aver
functions directly from its acyclic expression graph; it never derives a
situation graph. There are 586 shared expression functions, 50 events and 25
questions. The delivered state contains only nonzero facts from 25 Boolean slots.
No generic expression evaluator or event history is delivered. Dependencies are
`Compiled`, `AotStore`, `AotTables`, `Numeric`, `MemoryJson`; Wasm imports are empty.

| Measurement | Lights Out |
|---|---:|
| Generated module | 57,918 B |
| Wasm | 38,003 B |
| Shared helper sources | 12,891 B |
| Situation rows / table payload bytes | 0 / 0 |
| Median cold start, seven fresh processes | 1.72 ms |
| Median mixed event call | 1.079 µs |
| Accepted event call | 2.088 µs |
| Refused event call | 1.562 µs |
| Full Wasm validation plus benchmark run | 40.36 s |

All runs used JSC's 250,000-byte stack. Cold samples ranged from 1.08 to 2.48 ms.
Event measurement uses the same result-retention method as Snake, with 200,000
warmup calls per distribution and five interleaved rounds of 1,000,000 calls each.
The mixed schedule is 44.24% accepted. These are host-inclusive, JIT/GC-sensitive
measurements on this machine: the mixed result is below both separate-subset
results, so the three numbers must not be interpreted as additive operation costs.
Answer rendering and inspecting retained facts are outside the timed interval.

Exhaustive local checks and structural validation:

- Every event's emitted write agrees with the raw lowered engine action. The
  expression call graph is acyclic; each permission depends only on its own fact,
  and every lamp answer depends on precisely its geometric neighborhood.
- All **512** local fact assignments (four corners × 8, twelve edges × 16,
  nine interior cells × 32) were checked against the engine, including all 50
  event attempts per assignment: **25,600** attempts. Each lamp's relevant Boolean
  truth table is covered. This is not enumeration of all 2^25 global states.
- The sparse fact store is specified directly by Aver laws for writing a
  nonzero value, resetting with zero, and preserving an unrelated slot. Normal
  `aver proof aver/aotstore.av --module-root aver --check-json` closes all of
  them universally with zero sorries and zero declined obligations. The former
  hand-written `aot/proofs/FactStore.lean` and Python proof driver were deleted;
  Pomny has no side proof language beside the Aver source.

Sampling against the engine and independent puzzle rules:

- **84,320** attempts across **16** deterministic random/adversarial histories:
  **37,566** accepted, **46,754** refused. Every prefix compares permissions,
  complete retained facts and all answers with `Flight.open(source, 0)`, asserting
  that the engine never lands. An independent geometric lamp model checks every
  observed answer. Invalid event IDs and repeated tap/untap attempts are included.
- At most **25** facts were retained. Every history ends with all facts removed
  and the initial answers restored. Compared engine memory is its shared store
  normalized to nonzero entries, not the memory of automatic landing mode.

Verification: changed modules/dependencies **19,672 passed**, 1,038 when-skips;
`aver/tests.av` **20,072 passed**, 1,038 skips; generated module/helpers **263 passed**,
125 skips. **Zero failures**. The combined source/model proof gate passed.

Water and Meadow were tried with `--flight` and rejected before emission: Water
needs recursive fixed-point compilation; Meadow needs future-query reachability
compilation. Neither extension is cheap enough to include in this stage. They
have no delivered artifact or benchmark here.

**Honest claim:** Lights Out runs ahead of time as ordinary fact-update and answer
functions without state enumeration. Structural checks and exhaustive local truth
tables cover its Boolean rules; sampled full histories agree with flight memory
and an independent lamp model. No checked unbounded history theorem or complete
Wasm API certificate is claimed.

## Trial — stopped at the reference baseline

No Trial runtime was emitted. Both `--numeric` and `--flight` currently reject
the source with `somebody has to play those who come`, before writing output.
The completed intermediate is a reproducible engine/judge harness and an actual
scope inventory from `Company.fly(source, 0)`:

| Scope template | Boolean fact slots | Numeric sums | Carried-text slots | Events | Questions |
|---|---:|---:|---:|---:|---:|
| Shared | 7 | 11 | 0 | 34 | 10 |
| Doctor | 8 | 0 | 0 | 40 | 0 |
| Patient | 25 | 6 | 1 | 55 | 19 |
| Doctor–patient pair | 25 | 6 | 0 | 66 | 1 |

These are lowered template capacities, not live-state byte sizes or a global
finite graph. All recorded scopes remained in flight throughout the baseline.

- Supplied `trial.events`: **57** attempts, **51** accepted and **6** refused;
  maximum **6** retained identities and **9** pairs.
- Additional lifecycle history: **35** attempts, **33** accepted and **2** refused;
  maximum **3** retained identities and **2** pairs. It includes deliveries of
  10^12, three daily doses, text values `no` and `hidden` distinguished from answer
  tags, Unicode text, wrong-arm reporting, same-doctor confirmation refusal,
  withdrawal, close, lock and reveal.
- Permissions and answers agree with the independent history judge at every
  prefix of both histories; refused attempts leave the complete engine state
  equal. The judge shares the reader and uses a fixed finite cast. `Hunt.differ`
  permits omission of quiet no/none/hidden answers. This is **92 sampled reference
  attempts**, not exhaustive coverage and not an AOT differential check.
- After Ewa withdraws, her pairs disappear but her identity remains while a
  safety report is owed. Her note answer becomes `none`, while the raw note is
  **still retained** in flight memory. A report for the wrong arm is refused.
  After the correct report, Ewa and the note payload are absent from serialized
  memory, and the shared harm count remains 1. Jan's later withdrawal removes
  his identity and pairs; the shared left count remains 2. These lifecycle
  observations are explicit assertions in the baseline script.

Reference-only native runs took approximately 0.35 s and 0.18 s, including open,
judge comparisons and snapshot export. They are **not** cold-start or event
benchmarks of compiled Trial. AOT source/Wasm size, small-stack runs, cold start
and per-event time are all **not available** because no Trial artifact exists.

The new reference module and dependencies passed **19,536** verification cases,
948 when-skips, **0 failures**. The full `aver/tests.av` suite was rerun at this
stopping point: **20,072 passed**, 1,038 when-skips, **0 failures**.

The remaining implementation starts at scoped emission: numeric argument gains
and guards, text selection and retirement, aggregate reads from old state,
anonymous template cells copied on creation, role-aware dispatch into every
relevant scope, and deletion followed by retallying. None is supplied by the
closed numeric or Boolean-flight emitters. A compiled entity driver and a
correspondence validator must precede long random histories and small-stack
measurement. Unbounded identity invariants and observer-specific information-flow
proofs are also not done.

**Honest claim:** Trial has a tested reference baseline and scope inventory ready
for the next implementation stage. It has no compiled execution or certification
claim.


The subsequent Trial execution stage is complete for Trial, Dance and Party; see [the 2026-12-17 report](trial-report.md). The reference-only Trial status above describes the earlier stage.
