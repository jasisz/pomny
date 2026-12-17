#!/usr/bin/env python3
"""General reference runner. Reuse Hunt's input generator, never its execution."""
from scoped import ROOT, blocks, closure
import re

header='''module AotAllWitness
    intent = "All-example engine/Judge traces and unchanged event-file playback."
    exposes [main]
    depends [AotMapExport, AotScopeExport, AotMapMemory, AotScopeMemory, AotData, Company, Dice, Grammar, Hunt, Judge, Machine, MemoryJson, Program, Reader, Talk, Text, Web]
    effects [Args.get, Console.print, Disk.readText, Disk.writeText]

fn main() -> Result<Unit, String>
    ! [Args.get, Console.print, Disk.readText, Disk.writeText]
    match Args.get()
        ["map", source, out, limit] -> Disk.writeText(out, AotMapExport.exported(Company.open(Disk.readText(source)?, number(limit))?))
        ["flight", source, out] -> Disk.writeText(out, AotScopeExport.exported(Company.fly(Disk.readText(source)?, 0)?))
        ["random", source, mode, out, seed, steps] -> random(Disk.readText(source)?, mode, out, number(seed), number(steps), true)
        ["history", source, mode, out, seed, steps] -> random(Disk.readText(source)?, mode, out, number(seed), number(steps), false)
        ["events", source, mode, events, out] -> demo(Disk.readText(source)?, mode, Disk.readText(events)?, out)
        ["judge-events", source, mode, events, out] -> judgedDemo(Disk.readText(source)?, mode, Disk.readText(events)?, out)
        ["api", source, mode, events, out] -> api(Disk.readText(source)?, mode, Disk.readText(events)?, out)
        _ -> Result.Err("all-witness map|flight|random|events ...")

fn readyFor(source: String, mode: String) -> Result<Web.Game, String>
    game = match mode
        "mapped" -> Web.openUpTo(source, 200000)
        _ -> Web.flying(source, 0)
    match game.why
        "" -> Result.Ok(game)
        why -> Result.Err(why)

fn require(ok: Bool, why: String) -> Result<Unit, String>
    match ok
        true -> Result.Ok(Unit)
        false -> Result.Err(why)

fn snapshot(game: Web.Game, now: Company.Now, label: String, event: Int, args: List<String>, may: Bool, why: String) -> String
    memory = match Company.flies(game.board)
        true -> AotScopeMemory.stored(now)
        false -> AotMapMemory.stored(now)
    MemoryJson.object([("label", MemoryJson.quote(label)), ("event", String.fromInt(event)), ("args", AotScopeExport.strs(args)), ("may", MemoryJson.bool(may)), ("why", MemoryJson.quote(why)), ("answers", AotData.seen(Web.answers(game, now))), ("stored", memory)])

fn random(source: String, mode: String, out: String, seed: Int, steps: Int, judge: Bool) -> Result<Unit, String>
    ! [Console.print, Disk.writeText]
    game = readyFor(source, mode)?
    found = byName(source, guestsIn(game))?
    tale = Tale(game = game, memory = Web.start(game), world = Judge.world(found, 4), told = [], names = [])
    trace = walkRandom(tale, seed, steps, judge, [snapshot(game, tale.memory, "initial", -1, [], false, "")])?
    Disk.writeText(out, MemoryJson.array(trace))?
    Console.print("engine trace PASS {List.len(trace) - 1} attempts; Judge={judge}")
    Result.Ok(Unit)

fn walkRandom(tale: Tale, seed: Int, left: Int, judge: Bool, done: List<String>) -> Result<List<String>, String>
    match left <= 0
        true -> Result.Ok(List.reverse(done))
        false -> tryRandom(tale, chooseInput(tale, seed, Int.mod(left, 3) * 8), Dice.child(seed, 5), left, judge, done)

fn chooseInput(tale: Tale, seed: Int, tries: Int) -> Try
    next = chosen(tale, seed, Dice.roll(seed, List.len(tale.world.found.happenings)))
    match Bool.or(tries <= 0, Web.may(tale.game, tale.memory, next.line))
        true -> next
        false -> chooseInput(tale, Dice.child(seed, 9), tries - 1)

fn tryRandom(tale: Tale, next: Try, seed: Int, left: Int, judge: Bool, done: List<String>) -> Result<List<String>, String>
    args = String.split(next.line, "\\t")
    event = Result.withDefault(Int.fromString(Text.firstOf(args)), -1)
    values = List.drop(args, 1)
    said = Company.may(tale.game.board, tale.memory, event, values)
    right = match judge
        false -> said
        true -> Bool.and(Judge.may(tale.world, next.fact), Bool.and(next.event >= 0, Reader.allIn(onlyThose(next.fact.values, everybody(guestsIn(tale.game)), true), List.concat(tale.names, next.came))))
    require(said == right, "Judge permission: " + next.line)?
    memory = Company.happen(tale.game.board, tale.memory, event, values)
    require(Bool.or(said, memory == tale.memory), "refusal changed memory")?
    world = match Bool.and(said, judge)
        true -> Judge.add(tale.world, next.fact)
        false -> tale.world
    names = match said
        true -> List.concat(tale.names, next.came)
        false -> tale.names
    difference = match judge
        false -> ""
        true -> Hunt.differ(Web.answers(tale.game, memory), rightly(Judge.answers(world), everybody(guestsIn(tale.game)), names))
    require(difference == "", "Judge answers after " + next.line + ": " + difference)?
    row = snapshot(tale.game, memory, next.line, event, values, said, Company.whyNot(tale.game.board, tale.memory, event, values))
    walkRandom(Tale.update(tale, memory = memory, world = world, names = names, told = List.prepend(typed(next.fact), tale.told)), seed, left - 1, judge, List.prepend(row, done))

fn demo(source: String, mode: String, events: String, out: String) -> Result<Unit, String>
    ! [Console.print, Disk.writeText]
    game = readyFor(source, mode)?
    now = Web.start(game)
    trace = walkEvents(game, now, String.split(events, "\\n"), [snapshot(game, now, "initial", -1, [], false, "")])?
    Disk.writeText(out, MemoryJson.array(trace))?
    Console.print("engine event file PASS {List.len(trace) - 1} attempts")
    Result.Ok(Unit)

fn walkEvents(game: Web.Game, now: Company.Now, rows: List<String>, done: List<String>) -> Result<List<String>, String>
    match rows
        [] -> Result.Ok(List.reverse(done))
        [row, ..rest] -> match uncomment(row)
            "" -> walkEvents(game, now, rest, done)
            line -> eventLine(game, now, line, Talk.understood(game.board.page, line), rest, done)

fn eventLine(game: Web.Game, now: Company.Now, line: String, call: Result<Talk.Call, String>, rest: List<String>, done: List<String>) -> Result<List<String>, String>
    match call
        Result.Err(why) -> Result.Err("event parser: " + line + ": " + why)
        Result.Ok(c) -> applyEvent(game, now, line, c, rest, done)

fn applyEvent(game: Web.Game, now: Company.Now, line: String, c: Talk.Call, rest: List<String>, done: List<String>) -> Result<List<String>, String>
    may = Company.may(game.board, now, c.event, c.args)
    next = Company.happen(game.board, now, c.event, c.args)
    require(Bool.or(may, next == now), "refusal changed memory")?
    walkEvents(game, next, rest, List.prepend(snapshot(game, next, line, c.event, c.args, may, Company.whyNot(game.board, now, c.event, c.args)), done))

fn uncomment(row: String) -> String
    String.trim(Text.firstOf(String.split(" " + row + " ", " -- ")))

fn api(source: String, mode: String, events: String, out: String) -> Result<Unit, String>
    ! [Console.print, Disk.writeText]
    game = readyFor(source, mode)?
    now = Web.start(game)
    trace = walkApi(game, now, String.split(events, "\\n"), [snapshot(game, now, "initial", -1, [], false, "")])?
    Disk.writeText(out, MemoryJson.array(trace))?
    Console.print("engine API PASS {List.len(trace) - 1} attempts")
    Result.Ok(Unit)

fn walkApi(game: Web.Game, now: Company.Now, rows: List<String>, done: List<String>) -> Result<List<String>, String>
    match rows
        [] -> Result.Ok(List.reverse(done))
        ["", ..rest] -> walkApi(game, now, rest, done)
        [row, ..rest] -> apiRow(game, now, row, String.split(row, "\\t"), rest, done)

fn apiRow(game: Web.Game, now: Company.Now, row: String, args: List<String>, rest: List<String>, done: List<String>) -> Result<List<String>, String>
    event = Result.withDefault(Int.fromString(Text.firstOf(args)), -1)
    values = List.drop(args, 1)
    may = Company.may(game.board, now, event, values)
    next = Company.happen(game.board, now, event, values)
    require(Bool.or(may, next == now), "refusal changed memory")?
    walkApi(game, next, rest, List.prepend(snapshot(game, next, row, event, values, may, Company.whyNot(game.board, now, event, values)), done))

'''
source=(ROOT/'aver/hunt.av').read_text()
records=''.join(m[0] for m in re.finditer(r'^record (Tale|Try)\n(?:    .*\n)+\n', source, re.M))
code=closure(blocks(ROOT/'aver/hunt.av'),['chosen','guestsIn','byName','everybody','onlyThose','rightly','typed','number'])
demo=(ROOT/'aot/demo_judge.av').read_text()
talk=closure(blocks(ROOT/'aver/talk.av'),['wordsOf','sentence','wanted','unnamed','calledHere'])
(ROOT/'aver/aotallwitness.av').write_text(header+records+code+demo+talk)
