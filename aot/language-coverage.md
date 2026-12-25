# Language coverage audit

This inventory follows `README.md` (Reading the language / What it works for),
`Reader` declaration handling, every `Grammar.Expr` constructor, and the lowered
`Program.Said`, `Program.Thing`, and `Lives.Word` variants. It describes compiler
coverage, not a proof over all accepted source programs.

The command is `./pomny aot SOURCE --out DIRECTORY --aver LOCAL_AVER`.
It uses the engine's own reader and lowering at build time. Selection depends on
the exported program and finite derivation budget; no example name is consulted.

| Source feature | AOT lowering | Coverage sources |
|---|---|---|
| `kind`: listed values, finite integer ranges, unbounded number lower bounds, arbitrary text, created identities | Expanded at build time; argument validation and identity handling compiled | Cards, Robot, Trial, Love |
| `happen`, event parameters, named roles, conditional permissions | Compiled predicates or finite transitions; numeric argument checks | Checkers, Trial, Robot |
| `word`, parameterized words, event bindings | Same grammar expansion as the engine | Grammar, Route, Checkers |
| `ending`, `W`, `E`, person/event argument capture, chained endings | Build-time expansion | Grammar, Love |
| `ask`, multiple observers, `each`, `each other` | Compiled ordered answers and scope traversal | Bills, Dance, Trial |
| `until`, `always`, nested phases and closing questions | Compiled transition/selector rules | Love; `twoPhases` regression |
| Event `ever`, `since last`, event alternatives and reset patterns (`Since`) | Finite transition or compiled fact writes | Marriage, Trial |
| `K of last E`, including finite values and carried text (`Last`) | Selectors and text source/permutation functions | Cards, Chat, Love |
| `is`, `is not` (`Is`) | Build-time finite comparisons and compiled selectors | Tictactoe, Trial |
| `not`, `and`, `or`, grouping (`Not`, `And`, `Or`) | Boolean functions; numeric Boolean trees also compiled | Checkers; numeric grammar regressions |
| `surely`, `maybe` (`Surely`, `Maybe`) | Apart possibilities resolved into finite transitions/answers; one-world predicates in direct lowering | Court, Love, Fridge |
| `, while` (`While`) | Compiled alternatives, preserving `none` | Love, Chat |
| `visible while` (`Visible`) | Compiled alternatives, preserving `hidden` | Meadow, Tictactoe, Love |
| `none`, `hidden`, and literal texts spelling answer tags | Distinct ordered answer values and quoted carried text | Chat, Letter, Trial; raw text API corpus |
| Operator precedence and parentheses | Engine reader expands them at build time | Grammar; numeric Boolean regressions |
| `K of highest` including ties (`Highest`) | Finite alternatives compiled in engine order | Cards |
| `E still possible` (`Still`) | Build-time reachability on finite maps; compiled successor BFS for direct scopes | Grammar, Tictactoe, Meadow |
| Weighted `sum of ... over E`, resets, old-state weights (`Sum`) | Compiled gains, exact numeric coordinates, caps and relative defaults | Route, Snake, Trial |
| Numeric arguments (`Given`) | Compiled parsing/minimum checks and arithmetic | Bank, Trial |
| `number of K with ...`, `number of other:K ...` (`Number`) | Compiled live/retired object counts or Company aggregate tally | Flight, Court, Trial; `crowd` regression |
| Addition, subtraction and negative gains (`Plus`, `Minus`) | Exact integer arithmetic | Purse, Servers; `adding` regression |
| `gap(a,b)` (`Gap`) | Engine-lowered finite cases and compiled arithmetic | Robot, Route, Snake |
| `<`, `<=`, `>`, `>=`, numeric comparisons inside Boolean expressions, `so far` (`Compare`) | Compiled numeric checks, including apart coordinates | Purse, Servers, Trial |
| Constants, statically known conditions (`Const`, `Known`) | Constants | All programs |
| Integer neighbor expressions and `is there` | Build-time range substitution, preserving out-of-range behavior | Water, Lights; `chains` regression |
| Recursive words (`Again` → `Fix`/`Line`), positive cycles, unseeded cycles, negation between strata | Compiled least-fixed-point loops; negative dependencies solved separately | Water; `chains`, `layers`, small `water` regressions |
| `apart ... unless ...`, local events, synchronization, ambiguous answer sets | Build-time finite map; compiled numeric/text updates and forgetting | Love, Court, Chat Offline, Fridge, Shopping, Servers |
| `new`, automatic and explicit names, reserved/duplicate names, multiple dynamic kinds | Compiled object lifecycle or Company collection functions | Trial, Dance, Party, Chat, Love |
| Pair memory, creation-order defaults, exceptions, retired pairs/columns | Same shared-default Company representation; no eager Cartesian table | Trial, Dance, Bills |
| Dead-object retirement, buried counts, text forgetting | Compiled finite dead-state/coordinate tables or conservative direct-scope retirement | Court, Love, Trial |
| Independent parts | Finite part dispatch and ordered answer merge | Grammar, Marriage; independent-parts regression |
| Comments, indentation/inline declarations, argument/name diagnostics, Unicode text and answer-tag text quoting | Same reader at build time and compiled runtime argument/text handling | Supplied event files, Trial regression corpus |

All six `Program.Said` variants (`Word`, `Count`, `Check`, `All`, `Any`,
`Carried`) and all three numeric `Thing`
variants (`Sum`, `Number`, `Given`) have mapped lowerings. `Lives.Word`'s nine
constructors are covered by mapped derivation and/or the compiled shared landing
runtime.

Main's own restrictions still apply. In particular it rejects recursive cycles
through negation, recursion with `new`/`apart`, future questions with `apart`,
three dynamic participants in one event/question, and unsupported aggregate or
numeric comparisons. These are front-end errors, not AOT-only feature exclusions.
The finite backend derives up to 200,000 situations per part. If that resource
bound is exceeded, the landing backend embeds the reader-expanded program and
uses the compiled shared engine semantics instead of deriving the complete map.
Future search can still be exponential, as it is in the default engine. The
compiler reports the finite and landing diagnostics if resource exhaustion keeps
both paths from producing an artifact; this delivery has no AOT-only language
exclusion among the constructs accepted by main.

Mapped retained memory is compared with the default selection's equivalent
`Company.open(source, 200000)` path. Landing retained memory is compared with
`Company.fly(source, 40)`, including the exact `Flight.landed` / `Find.from` /
`Machine.landing` transition and `Room.overAloft` retirement behavior used by
`Web.open`. Thus both backends compare answers, refusals and physical logical
memory against the default engine, not merely an observationally equivalent
flight state.
