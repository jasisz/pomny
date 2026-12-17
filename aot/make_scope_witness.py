#!/usr/bin/env python3
"""Build the reference harness source and its matching logical-state serializer."""
from pathlib import Path
import re

root=Path(__file__).resolve().parent.parent
src='''module AotScopeWitness
    intent = "Reference Company/Judge traces and the exact physical scoped stores, excluding derived flight machines."
    exposes [main, run, snapshot, stored]
    depends [AotScopeExport, AotData, AotStore, Company, Flight, Grammar, Hunt, Judge, Lives, MemoryJson, Program, Reader, Room]
    effects [Args.get, Console.print, Disk.readText, Disk.writeText]

fn main() -> Result<Unit, String>
    ! [Args.get, Console.print, Disk.readText, Disk.writeText]
    match Args.get()
        ["export", source, out] -> Disk.writeText(out, AotScopeExport.exported(Company.fly(Disk.readText(source)?, 0)?))
        ["trace", source, cases, cast, out] -> run(Disk.readText(source)?, Disk.readText(cases)?, cast, out)
        _ -> Result.Err("scope-witness export SOURCE OUT | trace SOURCE CASES CAST_OR_DASH OUT")

fn run(source: String, cases: String, cast: String, out: String) -> Result<Unit, String>
    ! [Console.print, Disk.readText, Disk.writeText]
    company = Company.fly(source, 0)?
    kinds = match cast
        "-" -> []
        _ -> castRows(String.split(Disk.readText(cast)?, "\\n"), [])
    judge = match kinds
        [] -> Option.None
        _ -> Option.Some(Judge.world(Reader.readByName(source, kinds)?, 4))
    now = Company.begin(company)
    trace = walk(company, now, judge, [], castNames(kinds, []), String.split(cases, "\\n"), [snapshot(company, now, "initial", -1, [], false, "")])?
    Disk.writeText(out, MemoryJson.array(trace))?
    Console.print("reference PASS: {List.len(trace) - 1} attempts")
    Result.Ok(Unit)

fn require(ok: Bool, why: String) -> Result<Bool, String>
    match ok
        true -> Result.Ok(true)
        false -> Result.Err(why)

fn items(text: String) -> List<String>
    match text
        "" -> []
        _ -> String.split(text, "|")

fn castRows(rows: List<String>, done: List<Grammar.Kind>) -> List<Grammar.Kind>
    match rows
        [] -> List.reverse(done)
        [row, ..rest] -> match String.split(row, "\\t")
            [kind, names] -> castRows(rest, List.prepend(Grammar.Kind(name = kind, values = items(names), least = Option.None), done))
            _ -> castRows(rest, done)

fn castNames(kinds: List<Grammar.Kind>, done: List<String>) -> List<String>
    match kinds
        [] -> done
        [first, ..rest] -> castNames(rest, List.concat(first.values, done))

fn walk(company: Company.Company, now: Company.Now, world: Option<Judge.World>, known: List<String>, names: List<String>, rows: List<String>, done: List<String>) -> Result<List<String>, String>
    match rows
        [] -> Result.Ok(List.reverse(done))
        ["", ..rest] -> walk(company, now, world, known, names, rest, done)
        [row, ..rest] -> match String.split(row, "\\t")
            [label, button, args, event, values, came] -> attempt(company, now, world, known, names, rest, done, label, button, items(args), Judge.Fact(name = event, values = items(values), thing = "", who = ""), items(came))
            _ -> Result.Err("bad fixture row: " + row)

fn attempt(company: Company.Company, now: Company.Now, world: Option<Judge.World>, known: List<String>, names: List<String>, rest: List<String>, done: List<String>, label: String, button: String, args: List<String>, fact: Judge.Fact, came: List<String>) -> Result<List<String>, String>
    event = Company.eventAt(company.page.buttons, button, 0)
    may = Company.may(company, now, event, args)
    why = Company.whyNot(company, now, event, args)
    next = Company.happen(company, now, event, args)
    require(Bool.or(may, next == now), "refused event changed memory: " + label)?
    nextWorld = judgeStep(world, fact, may, label)?
    nextKnown = match may
        true -> List.concat(known, came)
        false -> known
    compare(company, next, nextWorld, nextKnown, names, label)?
    walk(company, next, nextWorld, nextKnown, names, rest, List.prepend(snapshot(company, next, label, event, args, may, why), done))

fn judgeStep(world: Option<Judge.World>, fact: Judge.Fact, may: Bool, label: String) -> Result<Option<Judge.World>, String>
    match world
        Option.None -> Result.Ok(world)
        Option.Some(w) -> match may == Judge.may(w, fact)
            false -> Result.Err("judge permission: " + label)
            true -> match may
                true -> Result.Ok(Option.Some(Judge.add(w, fact)))
                false -> Result.Ok(world)

fn compare(company: Company.Company, now: Company.Now, world: Option<Judge.World>, known: List<String>, names: List<String>, label: String) -> Result<Bool, String>
    match world
        Option.None -> Result.Ok(true)
        Option.Some(w) -> require(Hunt.differ(Company.answers(company, now), visible(Judge.answers(w), known, names)) == "", "judge answers: " + label)

fn visible(all: List<Judge.Heard>, known: List<String>, names: List<String>) -> List<Judge.Heard>
    match all
        [] -> []
        [first, ..rest] -> match absent(first.who + " " + first.label, names, known)
            true -> visible(rest, known, names)
            false -> List.prepend(first, visible(rest, known, names))

fn absent(text: String, names: List<String>, known: List<String>) -> Bool
    match names
        [] -> false
        [first, ..rest] -> Bool.or(Bool.and(Bool.not(List.contains(known, first)), String.contains(text, first)), absent(text, rest, known))

fn snapshot(company: Company.Company, now: Company.Now, label: String, event: Int, args: List<String>, may: Bool, why: String) -> String
    MemoryJson.object([("label", MemoryJson.quote(label)), ("event", String.fromInt(event)), ("args", stringArray(args)), ("may", MemoryJson.bool(may)), ("why", MemoryJson.quote(why)), ("answers", AotData.seen(Company.answers(company, now))), ("stored", stored(now))])

fn mindJson(m: Room.Mind) -> String
    match m
        Room.Mind.Up(Flight.Place.Far(world, _, memory)) -> MemoryJson.array([AotStore.entries(facts(world.common, 0, {})), AotStore.entries(memory.numbers), stringArray(memory.texts)])
        _ -> "null"

fn facts(common: List<List<Int>>, at: Int, done: Map<Int, Int>) -> Map<Int, Int>
    match common
        [[first, ..rest]] -> facts([rest], at + 1, AotStore.fact(done, at, first))
        _ -> done

'''
snapshot=(root/'aot/scoped_snapshot.av').read_text()
snapshot=re.sub(r'fn mindJson\(.*?(?=\nfn )','',snapshot,flags=re.S)
for name in ['Now','Cell','Person']: snapshot=re.sub(r'\b'+name+r'\b','Company.'+name,snapshot)
snapshot=re.sub(r'\bMind\b','Room.Mind',snapshot)
(root/'aver/aotscopewitness.av').write_text(src+snapshot)

memory_header = "module AotScopeMemory\n    intent = \"Read-only normalized physical flight stores for differential validation.\"\n    exposes [stored]\n    depends [AotStore, Company, Flight, MemoryJson, Room]\n    effects []\n\n"
(root/'aver/aotscopememory.av').write_text(memory_header + src[src.index('fn mindJson('):] + snapshot)
