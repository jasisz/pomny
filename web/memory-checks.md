The panel reads `Web.memorySnapshot(game, memory)`. The Wasm export cannot be
named `memory`, because that name belongs to Wasm linear memory.

Snapshot version 1 uses decimal strings for every integer. `scopes` contains
actual shared, independent-part, thing, pair, and future-arrival records.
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

`totals.numbers` counts physically stored numeric values. Zero entries are
omitted and every scope declares `numberDefault: "0"`. Numeric tables use
layout indices as keys; keys and map nodes are not included in this count.
`totals.nonzero` therefore equals `totals.numbers`.
`numberSlots` counts the current numeric layout, including omitted zeros.
Details explain the zero default only when that layout has numeric slots,
and omit empty field totals.
`cap: "-1"` means exact; otherwise `cap` is the saturation value. At that value, `precision` explains
that only a bound remains, and the panel shows it next to the value or as a
`>` value in a square grid. `totals.texts` counts physical text fields, including unassigned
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

Checks, run from the worktree root:

- `aver verify aver/memorytests.av --module-root aver -j 1` covers the new
  modules and the public export's focused cases.
- `aver verify aver/tests.av --module-root aver -j 1` covers the engine suite.
- `aver verify aver/captests.av --module-root aver -j 1` checks threshold
  boundaries, long increments, resets, exact reads, subtraction, creation,
  independent participants, sparse defaults, and the history judge.
- `web/memory-check.js` is a JavaScriptCore script taking Wasm path, example
  path, and move limit (4). It prints the initial snapshot and every accepted
  move, checks totals and expected situations, and checks that inspection
  leaves saved memory, answers and allowed events unchanged. It also restores
  every checkpoint, compares answers, allowed events and the complete panel,
  and continues both the uninterrupted and restored memories through the
  original, reversed and repeated event sequences. Corrupt and truncated
  saves must start fresh. Run each of the
  25 examples separately with `--maxPerThreadStackUsage=250000`; concatenate
  outputs into `reports/number-caps/after-<example>.txt`. Check for `PASS`:
  some JavaScriptCore builds return status zero even after `quit(1)`.
  For finished tic-tac-toe paths, pass `9 snapshots tictactoe-win` or
  `9 snapshots tictactoe-draw` after the example path. Save these runs as
  `after-tictactoe-win.txt` and `after-tictactoe-draw.txt` for the UI fixture.
- `web/number-caps-diff.js BEFORE.wasm AFTER.wasm EXAMPLE` compares answers,
  all button probes and concrete sequence events at every prefix, and checks
  mapped and flight save/restore. Use `snake-long` for the supplied event file.
- Compile `aver/hunt.av` to Wasm, then run `web/number-caps-judge.js WASM
  EXAMPLE` for eight short independent judge attempts per example. Longer
  focused histories are in `captests.av`; no judge semantics were changed.
  Use JavaScriptCore's default stack for the independent judge: its water
  history exceeds 250,000 bytes in both pre-merge and merged builds.
- `web/memory-edge-check.js` takes the Wasm path and checks replacement,
  deletion, empty and long text, eight identities with 28 pairs, restoration,
  a flight-to-map transition, separate lives and correlated alternatives,
  capped counters with sparse zeros in both modes, and malformed records with
  correct checksums on the same small stack.
- `python3 web/memory-ui-fixture.py /tmp/pomny-memory-ui.html` creates an
  offline fixture using those real snapshots and the production renderer/CSS.
  Its optional second argument is a snapshot directory or a combined log.
  Open the file in a browser to run `memory-ui-check.js`. The fixture constrains
  the panel to 390 pixels and reports DOM identity, focus, disclosure,
  animation, grouping, and layout checks. Run with both color themes.

Use the local Aver release binary specified for this worktree. Run the heavy
commands one at a time. These checks do not require a network connection.

Presentation uses one surface, inline situation counts, compact value rows,
and one bottom Details disclosure for all expressions, counts and folded
views. Default numeric fields have no rows. Small sparse groups show their
coordinates; larger groups form grids. Details disclose the proved zero
default. A highlight
has an explicit normal end state, no fill, and a 260 ms cancellation timer
so offscreen captures cannot retain its starting color.

The offline UI fixture accepts `?theme=light` or `?theme=dark`, plus
`&show=snake&step=0` to view a snapshot or `&show=all` for a review sheet.
