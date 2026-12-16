Saving with and without a map
============================

`Kept.write(mark, now)` writes current memory. `Kept.read(mark, company, text)`
uses the matching program to rebuild derived flight machines. `Web.back`
recomputes the company's tally, as it does for mapped memory. The program mark
and body checksum must match; there is no migration or compatibility matching.

Mapped `made`, `person`, `part`, `thing` and `about` records retain their layout.
Numeric memory fields in `part` and `thing` use ordered `index:value` pairs;
absent indices mean zero. The same sparse encoding applies in flight.
Both modes use save format version 3; earlier stamps start fresh.
Lazy pair saves additionally begin the body with `pairs\t1`. Each `default`
record identifies a view and second endpoint and is followed by its shared
pair memory; `finished` records contain just a view and the two identities.
A `closed` record stores a view, second endpoint and a boundary in the current
arrival-ordered person list; older implicit pairs are finished. Departures
adjust the boundary, and new arrivals remain outside it.
Current-version saves without `pairs\t1` still load with no defaults: an old
missing pair remains finished. Older engines reject the new record format.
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

Readers check record order, integer syntax, counts, world dimensions, situation
indices and sparse numeric layout indices, then require canonical re-encoding. Unknown,
incomplete or corrupt records return no memory; the page starts fresh.

Offline checks, from the repository root:

```sh
AVER=${AVER:-aver}
"$AVER" verify aver/tests.av --module-root aver -j 1
AVER="$AVER" sh web/build.sh
JSC=${JSC:-jsc}
for name in coffee marriage fridge water bills purse letter bank party dance love wedding chat boxes lights tictactoe rows snake meadow checkers cards trial flight robot grammar; do
  "$JSC" --maxPerThreadStackUsage=250000 web/memory-check.js -- build/web.optimized.wasm "examples/$name.pomny" 4
done
"$JSC" --maxPerThreadStackUsage=250000 web/memory-edge-check.js -- build/web.optimized.wasm
```

`aver/tests.av` includes `KeptTests`: flight starts, numbers, texts, alternatives,
`apart`, company identities/pairs, new things, landing and continuation,
malformed records with valid checksums, and program mismatch. The ordinary
engine suite and all changed modules are reached by the same verify command.
The round-trip helpers have explicit step budgets because they rebuild and compare memory after every event. Lazy-pair checks also compare complete logical memories against the eager update path and load a frozen eager save.

`memory-check.js` reports UTF-8 `saved_bytes`, restore count, permission probes,
and separate opening/restoration timings. An optional final argument `open` prints only
the opening time, including start and the first save, for comparison with a
baseline engine. Example saves after its supplied accepted sequences:

| Example | Events | Bytes |
| --- | ---: | ---: |
| lights | 3 | 108 |
| water | 3 | 220 |
| checkers | 4 | 707 |
| trial | 4 | 739 |

Verified after integration on 2026-12-16 with the release CLI:

- Engine suite, including changed modules and `KeptTests`: 18,735 cases passed.
- Number caps suite: 18,460 cases passed, now restoring before continuation
  in mapped, flight and landing histories, with explicit capped-value and
  sparse-zero round trips.
- Memory suite: 18,230 cases passed.

Each suite had zero failures and 673 existing `when` exclusions. All 25 examples
passed on the 250,000-byte stack: 460 restores and 3,106 permission comparisons,
plus 697 edge assertions and 3,856 production renderer checks. Six combinations
of prior format and execution mode were checked to start fresh. The page was
rebuilt from the merged sources. Against the engine embedded in 9a2157f,
all 26 baseline comparisons (25 examples plus the longer snake sequence)
agreed: 129 prefixes and 7,956 event probes. The independent history judge
agreed on all 25 examples, eight attempts each, using JavaScriptCore's default
stack. Its water case exceeds a 250,000-byte stack in both the merged build
and a fresh build of pre-merge 4e0b646; the 25 public-engine save/restore checks
and baseline comparisons all use the required small stack.

Three alternating opening runs against the engine embedded in pre-merge
4e0b646 gave these medians (opening includes start and the first save):

| Example | Before merge | Merged |
| --- | ---: | ---: |
| tictactoe | 4.472 s | 4.423 s |
| checkers | 3.114 s | 3.112 s |
