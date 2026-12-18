The panel reads `Web.memorySnapshot(game, memory)`. The Wasm export cannot be
named `memory`, because that name belongs to Wasm linear memory.

Snapshot version 1 uses decimal strings for every integer. `scopes` contains
actual shared, independent-part, thing, pair, pair-default, and future-arrival records.
`pairs` counts separate full pair memories; `pairDefaults` counts shared pair
memories. `finishedPairs` counts identity-only exceptions, and
`closedPairColumns` counts arrival boundaries for finished groups. These last
two are bookkeeping, not machine-memory scopes.
Situation labels are already one-based. Sizes belong to individual tables.
The panel says `One of N situations`, keeping the arbitrary label in Details.
`stopped` means the current map row has no outgoing event; `endings` counts
all such rows in that map. Then the panel says `One of M situations where
nothing more can happen` (or `The only situation…` for one). Self-loops are
events too. Symbolic numeric guards are not treated as absent transitions.
`distinctions` contains only literal answers to questions that differ among
those rows; constant, hidden, and field-dependent answers are omitted.
For example, a draw can say `won(x): no · won(o): no` using the program's own
questions. No example names or domain vocabulary participate in this rule.
The map caches these descriptions at construction, including maps reached
later from flight. Inspection only looks up the current row. The cache uses
one scan of map rows and linear comparison of terminal answer rows with a
reference row, without pairwise searches.
Numeric keys contain source indices, view indices, and coefficients; names
are used only for proven aliases of the complete current linear combination.
Definitions are expanded once at open and matched with every source, sign,
coefficient, binding, reset and offset. A count feeding a positive count test
has a `count` qualifier; a known offset stays visible (`length − 1`).
`groupName` is supplied only when the word’s X/Y arguments match the field’s
square. Otherwise groups receive distinct neutral labels. Text keys identify slots.
Scope and fact keys are independent of their displayed descriptions.

`totals.numbers` counts physically stored numeric values. Ordinary zero
entries are omitted. Relative fields omit values above their moving bound
and retain exact zeros when needed. Such scopes declare `numberDefault:
"mixed"` and describe the relative families in `numberDefaults`; other
scopes declare `numberDefault: "0"`. Numeric tables use layout indices as
keys; keys and map nodes are not included in this count. `totals.nonzero`
counts only the stored values that are not zero.
`numberSlots` counts the current numeric layout, including omitted zeros.
Details explain the zero default only when that layout has numeric slots,
and omit empty field totals.
`cap: "-1"` means exact; otherwise `cap` is the saturation value. At that value, `precision` explains
that only a bound remains, and the panel shows `more than N` instead of the
saturated value, or a `>` value in a square grid. Proven per-square names
use `name at (X, Y): value`, with a count qualifier for exact counts.
`totals.texts` counts physical text fields, including unassigned
flight defaults. A text's `state` distinguishes `value`, `unset`, and
`folded` (presence cannot be resolved without the deferred view breakdown).
An empty string with `state: value` is a literal empty text. The inspector
conservatively places texts behind an engine disclosure when the program
contains hidden views; it does not claim that every reader knows them.

`marks` preserves the existing neutral flight total, including small mapped
scopes. `facts` counts explicitly decoded retained places. A scope with
`folded: true` must not be presented as a complete fact list. No answers
contribute to these totals. The allocation counter is bookkeeping.

The immutable descriptions are cached at open. Each inspection walks only
current fields, identities and existing scopes. It performs no state search.

Checks, run from the worktree root, are Aver programs:

```sh
aver verify aver/memorytests.av --module-root aver -j 1
aver verify aver/kepttests.av --module-root aver -j 1
aver verify aver/captests.av --module-root aver -j 1
aver verify aver/tests.av --module-root aver -j 1
aver run aver/webchecks.av --module-root aver -- check
aot/check-all
```

`MemoryTests` owns the snapshot contract. `KeptTests` owns canonical saves,
malformed records, mapped/flight/landing restoration, alternatives, identities,
pairs and continuation. `CapTests` owns exact and relative saturation, sparse
defaults, resets, `apart`, creation, and the independent history judge.
`aot/check-all` supplies every example’s demo plus generated Judge and long
histories, invokes the sole thin Wasm loader at stack 250000, and has Aver
compare permission, refusal, answers, and retained logical memory.

The offline fixture is also built in Aver:

```sh
aver run aver/webfixture.av --module-root aver -- \
  /tmp/pomny-memory-ui.html reports/number-caps/combined.log
```

Open it with `?theme=light` and `?theme=dark`. Aver has no browser DOM effect,
so layout, animation, focus and DOM-identity observation remains a manual
browser review of the production page script; no Python or second JavaScript
checker is retained. The semantic snapshot and renderer data contracts are
executable Aver checks. These commands require no network access.

Presentation uses one surface, inline situation counts, compact value rows,
and one bottom Details disclosure for all expressions, counts and folded
views. Default numeric fields have no rows. Small sparse groups show their
coordinates; larger groups form grids. Relative caps describe their moving
default in both the main panel and Details, including families with no stored
entries. Other missing fields are zero. A highlight
has an explicit normal end state, no fill, and a 260 ms cancellation timer
so offscreen captures cannot retain its starting color.

The offline UI fixture accepts `?theme=light` or `?theme=dark`, plus
`&show=snake&step=0` to view a snapshot or `&show=all` for a review sheet.

Relative caps require positive unit sums used only in comparisons with one
exact threshold, a monotone threshold with literal bounded gains, and whole
counter resets. On every event without a reset, the smallest counter gain
must be at least the largest threshold gain. Every map layout must isolate
the whole counter and retain the threshold as an exact field. Unknown gains,
exact reads, subtraction consumers, partial resets, separate views and new
identities keep the existing representation. Raw flight stays exact; landing
packs its values using the new map's defaults. No population bound is assumed.

Mapped saves include relative defaults in their layout stamp.
