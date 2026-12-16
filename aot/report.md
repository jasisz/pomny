# Measured spike — 2026-12-16

Both examples run end to end through Pomny emission, Aver compilation and
JavaScriptCore with `--maxPerThreadStackUsage=250000`. No example or Aver source
was changed. Outputs, complete traces, reference witnesses and hashes are in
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
