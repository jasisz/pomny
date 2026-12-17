#!/usr/bin/env python3
"""Maintain the typed compile-time IR serializer; no serializer ships in delivery."""
from pathlib import Path

records = {
    'Button': ('Program.Button', {'name':'str','who':'str','needs':'str','words':'strs','limits':'strs','least':'options','counts':'strs','named':'bool'}),
    'Asked': ('Program.Asked', {'who':'str','text':'str','side':'int','answers':'saids','ahead':'ints','closes':'bool','about':'bool','hides':'bool'}),
    'Part': ('Program.Part', {'what':'thing','times':'int'}),
    'Gain': ('Program.Gain', {'sum':'int','weight':'str','amounts':'saids'}),
    'Move': ('Program.Move', {'side':'int','limits':'saidLists','gains':'gains','resets':'ints','makes':'bool','about':'bool','carries':'pairs'}),
    'Act': ('Lives.Act', {'who':'who','needs':'word','writes':'writes'}),
    'Write': ('Apart.Write', {'place':'int','value':'int'}),
    'Question': ('Lives.Question', {'who':'who','word':'word'}),
    'CompanyAct': ('Company.Act', {'event':'str','values':'strs','new':'int'}),
    'Kind': ('Grammar.Kind', {'name':'str','values':'strs','least':'option'}),
}
types = {'str':'String','int':'Int','bool':'Bool','word':'Lives.Word','said':'Program.Said','thing':'Program.Thing','who':'Lives.Who','option':'Option<Int>','pair':'Tuple<Int, Int>','view':'Company.View'}
arrays = {'strs':'str','ints':'int','options':'option','saids':'said','parts':'part','gains':'gain','moves':'move','acts':'act','writes':'write','questions':'question','companyActs':'companyAct','kinds':'kind','buttons':'button','asks':'asked','pairs':'pair','saidLists':'saids','views':'view'}
for name,(typ,fields) in records.items(): types[name[0].lower()+name[1:]]=typ
for name,element in arrays.items(): types[name]=f'List<{types[element]}>'

def call(t, value):
    return {'str':f'MemoryJson.quote({value})','int':f'String.fromInt({value})','bool':f'MemoryJson.bool({value})'}.get(t, f'{t}({value})')

src='''module AotScopeExport
    intent = "Compile-time export of expanded scoped flight rules. This module is never delivered."
    exposes [main, exported, said, thing, strs]
    depends [Apart, Company, Grammar, Lives, MemoryJson, Program, Room]
    effects [Args.get, Disk.readText, Disk.writeText]

fn main() -> Result<Unit, String>
    ! [Args.get, Disk.readText, Disk.writeText]
    match Args.get()
        [source, out] -> Disk.writeText(out, exported(Company.fly(Disk.readText(source)?, 0)?))
        _ -> Result.Err("scope-export SOURCE OUTPUT.json")

fn exported(c: Company.Company) -> String
    MemoryJson.object([("buttons", buttons(c.page.buttons)), ("people", strs(c.page.people)), ("kinds", kinds(c.page.book.kinds)), ("acts", companyActs(c.acts)), ("shared", page(Room.board(c.board).page)), ("views", views(c.views))])

fn view(v: Company.View) -> String
    MemoryJson.object([("kinds", strs(v.kinds)), ("own", ints(v.own)), ("page", page(Room.board(v.board).page))])

fn page(p: Program.Page) -> String
    MemoryJson.object([("places", String.fromInt(p.program.places)), ("sums", String.fromInt(p.sums)), ("caps", ints(intVector(p.caps, 0, []))), ("buttons", buttons(p.buttons)), ("asked", asks(p.asked)), ("moves", moves(p.moves)), ("acts", acts(p.program.acts)), ("selectors", questions(p.program.asked)), ("flags", String.fromInt(List.len(p.flags))), ("apart", MemoryJson.bool(p.apart)), ("future", MemoryJson.bool(p.aheads != [])), ("aheads", intLists(p.aheads)), ("thing", MemoryJson.quote(p.book.thing))])

fn word(w: Lives.Word) -> String
    match w
        Lives.Word.Is(p, v) -> MemoryJson.array(["\\\"Is\\\"", String.fromInt(p), String.fromInt(v)])
        Lives.Word.Known(v) -> MemoryJson.array(["\\\"Known\\\"", MemoryJson.bool(v)])
        Lives.Word.Not(v) -> MemoryJson.array(["\\\"Not\\\"", word(v)])
        Lives.Word.And(a, b) -> MemoryJson.array(["\\\"And\\\"", word(a), word(b)])
        Lives.Word.Or(a, b) -> MemoryJson.array(["\\\"Or\\\"", word(a), word(b)])
        Lives.Word.Surely(v) -> MemoryJson.array(["\\\"Surely\\\"", word(v)])
        Lives.Word.Maybe(v) -> MemoryJson.array(["\\\"Maybe\\\"", word(v)])
        Lives.Word.Line(n) -> MemoryJson.array(["\\\"Line\\\"", String.fromInt(n)])
        Lives.Word.Fix(n, lines, least) -> MemoryJson.array(["\\\"Fix\\\"", String.fromInt(n), words(wordVector(lines, 0, [])), MemoryJson.bool(least)])

fn words(all: List<Lives.Word>) -> String
    MemoryJson.array(wordItems(all, []))

fn wordItems(all: List<Lives.Word>, done: List<String>) -> List<String>
    match all
        [] -> List.reverse(done)
        [first, ..rest] -> wordItems(rest, List.prepend(word(first), done))

fn who(w: Lives.Who) -> String
    match w
        Lives.Who.Together -> "0"
        Lives.Who.Person(n) -> String.fromInt(n + 1)

fn thing(t: Program.Thing) -> String
    match t
        Program.Thing.Sum(n) -> MemoryJson.array(["\\\"Sum\\\"", String.fromInt(n)])
        Program.Thing.Number(n) -> MemoryJson.array(["\\\"Number\\\"", String.fromInt(n)])
        Program.Thing.Given(n) -> MemoryJson.array(["\\\"Given\\\"", String.fromInt(n)])

fn said(s: Program.Said) -> String
    match s
        Program.Said.Word(t) -> MemoryJson.array(["\\\"Word\\\"", MemoryJson.quote(t)])
        Program.Said.Count(p, n) -> MemoryJson.array(["\\\"Count\\\"", parts(p), String.fromInt(n)])
        Program.Said.Check(sign, p, n) -> MemoryJson.array(["\\\"Check\\\"", MemoryJson.quote(sign), parts(p), String.fromInt(n)])
        Program.Said.All(more) -> MemoryJson.array(["\\\"All\\\"", saids(more)])
        Program.Said.Any(more) -> MemoryJson.array(["\\\"Any\\\"", saids(more)])
        Program.Said.Carried(n, fresh) -> MemoryJson.array(["\\\"Carried\\\"", String.fromInt(n), MemoryJson.bool(fresh)])

fn option(v: Option<Int>) -> String
    match v
        Option.None -> "null"
        Option.Some(n) -> String.fromInt(n)

fn pair(v: Tuple<Int, Int>) -> String
    match v
        (a, b) -> MemoryJson.array([String.fromInt(a), String.fromInt(b)])

'''
src += '''fn intVector(v: Vector<Int>, at: Int, done: List<Int>) -> List<Int>
    match Vector.get(v, at)
        Option.None -> List.reverse(done)
        Option.Some(n) -> intVector(v, at + 1, List.prepend(n, done))

fn wordVector(v: Vector<Lives.Word>, at: Int, done: List<Lives.Word>) -> List<Lives.Word>
    match Vector.get(v, at)
        Option.None -> List.reverse(done)
        Option.Some(n) -> wordVector(v, at + 1, List.prepend(n, done))

'''
src += '''fn intLists(all: List<List<Int>>) -> String
    MemoryJson.array(intListItems(all, []))

fn intListItems(all: List<List<Int>>, done: List<String>) -> List<String>
    match all
        [] -> List.reverse(done)
        [first, ..rest] -> intListItems(rest, List.prepend(ints(first), done))

'''
for name,(typ,fields) in records.items():
    fn=name[0].lower()+name[1:]
    body=', '.join(f'("{f}", {call(t,"v."+f)})' for f,t in fields.items())
    src+=f'fn {fn}(v: {typ}) -> String\n    MemoryJson.object([{body}])\n\n'
for name,element in arrays.items():
    typ=types[name]
    src+=f'''fn {name}(all: {typ}) -> String
    MemoryJson.array({name}Items(all, []))

fn {name}Items(all: {typ}, done: List<String>) -> List<String>
    match all
        [] -> List.reverse(done)
        [first, ..rest] -> {name}Items(rest, List.prepend({call(element,'first')}, done))

'''
Path(__file__).resolve().parent.parent.joinpath('aver/aotscopeexport.av').write_text(src)
