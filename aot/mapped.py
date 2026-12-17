#!/usr/bin/env python3
"""Compile mapped Company data, including apart and closed object lifetimes.

The engine's finite derivation is a build-time dependency. Delivered predicates,
amounts and answers are functions, selected by integer IDs; no Said AST ships.
Collection and numeric-coordinate operations are extracted from engine source.
"""
import json
import re
from pathlib import Path
from scoped import ROOT, Emitter, blocks, lit, seq, both


def split_types(s):
    out, start, depth = [], 0, 0
    for i, c in enumerate(s):
        depth += (c == '<') - (c == '>')
        if c == ',' and depth == 0:
            out.append(s[start:i].strip()); start = i + 1
    return out + [s[start:].strip()]


def container(t):
    m = re.fullmatch(r'(\w+)<(.*)>', t)
    return (m[1], split_types(m[2])) if m else (t, [])


MODULES = ['Company', 'Board', 'Machine', 'Program', 'Grammar', 'Lives', 'Relative', 'Numeric', 'Text', 'Worth', 'Room']
SOURCES = {m: (ROOT / 'aver' / (m.lower()+'.av')).read_text() for m in MODULES}
RECORDS = {}
FUNCTIONS = {}
for module, source in SOURCES.items():
    local = re.findall(r'^(?:record|type|fn) (\w+)', source, re.M)
    def qualify(s, module=module, local=local):
        names='|'.join(n+(r'(?=\s*\()' if n[0].islower() else '') for n in local)
        return re.sub(r'(?<![.\w])('+names+r')\b', lambda m: module+'.'+m[1], s)
    for m in re.finditer(r'^record (\w+)\n((?:    [^\n]+\n)+)', source, re.M):
        RECORDS[module+'.'+m[1]] = {k:qualify(t) for k,t in re.findall(r'    (\w+): (.+)', m[2])}
    for name, body in blocks(ROOT/'aver'/(module.lower()+'.av')).items():
        FUNCTIONS[module+'.'+name] = qualify(body)

# Only runtime fields, not source grammar, selectors or map-derivation caches.
FIELDS = {
    'Program.Page':'program buttons asked people apart own early sums flags book caps',
    'Program.Asked':'who text side',
    'Grammar.Book':'kinds',
    'Lives.Program':'people',
    'Machine.World':'page moves spots gone dead',
    'Machine.Machine':'world lines bounds start',
}
for t, fields in FIELDS.items():
    RECORDS[t] = {k:RECORDS[t][k] for k in fields.split()}


def mapped_types(t):
    return t.replace('Room.Room', 'Board.Board').replace('Room.Mind', 'List<Machine.Memory>')


def flat(s):
    s = mapped_types(s).replace('Program.Said','Int')
    for m in MODULES:
        s = re.sub(r'\b'+m+r'\.(\w+)', lambda x: (m.lower() if x[1][0].islower() else m)+'_'+x[1], s)
    return s


def room_code(s):
    s = s.replace('Room.Mind.Known([])', '[]')
    s = re.sub(r'Room\.board\(([^()]+)\)', r'\1', s)
    for n in ['begin','may','whyNot','happen','answers']:
        s=s.replace('Room.'+n+'(', 'Board.'+n+'(')
    return mapped_types(s)


class Schema:
    def __init__(self):
        self.names = {}; self.code = []

    def call(self, t, v):
        if t == 'Int': return 'String.fromInt('+v+')'
        if t == 'Bool': return 'MemoryJson.bool('+v+')'
        if t == 'String': return 'MemoryJson.quote('+v+')'
        return self.ensure(t)+'('+v+')'

    def ensure(self, t):
        if t in self.names: return self.names[t]
        name='json'+str(len(self.names)); self.names[t]=name
        kind,args=container(t)
        body=[]
        if t == 'Room.Room':
            body=['    '+self.call('Board.Board','Room.board(v)')]
        elif t == 'Room.Mind':
            body=['    '+self.call('List<Machine.Memory>','Room.memories(v)')]
        elif t == 'Program.Said':
            body=['    AotScopeExport.said(v)']
        elif t == 'Program.Thing':
            body=['    AotScopeExport.thing(v)']
        elif kind == 'List':
            body=['    MemoryJson.array('+name+'Items(v, []))']
            call=self.call(args[0],'first')
            self.code.append(f'fn {name}Items(v: {t}, done: List<String>) -> List<String>\n    match v\n        [] -> List.reverse(done)\n        [first, ..rest] -> {name}Items(rest, List.prepend({call}, done))\n\n')
        elif kind == 'Vector':
            body=['    MemoryJson.array('+name+'Items(v, 0, []))']
            call=self.call(args[0],'first')
            self.code.append(f'fn {name}Items(v: {t}, at: Int, done: List<String>) -> List<String>\n    match Vector.get(v, at)\n        Option.None -> List.reverse(done)\n        Option.Some(first) -> {name}Items(v, at + 1, List.prepend({call}, done))\n\n')
        elif kind == 'Map':
            body=['    '+self.call('List<Tuple<'+', '.join(args)+'>>','Map.entries(v)')]
        elif kind == 'Option':
            body=['    match v','        Option.None -> "null"','        Option.Some(value) -> '+self.call(args[0],'value')]
        elif kind == 'Tuple':
            names=['v'+str(i) for i in range(len(args))]
            body=['    match v','        ('+', '.join(names)+') -> MemoryJson.array('+seq(self.call(a,n) for a,n in zip(args,names))+')']
        else:
            fields=RECORDS[t]
            body=['    MemoryJson.object('+seq('('+lit(k)+', '+self.call(typ,'v.'+k)+')' for k,typ in fields.items())+')']
        self.code.append(f'fn {name}(v: {t}) -> String\n'+'\n'.join(body)+'\n\n')
        return name

    def exporter(self):
        entry=self.ensure('Company.Company')
        header='''module AotMapExport
    intent = "Build-time finite map export for the general AOT compiler."
    exposes [main, exported]
    depends [AotScopeExport, Board, Company, Grammar, Lives, Machine, MemoryJson, Program, Relative, Room]
    effects [Args.get, Disk.readText, Disk.writeText]

fn main() -> Result<Unit, String>
    ! [Args.get, Disk.readText, Disk.writeText]
    match Args.get()
        ["flight", source, out] -> Disk.writeText(out, AotScopeExport.exported(Company.fly(Disk.readText(source)?, 0)?))
        [source, out, limit] -> Disk.writeText(out, exported(Company.open(Disk.readText(source)?, Result.withDefault(Int.fromString(limit), 6000))?))
        _ -> Result.Err("map-export SOURCE OUT LIMIT")

fn exported(c: Company.Company) -> String
    ENTRY(c)

'''.replace('ENTRY',entry)
        return header+''.join(self.code)


class MappedEmitter(Emitter):
    def __init__(self):
        super().__init__(); self.constants={}; self.saids={}; self.types=set(); self.machines=[]

    def constant(self, t, value):
        if t=='Room.Room': return self.constant('Board.Board',value)
        if t=='Program.Said':
            key=json.dumps(value,ensure_ascii=False)
            if key not in self.saids: self.saids[key]=len(self.saids)
            return str(self.saids[key])
        if t=='Int': return str(value)
        if t=='Bool': return str(value).lower()
        if t=='String': return lit(value)
        kind,args=container(t)
        if kind=='Option':
            return 'Option.None' if value is None else 'Option.Some('+self.constant(args[0],value)+')'
        if kind=='Tuple': return '('+', '.join(self.constant(a,v) for a,v in zip(args,value))+')'
        if t=='Program.Thing': return 'Program_Thing.'+value[0]+'('+str(value[1])+')'
        key=(t,json.dumps(value,ensure_ascii=False,sort_keys=True))
        if key in self.constants: return self.constants[key]+'()'
        name='data'+str(len(self.constants)); self.constants[key]=name
        extra=''
        if t=='Machine.Machine':
            extra=f'id = {len(self.machines)}, '
            self.machines.append(value)
        if kind in ('List','Vector','Map'):
            et=args[0] if kind!='Map' else 'Tuple<'+', '.join(args)+'>'
            vals=[self.constant(et,v) for v in value]
            expr=self.constant_list(vals,flat(et))
            if kind=='Vector': expr='Vector.fromList('+expr+')'
            if kind=='Map': expr='Map.fromList('+expr+')'
        else:
            self.types.add(t)
            expr=flat(t)+'('+extra+', '.join(k+' = '+self.constant(typ,value[k]) for k,typ in RECORDS[t].items())+')'
        self.fn(name,'',flat(t),expr)
        return name+'()'

    def predicates(self):
        common='side: Int, machine: Machine_Machine, memory: Machine_Memory, thing: Option<Machine_One>, args: List<String>'
        def brought(parts):
            return ' + '.join(['0']+[f'({p["times"]} * machine_whole(machine_argAt(args, {p["what"][1]})))' for p in parts if p['what'][0]=='Given'])
        def counted(parts,known):
            return str(known)+' + machine_counted('+self.constant('List<Program.Part>',parts)+', side, machine, memory, thing, args)'
        def met(s):
            tag,*a=s
            if tag=='Check': return '('+counted(a[1],a[2])+') '+('==' if a[0]=='=' else a[0])+' 0'
            if tag in ('All','Any'): return both('and' if tag=='All' else 'or',map(met,a[0]))
            return 'true'
        calls=[]; amounts=[]; spoken=[]
        for key,i in list(self.saids.items()):
            s=json.loads(key); tag,*a=s
            self.fn('test'+str(i),common,'Bool',met(s))
            calls.append(f'test{i}(side, machine, memory, thing, args)')
            amount='0'
            if tag=='Word':
                try: amount=str(int(a[0]))
                except ValueError: pass
            if tag=='Count': amount=str(a[1])+' + '+brought(a[0])
            self.fn('amount'+str(i),'args: List<String>','Int',amount); amounts.append(f'amount{i}(args)')
            if tag=='Word': text=lit(a[0])
            elif tag=='Count': text='String.fromInt('+counted(a[0],a[1])+')'
            elif tag=='Carried': text=f'program_quoted(machine_written({a[0]}, memory, thing))'
            else: text=f'machine_yesNo(test{i}(side, machine, memory, thing, args))'
            self.fn('say'+str(i),common,'String',text); spoken.append(f'say{i}(side, machine, memory, thing, [])')
        self.dispatch('compiledTest','said: Int, '+common,'Bool','said',calls,'false')
        self.dispatch('machine_amount','said: Int, args: List<String>','Int','said',amounts,'0')
        self.dispatch('machine_spoken','said: Int, side: Int, machine: Machine_Machine, memory: Machine_Memory, thing: Option<Machine_One>','String','said',spoken,'""')


def runtime():
    funcs={k:room_code(v) for k,v in FUNCTIONS.items()}
    funcs['Machine.met']='''fn Machine.met(limits: List<Int>, side: Int, machine: Machine.Machine, memory: Machine.Memory, thing: Option<Machine.One>, args: List<String>) -> Bool
    match limits
        [] -> true
        [first, ..rest] -> Bool.and(compiledTest(first, side, machine, memory, thing, args), Machine.met(rest, side, machine, memory, thing, args))

'''
    funcs['Machine.amount']='';funcs['Machine.spoken']=''
    funcs['Machine.afterGeneric']=funcs['Machine.after'].replace('fn Machine.after(', 'fn Machine.afterGeneric(')
    funcs['Machine.after']='''fn Machine.after(machine: Machine.Machine, step: Machine.Step, at: Int, numbers: Map<Int, Int>, move: Program.Move, args: List<String>) -> Map<Int, Int>
    compiledAfter(machine, step, at, numbers, move, args)

'''
    funcs['Room.isOver']='''fn Room.isOver(room: Board.Board, mind: List<Machine.Memory>, dead: List<Vector<Bool>>, own: List<Int>, asker: String) -> Bool
    Room.allOver(dead, mind)

'''
    roots=['Company.'+n for n in ['begin','may','whyNot','happen','answers','pairs']]
    roots+=['Machine.counted','Machine.written','Machine.yesNo','Machine.whole','Machine.argAt','Program.quoted']
    roots+=['Machine.afterGeneric','Numeric.get','Numeric.put']
    todo=roots[:]; chosen={}
    while todo:
        name=todo.pop()
        if name in chosen: continue
        code=funcs[name];chosen[name]=code
        todo.extend(n for n in re.findall(r'\b([A-Z]\w*\.\w+)\(',code) if n in funcs and n not in chosen)
    code=''.join(chosen.values())
    assert not re.search(r'\b(?:Reader|Parts|Find|Flight|Lives)\.\w+\(',code), 'compile-time function in delivered closure'
    types={t for t in re.findall(r'\b([A-Z]\w*\.[A-Z]\w*)\b',code) if t.split('.')[0] in MODULES}
    return flat(code),types,chosen


def records(types):
    done={};todo=sorted(types,reverse=True)
    while todo:
        t=todo.pop()
        if t in done or t in ('Program.Said','Program.Thing'): continue
        if t not in RECORDS: raise ValueError('unknown runtime type '+t)
        fields=RECORDS[t]
        done[t]='record '+flat(t)+'\n'+('    id: Int\n' if t=='Machine.Machine' else '')+''.join('    '+k+': '+flat(typ)+'\n' for k,typ in fields.items())+'\n'
        for typ in fields.values():
            todo.extend(x for x in re.findall(r'\b[A-Z]\w*\.[A-Z]\w*',mapped_types(typ)) if x not in done)
    return 'type Program_Thing\n    Sum(Int)\n    Number(Int)\n    Given(Int)\n\n'+''.join(done.values())


def build(model,out):
    emit=MappedEmitter();load=emit.constant('Company.Company',model)
    emit.predicates()
    from mapped_updates import emit_updates
    update_audit=emit_updates(emit)
    code,types,chosen=runtime()
    declarations=records(types|emit.types)
    schema=Schema()
    # Current mapped state contains only runtime values; serialize every field.
    statefn=schema.ensure('Company.Now')
    snapshot=flat(''.join(schema.code)).replace('room_memories(v)', 'v')
    api='''fn load() -> Company_Company
    LOAD

fn begin(t: Company_Company) -> Company_Now
    company_begin(t)

fn may(t: Company_Company, s: Company_Now, event: Int, args: List<String>) -> Bool
    company_may(t, s, event, args)

fn whyNot(t: Company_Company, s: Company_Now, event: Int, args: List<String>) -> String
    company_whyNot(t, s, event, args)

fn happen(t: Company_Company, s: Company_Now, event: Int, args: List<String>) -> Company_Now
    company_happen(t, s, event, args)

fn answers(t: Company_Company, s: Company_Now) -> List<Machine_Seen>
    company_answers(t, s)

fn render(t: Company_Company, s: Company_Now) -> String
    SEEN(company_answers(t, s))

fn stored(s: Company_Now) -> String
    STATE(s)

fn stat(s: Company_Now) -> Int
    List.len(s.people) + List.len(board_things(s.memory))

fn argsEmpty() -> List<String>
    []

fn argPush(value: String, rest: List<String>) -> List<String>
    List.prepend(value, rest)

'''.replace('LOAD',load).replace('STATE',statefn)
    seenfn=schema.ensure('List<Machine.Seen>')
    snapshot=flat(''.join(schema.code)).replace('room_memories(v)', 'v')
    api=api.replace('SEEN',seenfn)
    # stat's helper is already used by Company runtime in some but not all versions.
    if 'Board.things' not in chosen: code+=flat(FUNCTIONS['Board.things'])
    header='''module Compiled
    intent = "Ahead-of-time finite maps, compiled expressions and immutable collection memory."
    exposes [load, begin, may, whyNot, happen, answers, render, stored, stat, argsEmpty, argPush]
    depends [MemoryJson, AotStore]
    effects []

'''
    out.mkdir(parents=True,exist_ok=True)
    (out/'compiled.av').write_text(header+declarations+code+''.join(emit.code)+snapshot+api)
    (out/'memoryjson.av').write_text((ROOT/'aver/memoryjson.av').read_text())
    for helper in ['aotstore.av','aottables.av','numeric.av']:
        (out/helper).write_text((ROOT/'aver'/helper).read_text())
    (out/'manifest.json').write_text(json.dumps({'mode':'mapped','events':[b['name'] for b in model['page']['buttons']], 'expressions':len(emit.saids), 'numericUpdates':update_audit},indent=2)+'\n')


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('ir',nargs='?',type=Path);p.add_argument('out',nargs='?',type=Path);p.add_argument('--schema',action='store_true');a=p.parse_args()
    if a.schema:
        (ROOT/'aver/aotmapexport.av').write_text(Schema().exporter())
        s=Schema();n=s.ensure('Company.Now')
        (ROOT/'aver/aotmapmemory.av').write_text('''module AotMapMemory
    intent = "Exact mapped current-state serialization for AOT differential checks."
    exposes [stored]
    depends [Company, Machine, MemoryJson, Room]
    effects []

fn stored(now: Company.Now) -> String
    '''+n+'(now)\n\n'+''.join(s.code))
    else: build(json.loads(a.ir.read_text()),a.out)
