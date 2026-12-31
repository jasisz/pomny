<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg"><img src="assets/logo-light.svg" alt="Pomny" width="420"></picture></p>

<p align="center"><a href="https://github.com/jasisz/aver"><img src="https://img.shields.io/badge/written%20in-Aver-6b4f9e" alt="Written in Aver"></a></p>

Pomny (POM-nih) is Polish for "mindful, remembering".

Pomny is an experimental programming language. You write down what can happen and what may be asked, whether it is about a robot, a pair of servers or two people in love. You never declare any state. The runtime works out what it has to remember, and forgets as much of the rest as it can. The words you ask with are yours too, and so is the grammar that bends them.

[Try it in the browser](https://jasisz.github.io/pomny/). The page runs the same engine, compiled to WebAssembly.

https://github.com/user-attachments/assets/d5ec6c3d-0913-4ea1-b5b1-14b71638a3bb

## In plain words

Usually you decide what to store: a variable, a table, a flag. Then you keep it up to date and hope you did not miss anything.

In Pomny there are no variables and no tables. There are only things that happen, and questions you may ask about them later. Here is a whole program:

```pomny
happen
    marry     if not married
    leave     if married

word
    married = marry since last leave

ask
    anyone : married
```

Running `./pomny demo marriage` prints:

```text
> marry
    anyone: married is yes
> leave
    anyone: married is no

still remembered: nothing, it is all as at the start
```

The only thing you can ever ask is whether they are married, so one yes or no is enough. Nobody can ask how many weddings there were, so nobody counts them. After `leave` everything is as it was at the start, and there is nothing left to remember.

Think of it as a garbage collector for facts. An ordinary one throws away what a program can no longer reach. Pomny throws away what can no longer change any answer, or what may happen next. What turns into rubbish, and when, is worked out beforehand.

All the memory there is, from `./pomny situations marriage`:

```text
1. at the start
    marry -> 2
2. marry
    anyone: married is yes
    leave -> 1
```

`situation 4 of 11` at the end of a demo is a line from such a list.

If you know event sourcing, this is event sourcing the other way round. There you keep every event, because someone may need it one day. Here the questions are known up front.

## A robot with a battery

The robot moves along a track. It may go only as far as the battery allows, and it can charge at 0. No variable holds the position or the distance. Both are read from what happened.

```pomny
kind X = 0..9                  -- places along a track

happen
    start X     if not started
    move X      if started and used + gap(here, X) <= 12
    charge      if here is 0

word
    started  = start ever
    here     = X of last start or move
    used     = sum of gap(here, X) over move since last charge

ask
    robot : here, used
```

Running `./pomny demo robot` ends with:

```text
> start 0
    robot: here is 0
> move 7
    robot: here is 7, used is 7
> move 3
    robot: here is 3, used is 11
> move 9
    refused: needs used + gap(here, X) <= 12
> move 0
    refused: needs used + gap(here, X) <= 12
> move 2
    robot: here is 2, used is 12

still remembered: situation 4 of 11, 1 number
```

In `gap(here, X)` the robot has not moved yet: conditions and sums look at the moment just before the event. A number that is 0 is not counted at the end.

Conditions need memory too. Stop asking for `used` and the number stays, because the battery check still needs it. Remove the check as well, and no number is remembered at all.

## Two servers without a link

Both servers sell the same stock. While the link is down, each one knows only what it did itself. Without `so far`, Pomny refuses the program:

```text
servers.pomny: line 9: 'sell' checks a number that tokyo (sell) can change before you sync, and nobody will notice; add 'so far' to accept that
```

Adding `so far` accepts a check against the local view. Both servers can then sell the same items. A price set on both sides has two possible values until somebody sets it again.

While apart, each view contains the shared past and that person's own events since the last meeting. `surely` and `maybe` consider every possible ordering of those known events; they do not add events the other people might have performed unseen. At a meeting, the separate histories are combined in every order that preserves each person's event order. `last` can therefore have several values after a meeting, even though each person had only one beforehand. The order in which you enter events from different people does not break that tie.

```pomny
kind S = paris, tokyo
kind P                         -- a price, any text
kind N = 1..

apart S unless sync             -- each sees only its own, unless they sync

happen
    stock S N
    sell S N    if left >= N so far
    price S P
    sync

word
    left  = sum of N over stock - sum of N over sell
    now   = P of last price

ask
    S : left, now
```

Running `./pomny demo servers` ends with:

```text
> stock paris 10
    paris: left is 10
> price paris 5 euro
    paris: now is 5 euro
> sync
    tokyo: left is 10, now is 5 euro
> sell paris 8
    paris: left is 2
> sell tokyo 8
    tokyo: left is 2
> price paris 6 euro
    paris: now is 6 euro
> price tokyo 7 euro
    tokyo: now is 7 euro
> sync
    paris: left is -6, now is 6 euro or 7 euro
    tokyo: left is -6, now is 6 euro or 7 euro
> price tokyo 6 euro
    tokyo: now is 6 euro
> sync
    paris: now is 6 euro

still remembered: situation 5 of 10, 1 text, 1 number
```

Often there is no moment when everybody meets. One only tells another:

```pomny
kind S = paris, tokyo, lima
kind N = 1..

apart S unless tell from:S to:S

happen
    stock S N
    tell from:S to:S

word
    total = sum of N over stock

ask
    S : total
```

Whoever hears learns everything the other one knew, also what that one had only heard. Nobody else learns anything, and the one who told learns nothing back:

```text
> stock paris 10
    paris: total is 10
> tell paris tokyo
    tokyo: total is 10
> stock tokyo 5
    tokyo: total is 15
> tell tokyo lima
    lima: total is 15
> tell paris lima
> tell lima paris
    paris: total is 15

still remembered: 1 number
```

Lima hears about the ten twice and counts them once. `examples/lamport.pomny` uses this for Lamport's lock: three processes that only talk to each other, and never two of them inside. In `examples/post.pomny` two shops write letters, and a letter says what its writer knew then, not what the writer knows by the time it arrives.

More small programs are in `examples/`. In `boxes.pomny` every box carries its own count, and scrapping a box removes the count with it. In `party.pomny` guests arrive while the program runs, as many as come, and each one gets answers about themselves. They can bring a name: `arrive Ola`. Without one they are n1, n2 and so on. In `dance.pomny` any two guests who wave at each other dance, and Pomny remembers that for each pair until one of them leaves. In `snake.pomny` a snake has no body, only a memory of where it has just been, and you can [play it](https://jasisz.github.io/pomny/#snake). The page keeps the time and throws the flowers, Pomny does the rest. In `rows.pomny` pieces fall and full rows go away, and you can [play that too](https://jasisz.github.io/pomny/#rows). Every row is a thing that arrives. Nobody asks what the pieces looked like, so Pomny forgets it, and it forgets a full row whole. Here the page does more: it turns the pieces, lets them fall and says when a row goes away. Pomny knows which places are full, and won't take a piece where there is one already.

## Asking what could happen

The servers above end at -6. You can find that out before it happens:

```text
$ ./pomny doubt servers
looked at 20000 situations, there are more
paris: left is -1 after: stock paris 1, sync, sell paris 1, sell tokyo 1, sync
tokyo: left is -1 after: stock paris 1, sync, sell paris 1, sell tokyo 1, sync
```

Nobody told it to look for negative numbers in this program. `doubt` tries everything that can happen, shortest histories first, and says what looks odd: events that can never happen, answers that never change, numbers below zero, and places where nothing more can happen. Odd is not always wrong. A finished game is one of those places.

You can also ask while a program runs, about anything it already answers. This is `examples/cat.pomny`:

```pomny
-- Schrodinger's cat.
-- Nobody knows who put it in last, so it is alive or dead until somebody looks. Whoever did not look has to be told.

kind U = Erwin, Wigner
kind S = alive, dead

apart U unless meet

happen
    put U S       if not put ever
    look U S      if maybe cat is S
    meet

word
    cat = S of last put or look

ask
    U : cat
```

A line that starts with `can` is a question, and the search starts from where you are:

```text
> put Erwin alive
    Erwin: cat is alive
> put Wigner dead
    Wigner: cat is dead
> meet
    Erwin: cat is alive or dead
    Wigner: cat is alive or dead
> look Erwin alive
    Erwin: cat is alive
> can Erwin: cat be dead
    yes: look Wigner dead, meet, look Erwin dead
> meet
    Wigner: cat is alive
> can cat be dead
    never

still remembered: situation 6 of 14, which is final
```

`never` means that every situation was looked at. That works because the cat has only 14 of them, however long the history gets. Events that can make no difference to a question are left out of the search first. With amounts or open texts there is no end, and only a few of them are tried, so the answer is then `yes` with a history, or `not found`. It is also `not found` when the search gives up, after 20,000 situations, or much sooner in a program as big as checkers. With things made by `new` it looks at no more than three new ones, and says so.

`examples/qos2.pomny` is a problem people really have: MQTT's way to deliver a message exactly once over a link that breaks. Can it arrive twice? `never`, in all 18 situations. But if the sender forgets, when the link breaks, that the receiver has the message already:

```text
> can twice
    yes: connect, write, publish, accept, confirm, release, forget, disconnect, connect, publish, accept
```

You can ask for several things at once: `can Erwin: cat be alive and Wigner: cat be dead`. Numbers go like `can left be < 0`, and a yes or no needs nothing more: `can won(x) and won(o)`.

`can` asks whether something can happen at all, with everybody helping. `force` asks whether somebody can make it happen, whatever the others do:

```text
> can x force won(x)
    never, the others can prevent it: put o
```

This is `examples/tictactoe.pomny`, before the first move. If x takes a corner and o the place next to it, the answer is another one:

```text
> can x force won(x)
    yes, in at most 5 moves: put x 3 1, put o 2 1, put x 3 3, put o 3 2, put x 2 2
```

There is no strategy in the program, only the rules. On the page you can [play against it](https://jasisz.github.io/pomny/#tictactoe), and you will not win. In [matches](https://jasisz.github.io/pomny/#matches) you will always lose, if you begin. Where nobody waits for a turn the answer can be `yes, if everybody gets a turn`: the others may get in the way as often as they like, but not for ever. Where a program has no people, name the events: `can king or rook force mate`. All this needs a program small enough to look at every situation, without amounts, open texts or `new`.

## Asking what did happen

`can` looks ahead. `did` looks back, at something nobody asked about in the program. This is `examples/milk.pomny`, a robot that brings coffee and then milk, and only has to know who is still waiting for milk:

```text
> coffee yves
> did coffee yves
    yes
> milk yves
> did coffee yves
    can't tell any more: no at the start; yes after coffee yves, milk yves
```

A question under `ask` makes Pomny remember what it needs for the answer. `did` never makes it remember anything. It only says what can still be told from the memory there is, and when it can't, it shows two histories that look the same to it now. It needs a program small enough to look at every situation, and it does not work yet with `apart` or `new`. With amounts it often can't look at everything, and then it says so.

## A love story

Meeting combines the separate views. Leaving ends the relationship part of the program. The purse remains.

<details>
<summary>The whole program</summary>

```pomny
-- A long-distance love story.

kind U = Ola, Jan
kind L                       -- letters, as many as you like
kind T                       -- what they say
kind N = 1..                 -- money

apart U unless meet           -- each lives their own life, unless they meet

until leave
    happen
        love U           if not answered(U)
        pass U           if not answered(U)

        write U new L T
        open U L         if surely whole-of(L) and author-of(L) is not U
        burn U L         if surely whole-of(L)

        propose U        if match and not proposed
        accept U         if proposed and maybe proposer is not U and not married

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
    answered(U)      = love U or pass U ever
    loves(U)         = love U ever
    match            = loves(Ola) and loves(Jan)

    whole-of(L)      = write L since last burn L
    author-of(L)     = U of last write L
    text-of(L)       = T of last write L, while surely whole-of(L)
    read-of(L)-by(U) = open U L ever
    new-of(L)-for(U) = surely whole-of(L) and author-of(L) is not U and not read-of(L)-by(U)
    waiting(U)       = number of L with new-of(L)-for(U)

    proposed         = propose ever
    proposer         = U of last propose
    married          = accept ever

    purse            = sum of N over save - sum of N over spend
    ended            = leave ever

ending
    W-of(L)-to(U)    = W-of(L), visible while read-of(L)-by(U)
```

</details>

Running `./pomny demo love` ends with:

```text
> save Ola 40
    Ola: purse is 40
> write Ola I miss you   (this is n1)
> meet
    Jan: waiting(Jan) is 1, purse is 40
> open Jan n1
    Jan: waiting(Jan) is 0, text-of(n1)-to(Jan) is I miss you
> love Jan
> write Jan me too   (this is n2)
> love Ola
> meet
    Ola: match is yes, waiting(Ola) is 1
    Jan: match is yes
> open Ola n2
    Ola: waiting(Ola) is 0, text-of(n2)-to(Ola) is me too
> propose Jan
    Jan: proposer is Jan
> meet
    Ola: proposer is Jan
> accept Ola
    Ola: married is yes
> burn Ola n1
> meet
    Jan: married is yes, text-of(n1)-to(Jan) is gone
> leave Jan
    Jan: ended is yes, match is gone, proposer is gone, married is gone, waiting(Jan) is gone
> meet
    Ola: ended is yes, match is gone, proposer is gone, married is gone, waiting(Ola) is gone, text-of(n2)-to(Ola) is gone

still remembered: situation 14 of 48, which is final, 1 number
```

## Your own grammar

A word names something that follows from events. An ending makes new words out of the ones you have, the way grammar does. You define what it means once, and it goes on anything it fits.

In an ending, `W` stands for any word and `E` for any event. `E(U)` also takes the person from the event it is put on:

```pomny
-- Aspect. None of these endings is built in, the program defines them.

kind U = Ola, Jan

happen
    love U
    propose U     if love(U)-ing and not propose-ed
    leave U       if love(U)-ing

ending
    E-ed      = E ever                      -- it happened, whatever came later
    E(U)-ing  = E U since last leave U      -- it happened and it still lasts
    E-er      = U of last E                 -- who did it last
    E-able    = E still possible            -- it can happen, now or one day
    W-un      = not W

ask
    anyone : love(Ola)-ed, love(Ola)-ing, love(Jan)-ed-un, propose-er, propose-able
```

Running `./pomny demo grammar` prints:

```text
> love Ola
    anyone: love(Ola)-ed is yes, love(Ola)-ing is yes
> love Jan
    anyone: love(Jan)-ed-un is no
> propose Jan
    anyone: propose-er is Jan, propose-able is no
> leave Jan
> leave Ola
    anyone: love(Ola)-ing is no

still remembered: situation 2 of 2 in part 1, situation 10 of 12 in part 2, situation 2 of 2 in part 3
```

`love(Ola)-ed` stays true after Ola leaves, `love(Ola)-ing` does not. `propose-er` is whoever proposed last. `propose-able` looks ahead: after the first proposal it is `no` for good, and knowing that takes no extra memory. Endings are read from the left, each one working on everything before it, so `love(Jan)-ed-un` means that Jan has never loved.

## Reading the language

| Form | Meaning |
| --- | --- |
| `happen` | Declares events and the conditions that allow them. |
| `word` | Defines answers from events. |
| `open kitchen since last open garden` | What stands after an event can be a letter, a value, or nothing, which means any. `tell Ola Jan` goes in order. When a value could stand for two things, say which one: `tell from:Ola`. |
| `ending` | Defines reusable endings for words (`W-to(U)`) and for events (`E-ed`). |
| `ask` | Says what may be asked, and by whom or what. |
| `until` / `always` | An `until` block ends at the named event. An `always` block stays active. |
| `apart` / `unless` | Devices, servers or people each see only their own events, unless the named event happens. Then everybody knows everything so far. What comes after it, each sees alone again. That event can't have a condition. |
| `E still possible` | `E` can happen, now or after something else. Only in questions, and not yet with `apart`. |
| `apart` / `unless tell from:P to:P` | After `tell`, the second one also knows everything the first one knew. `unless sync or tell from:P to:P` allows both. `tell` can have a condition. |
| `apart K, L unless w from:K to:L or r from:L to:K` | More than one kind can be apart, and more than one event can tell. A letter is not a shop, but it knows what its writer knew when it was written. |
| `surely` / `maybe` | A condition holds in every possible situation / at least one possible situation. |
| `so far` | Accepts a numeric check against the local view before synchronization. |
| `free(X + 1)` | Asks a word about the place next to X, for a kind like `1..9`; the spaces matter. Where there is no such place, nothing has ever happened there. |
| `is there X + 1` | Is there such a place at all? |
| `reach(X) = on(X) and (X is 1 or reach(X - 1))` | A word may depend on itself, but only through `and` and `or`. It is yes where a chain of reasons leads to something that happened, and no everywhere else, so a ring that nothing starts is no. Through `not` it may use another such word, one that doesn't come back to it. Not yet with `new` or `apart`. |
| `visible while` | Shows an answer only while its visibility condition holds. |
| `none` / `hidden` | There is nothing there / there may be something, but you can't see it. The demos print both as `is gone`, and a text that says `none` in quotes. |

What binds first: `is` and comparisons, then `not`, `and`, `or`, and `, while` last. `surely` and `maybe` reach to the next `and` or `or`.

## What it works for

Underneath, a Pomny program is a finite automaton that carries a few numbers and texts, and a small memory for each thing made with `new`. When two can meet, the pair only gets a memory of its own once something happens between them. Anything with a listed set of values ends up in a finite number of situations, which can grow quickly. Questions that have nothing to do with each other don't multiply, each such part has its own situations. Numbers can be added up, counted and compared. A comparison can go inside `or` and `not` too, but not yet in a program with `apart`, and not after `while`. Texts are only carried. There can be any number of things made with `new`, of any number of kinds. An event or a question can be about two of them, not three. A condition can count them, like `lock if number of P with open(P) <= 0`, as long as the count is about two of them at most, and what is counted is not itself a comparison of numbers. Those on a list can be counted the same way: `number of U with here(U)`, or `number of other:U with here(other)` for everybody else. When they can meet, `apart` and `still possible` are refused.

A program with more than a few thousand situations (fewer when it has many events) runs without looking for all of them. It keeps the facts that may still matter, looks ahead only from where it is, and goes back to a list of situations once few are left. `examples/meadow.pomny` and `examples/checkers.pomny` run this way. Such a program keeps more than it has to, and the page can't save it. Things made with `new` can run this way too, each with their own facts, like the patients and doctors of `examples/trial.pomny`, a double-blind drug trial. `apart` or `still possible` together with `new`, and `still possible` together with conditions on numbers, don't work this way yet: there all the situations have to be found first, and the engine gives up at 200,000.

So permissions, reservations, simple games and workflows fit. "The five newest letters" or searching in a text do not. Connecting things, like channels that water can reach, works through a word that depends on itself, also on a board of nine by nine, without a map.

## Running it

You need [Aver](https://github.com/jasisz/aver) 0.40 or later. Run these from the main folder:

```text
./pomny demo robot
./pomny run program.pomny --events history.txt
./pomny check program.pomny
./pomny situations program.pomny
./pomny doubt program.pomny
./pomny compile program.pomny --out directory
```

Bigger programs take a while to start this way. With Rust installed, `./pomny build` turns the engine into a native program in about a minute, and from then on the same commands use it. Checkers start in three seconds then instead of eighty, and `chat_offline` in one instead of twenty.

A second, slow implementation in `aver/judge.av` keeps every event and tries every order. The tests compare the engine's answers with it, on random programs and on the examples. The judge does not know how to keep a pair. When things made with `new` can meet, it is told three names for each such kind at the start, and the two must allow the same events and give the same answers. The random programs have no such pairs, only the examples do:

```text
aver verify aver/tests.av --module-root aver
aver verify aver/core.av --module-root aver
aver run aver/tests.av --module-root aver
aver run aver/hunt.av --module-root aver -- 1 100 4
aver run aver/hunt.av --module-root aver -- limits 1 100 4
aver run aver/hunt.av --module-root aver -- files 1 4 examples/boxes.pomny
```

`web/build.sh` builds the page.

## Rules inside a program

A program in Aver can leave its rules to Pomny. Take a shop where customers come and go (`experiments/core/club.pomny`):

```pomny
kind U                    -- customers, as many as come
kind X = tea, mug
kind N = 1..

happen
    join new U
    deliver X N
    buy U X N      if here(U) and on-shelf(X) >= N
    return U X N   if here(U) and owned(U)-of(X) >= N
    leave U        if here(U)
```

`./pomny compile experiments/core/club.pomny --out build/club` writes a module in Aver, with the engine beside it. The `main.av` next to it runs as it is. Type what happens, and it says what is new to whom. The lines with `>` are typed:

```text
$ aver run build/club/main.av --module-root build/club
> join Ola
fan: crowd is 1
Ola: owned(Ola)-of(tea) is 0, owned(Ola)-of(mug) is 0
> deliver tea 3
fan: on-shelf(tea) is 3
> buy Ola tea 4
refused: needs on-shelf(X) >= N
```

With `--wasm` the same program is also one file, `main.wasm`. A page calls `begin`, then `play` with a line like the ones above, and `said` for the answer.

To write a program of your own, change `main.av`. It is never written over. In the module every kind is a type, every event a function that may refuse, and every question a function that answers:

```text
buy(memory: Memory, u: U, x: X, n: Int) -> Result<Memory, Refusal>
onShelf(memory: Memory, x: X) -> Int
ownedOf(memory: Memory, u: U, x: X) -> Result<Int, Refusal>
```

The program never touches the memory itself, so it can't get around the rules. A misspelled event or a mug where a customer should be doesn't compile. A refusal says why: `NotNow`, `NotThere`, `NameTaken` and so on. `save` turns the memory into a text and `load` goes on from it. A text saved under other rules is refused, but comments may change.

`experiments/core/desk.av` is such a shop. It keeps everything on the disk and answers only after that, so it can be killed at any moment and goes on where it was. The rules take 22 lines there. Talking, numbering the requests and saving are in Aver.

Use each name once. Somebody who left may still be remembered for a while.

## Relatives

The closest one is [Elephant 2000](http://www-formal.stanford.edu/jmc/elephant.pdf), a language John McCarthy proposed in 1989. We found it only after Pomny was already running. Its programs need few data structures, because they refer directly to the past. His example is a passenger who has a reservation if one was made and not cancelled since. In Pomny that is one line:

```pomny
word reservation = reserve since last cancel
```

The whole example, with a limit on seats, is in `examples/flight.pomny`.

McCarthy described an interpreter that keeps the whole history, and a future compiler that would work out which data to keep instead. Pomny is a small attempt at that second part. Most of the paper is about something else: programs that make promises and can be checked for keeping them. Pomny has no promises. The paper opens with "An elephant never forgets!" The flower in our logo is a forget-me-not losing a petal.

[ElGolog](https://cdn.aaai.org/ojs/5669/5669-13-8894-1-10-20200513.pdf) (2020) also starts from Elephant 2000. Its programs can ask much richer questions about the past, and its interpreter answers them from the whole history. Keeping only the part a program needs is left there as future work. That part is what Pomny does, for a much smaller language.

[DistAlgo](https://www3.cs.stonybrook.edu/~stoller/papers/distalgo-TOPLAS.pdf) (2012) is a language for distributed algorithms. Conditions there are queries over all messages sent and received. Its compiler turns them into variables updated with every message, and drops the history where nothing needs it any more. It works on how the queries are written, and on real programs. Pomny compares what the pasts can still lead to, so it can find the smallest memory, but only for small programs.

[Edelweiss](https://www.vldb.org/pvldb/vol7/p481-conway.pdf) (2014) is close too. You write programs over event logs that only grow, and it works out which entries can be thrown away. It is made for real networks, which Pomny only simulates. Pomny keeps no log. For small programs it works out ahead of time which pasts no later question can tell apart, and treats them as one.

Two prices that both survive a `sync` are known from [CRDTs](https://inria.hal.science/inria-00555588) (2011). `so far` touches the question behind [CALM](https://arxiv.org/abs/1901.01930) (2019), by some of the people behind Edelweiss: what can you decide without waiting for the others?

Other pieces are just as old. Reading facts off events goes back to the [event calculus](https://doi.org/10.1007/BF03037383) (1986). `surely` and `maybe` are close to [knowledge-based programs](https://dblp.org/rec/conf/podc/FaginHMV95) (1995). Work on [monitors](https://link.springer.com/chapter/10.1007/3-540-46002-0_24) (2002) showed that questions about the past can be answered in constant memory. [Cozy](https://homes.cs.washington.edu/~mernst/pubs/generalized-synthesis-icse2018.pdf) (2018) builds data structures from the queries you want to ask, but you still describe the state.

## Status

Pomny is an alpha, and the language may still change. It is written in [Aver](https://github.com/jasisz/aver), a language with laws the compiler can prove. Some of the engine in [`aver/`](aver) is proved:

- The core covers yes/no words, last values, `if`, `surely` and `maybe`, and any number of people who live `apart` and meet as often as they like. For every program in it, and whatever happens, forgetting changes nothing: the answers and the allowed events are the same as with the full history.
- Finding the situations is not proved, but a small check accepts or rejects the result, and the check is. A program whose questions have nothing to do with each other is split into parts first, and they can run side by side, each with its own table. The check covers that too: the parts together say exactly what the whole program would. A question that can be worked out from the answers to others, like how many of these are there next to each of them, does not keep parts together. That it can be worked out from them is proved.
- These pieces now meet in one theorem. If a table passes the check, then after any sequence of the program's events it gives the same answers, and allows the same events, as reading the whole history again. All 1560 laws behind it are checked by Aver's proof kernel. Lean, the second checker, does not cover all of them yet. You can run the proof yourself, it takes about ten minutes: `aver proof aver/parts.av --module-root aver --backend aver`.
- Sums read from memory are the same as those read from the full history. This part is not connected to the rest yet.

`unless tell` has its own proof, for programs without numbers and texts whose every question can be answered from one small table for each thing. The engine checks whether a program is like that, and checks the table it made. When both checks pass, then after any sequence of the program's events:

- when `surely` says yes, it is so in every order things can have happened in; when `maybe` says no, it is so in none,
- when `surely` says no or `maybe` says yes, there is an order that shows it,
- when an event is allowed, what it needs is so in every order, and for every refusal there is an order that shows why.

That is [`aver/throughout.av`](aver/throughout.av), and `aver proof aver/throughout.av --module-root aver --backend aver` runs it. When a check fails, the engine goes a longer way, which is only tested.

When such a program is split into parts, each part has its own table. What the table says about a part is so in the whole program, and what an event needs is so exactly when every part says that its share is. That is [`aver/wholly.av`](aver/wholly.av) and [`aver/apiece.av`](aver/apiece.av).

Numbers have their own proof too, for programs without `new`, like `servers`, `bank` or `coffee`. After any events, what the engine answers from the few numbers it keeps is what the whole history says. With `unless sync` that is everything this person did, and everything anybody did before the last `sync`. The engine has to be able to count each number from the ones it keeps. It checks that for every event, limit and question when a program is opened, and the check is proved to be enough. That is [`aver/mine.av`](aver/mine.av), and `aver proof aver/mine.av --module-root aver --backend aver` runs it. The code that hands an event over to the proved part is only tested. Sometimes the engine stops counting where more would make no difference, as in `qos2`, `door` and `snake`. That stopping there changes no answer is proved in [`aver/reply.av`](aver/reply.av). Here too the engine checks every event, limit and question when a program is opened, and if one of the checks fails it counts in an older way that is only tested.

With `unless tell`, an answer is everything this person did or has heard of, however long the way it came, and each thing is counted once. Somebody who hears more simply takes over the sum of the one who told them. The engine has to know each time whether the teller knows more. When a program is opened, it works out who surely knows more in every situation, and checks each event against that. That these checks are enough, for any program and any events, is proved in [`aver/retold.av`](aver/retold.av). If one of them fails, the engine counts in the older way here too.

The rest is only tested: reading `.pomny` files, turning the checked tables into the answers you see, `still possible`, other programs with numbers, texts, things made with `new`, questions that end with `until`, and programs too big for a list of situations. `unless tell` can't count things made with `new` yet, and in a program too big for a list it can't be used together with `new` or `still possible`.

The page keeps what a program remembers in your browser, so it is still there the next day. In `examples/bills.pomny` friends pay for each other: after a thousand bills among five of them that is 700 bytes, and the bills are gone. Only the same program can read it back. The terminal version saves nothing, and there is no network. Pomny simulates both sides of a missing link in one process. Memory is not promised to be minimal, and it can grow with the number of live things and the length of their texts. Where things can meet, a pair that nothing has happened to costs nothing. In a library of 200 members and 200 books with twenty loans out, Pomny keeps twenty pair memories, not forty thousand. A pair that is finished for good keeps a small mark, so what was refused stays refused. Asking about every pair can still take time and output proportional to their number.

Pomny today, aver-ever after.
