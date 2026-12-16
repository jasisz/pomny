Saving with and without a map
============================

`Kept.write(mark, now)` writes current memory. `Kept.read(mark, company, text)`
uses the matching program to rebuild derived flight machines. `Web.back`
recomputes the company's tally, as it does for mapped memory. The program mark
and body checksum must match; there is no migration or compatibility matching.

Mapped `made`, `person`, `part`, `thing` and `about` records retain their layout.
Names and texts escape `%`, tab and newline as `%25`, `%09` and `%0A`.
Flight scopes prepend `far` or `near` with counts of common alternatives and
separate lives. `common` records contain integer places; each `life` has a day
count and each `day` contains place/value pairs. Empty lists and boundaries
between alternatives, people and groups of writes are preserved.

A `Far` machine is derived from its current world and the program. A `Near`
place retains the world from which its small map was built. That origin stays
constant while mapped memory advances; restoring rebuilds that same map and
uses the saved memory directly in its coordinates. No event history is saved.
The origin is needed because a current map index alone cannot reconstruct a
map drawn partway through flight.

Readers check record order, integer syntax, counts, world dimensions, indices
and numeric field counts, then require canonical re-encoding. Unknown,
incomplete or corrupt records return no memory; the page starts fresh.

Offline checks, from the repository root:

```sh
AVER=/Users/szymon.tezewski/PycharmProjects/lumen-rs/target/release/aver
"$AVER" verify aver/tests.av --module-root aver -j 1
AVER="$AVER" sh web/build.sh
JSC=/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc
for name in coffee marriage fridge water bills purse letter bank party dance love wedding chat boxes lights tictactoe rows snake meadow checkers cards trial flight robot grammar; do
  "$JSC" --maxPerThreadStackUsage=250000 web/memory-check.js -- build/web.optimized.wasm "examples/$name.pomny" 4
done
"$JSC" --maxPerThreadStackUsage=250000 web/memory-edge-check.js -- build/web.optimized.wasm
```

`aver/tests.av` includes `KeptTests`: flight starts, numbers, texts, alternatives,
`apart`, company identities/pairs, new things, landing and continuation,
malformed records with valid checksums, and program mismatch. The ordinary
engine suite and all changed modules are reached by the same verify command.
The existing expensive-case budgets are unchanged; the round-trip helper has
its own budget because it rebuilds and compares memory after every event.

`memory-check.js` reports UTF-8 `saved_bytes`, restore count, permission probes,
and separate opening/restoration timings. An optional final argument `open` prints only
the opening time, including start and the first save, for comparison with a
baseline engine. Example saves after its supplied accepted sequences:

| Example | Events | Bytes |
| --- | ---: | ---: |
| lights | 3 | 108 |
| water | 3 | 220 |
| checkers | 4 | 709 |
| trial | 4 | 817 |

Verified on 2026-12-16 with the specified release CLI: 18,492 verify cases
passed, zero failures or unanswered cases, and 673 existing `when` exclusions.
All 25 examples passed on the 250,000-byte stack: 460 restores and 3,106
permission comparisons, plus 517 edge assertions. The generated page was
rebuilt and checked for the normal saved-text status.

Three alternating opening runs against the engine embedded in main 9a2157f
gave these medians on this machine (opening includes start and the first save):

| Example | Baseline | Updated |
| --- | ---: | ---: |
| tictactoe | 4.418 s | 4.412 s |
| checkers | 3.107 s | 3.104 s |
