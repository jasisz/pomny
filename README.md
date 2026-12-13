<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg"><img src="assets/logo-light.svg" alt="Pomny" width="420"></picture></p>

Pomny (POM-nih) is Polish for "mindful, remembering".

Pomny is an experimental programming language. You write down what can happen and who may ask what. You never declare any state. The runtime works out what it has to remember, and forgets the rest.

## A letter

Opening a letter shows its text. Burning it removes that answer.

```pomny
kind U = Ola, Jan
kind L                      -- letters, as many as you like
kind T                      -- what they say

happen
    write U new L T
    open U L        if whole(L) and not author-of(L) is U
    burn U L        if whole(L)

word
    whole(L)        = write L since last burn L
    author-of(L)    = U of last write L
    text-of(L)      = T of last write L

ending
    W-of(L)-to(U)   = W-of(L), visible while whole(L) and open U L ever

ask
    U : each L: text-of(L)-to(U)
```

Running `python3 -m pomny run examples/letter.pomny --events examples/letter.events`:

```text
> write Ola I miss you   (this is n1)
> open Jan n1
    Jan: text-of(n1)-to(Jan) = I miss you
> burn Ola n1
    Jan: text-of(n1)-to(Jan) is gone

still remembered: nothing
```

## A shared purse

A shared purse has a problem when its users are apart. Without `so far`, Pomny refuses the spending condition. Checking the program gives:

```text
purse.pomny: line 8: 'spend' checks a number that Jan (spend) can change before you sync, and nobody will notice; add 'so far' to accept that
```

Adding `so far` accepts a check against the local view. Both users can spend before they sync.

```pomny
kind U = Ola, Jan
kind N = 1..

apart U until sync

happen
    put U N
    spend U N    if pot >= N so far
    sync

word
    pot = sum of N over put - sum of N over spend

ask
    U : pot
```

Running `python3 -m pomny run examples/purse.pomny --events examples/purse.events`:

```text
> put Ola 100
    Ola: pot = 100
> sync
    Jan: pot = 100
> spend Ola 80
    Ola: pot = 20
> spend Jan 80
    Jan: pot = 20
> sync
    Ola: pot = -60
    Jan: pot = -60

still remembered: 3 numbers
```

## A love story

The larger example is a long-distance love story. Meeting combines the separate views. Leaving ends the relationship part of the program. The purse remains.

```pomny
-- A long-distance love story.

kind U = Ola, Jan
kind L                       -- letters, as many as you like
kind T                       -- what they say
kind N = 1..                 -- money

apart U until meet           -- each lives their own life until they meet

until leave
    happen
        love U           if not answered(U)
        pass U           if not answered(U)

        write U new L T
        open U L         if surely whole-of(L) and not author-of(L) is U
        burn U L         if surely whole-of(L)

        propose U        if match and not proposed
        accept U         if proposed and maybe not proposer is U and not married

        leave U

    ask
        U : match, proposer, married, waiting(U), each L: text-of(L)-to(U)

always
    happen
        save U N
        spend U N        if purse >= N so far
        meet

    ask
        U : purse, ended

word
    answered(U)      = love or pass U ever
    loves(U)         = love U ever
    match            = loves(Ola) and loves(Jan)

    whole-of(L)      = write L since last burn L
    author-of(L)     = U of last write L
    text-of(L)       = T of last write L, while surely whole-of(L)
    read-of(L)-by(U) = open U L ever
    new-of(L)-for(U) = surely whole-of(L) and not author-of(L) is U and not read-of(L)-by(U)
    waiting(U)       = number of L with new-of(L)-for(U)

    proposed         = propose ever
    proposer         = U of last propose
    married          = accept ever

    purse            = sum of N over save - sum of N over spend
    ended            = leave ever

ending
    W-of(L)-to(U)    = W-of(L), visible while read-of(L)-by(U)
```

Running `python3 -m pomny run examples/love.pomny --events examples/love.events`:

```text
> save Ola 40
    Ola: purse = 40
> write Ola I miss you   (this is n1)
> meet
    Jan: waiting(Jan) = 1, purse = 40
> open Jan n1
    Jan: waiting(Jan) = 0, text-of(n1)-to(Jan) = I miss you
> love Jan
> write Jan me too   (this is n2)
> love Ola
> meet
    Ola: match = yes, waiting(Ola) = 1
    Jan: match = yes
> open Ola n2
    Ola: waiting(Ola) = 0, text-of(n2)-to(Ola) = me too
> propose Jan
    Jan: proposer = Jan
> meet
    Ola: proposer = Jan
> accept Ola
    Ola: married = yes
> burn Ola n1
> meet
    Jan: married = yes, text-of(n1)-to(Jan) is gone
> leave Jan
    Jan: ended = yes, match is gone, proposer is gone, married is gone, waiting(Jan) is gone
> meet
    Ola: ended = yes, match is gone, proposer is gone, married is gone, waiting(Ola) is gone, text-of(n2)-to(Ola) is gone

still remembered: 3 numbers
```

## Reading the language

| Form | Meaning |
| --- | --- |
| `happen` | Declares events and the conditions that allow them. |
| `word` | Defines answers from events. |
| `ending` | Defines reusable word endings, such as `-to(U)`. |
| `ask` | Selects the answers shown to each participant. |
| `until` / `always` | An `until` block ends at the named event. An `always` block stays active. |
| `apart` | Participants have separate views until the named event synchronizes them. |
| `surely` / `maybe` | A condition holds in every possible situation / at least one possible situation. |
| `so far` | Accepts a numeric check against the local view before synchronization. |
| `visible while` | Shows an answer only while its visibility condition holds. |
| `none` / `hidden` | There is no value / visibility is blocked. |

## Running it

Run it with Python 3.9 or later. There are no dependencies.

```text
python3 -m pomny demo letter
python3 -m pomny run program.pomny --events history.txt
python3 -m pomny check program.pomny
python3 -m unittest
```

A second, slow implementation in `tests/history.py` keeps every event and tries every order. Tests compare the engine's answers with it using the examples and random programs.

## Status

Pomny is an alpha. The engine is written in Python because the meaning still changes. The goal is to implement it in [Aver](https://github.com/jasisz/aver), a language with laws the compiler can prove. The first law to prove is that the derived memory gives the same answers as the full history.

The number of possible situations can blow up. The limit is 200,000. Texts can be carried and shown, but their contents cannot be inspected. Only one kind of thing can be made with `new`, and an event can be about one of them at a time. A sum can go over all things, but there is no sum per thing yet. Sums and counts can be shown, or compared in an event condition. A program that needs more is refused with a reason.

There is no saving to disk and no network. Pomny simulates people who are apart. Memory is small, but it is not promised to be minimal.

Pomny today, aver-ever after.
