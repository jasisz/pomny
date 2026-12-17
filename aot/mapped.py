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
    'Program.Page':'program buttons buttonIndex asked people apart own early sums flags book caps',
    'Program.Asked':'who text side',
    'Grammar.Book':'kinds',
    'Lives.Program':'people',
    # Per-situation data is shipped as compact bytes and decoded once at load
    # into the engine's native runtime shape.
    'Machine.World':'page moves spots gone dead compiledEventCount compiledSteps',
    'Machine.Machine':'world lines bounds start',
}
for t, fields in FIELDS.items():
    RECORDS[t] = {k:RECORDS[t][k] for k in fields.split()}

# Finite-map IR predates optional compiler-fed indexes in the shared records.
# An empty index deliberately selects the ordinary shared-runtime fallback.
RECORD_DEFAULTS = {
    'Company.Company': {'actIndex': [], 'routeEvents': 0, 'routes': []},
    'Program.Page': {'buttonIndex': []},
    'Machine.World': {'compiledEventCount': 0, 'compiledSteps': []},
}


def record_field(t, value, field):
    if field in value: return value[field]
    return RECORD_DEFAULTS[t][field]


def mapped_types(t):
    return t.replace('Room.Room', 'Board.Board').replace('Room.Mind', 'List<Machine.Memory>')


def flat(s):
    s = mapped_types(s).replace('Program.Said','Int')
    for m in MODULES:
        s = re.sub(r'\b'+m+r'\.(\w+)', lambda x: (m.lower() if x[1][0].islower() else m)+'_'+x[1], s)
    return s


def unsigned(value):
    assert value >= 0
    out = bytearray()
    while True:
        octet = value & 127
        value >>= 7
        out.append(octet | (128 if value else 0))
        if not value: return bytes(out)


def signed(value):
    return unsigned(value * 2 if value >= 0 else (-value * 2 - 1))


def little24(value):
    assert 0 <= value < 16777216
    return bytes((value & 255, (value >> 8) & 255, (value >> 16) & 255))


def packed7(raw):
    """One UTF-8 byte per source character: low 7 bits, then high-bit plane."""
    high = bytearray((len(raw) + 6) // 7)
    low = bytearray()
    for i, value in enumerate(raw):
        low.append(value & 127)
        if value & 128: high[i // 7] |= 1 << (i % 7)
    return bytes(low + high)


def data_literal(raw):
    """Aver literal for bytes already constrained to ASCII 0..127."""
    out = ['"']
    # Aver's lexer has named escapes but no hex/unicode escape.  Other ASCII
    # controls are accepted literally; generated source is an intermediate
    # artifact and the resulting Wasm data segment preserves each byte.
    named = {8: r'\b', 12: r'\f', 10: r'\n', 13: r'\r', 9: r'\t',
             34: r'\"', 92: r'\\', 123: '{{', 125: '}}'}
    for value in raw:
        if value in named: out.append(named[value])
        else: out.append(chr(value))
    out.append('"')
    return ''.join(out)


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
        self.bindings=[];self.table_stats=[];self.numeric_audits=[]

    def table_binding(self, machine, label, raw):
        name=f'machine{machine}{label[0].upper()+label[1:]}'
        encoded=packed7(raw)
        self.bindings.append(f'{name}: Bytes.Bytes = String.toUtf8({data_literal(encoded)})\n')
        self.table_stats[machine][label]={'rawBytes':len(raw),'encodedBytes':len(encoded)}
        return f'AotBytes.Table(data = {name}, size = {len(raw)})'

    def seven_binding(self, machine, label, raw):
        """A table whose cells are already base-128 digits needs no bit plane."""
        assert all(value < 128 for value in raw)
        name=f'machine{machine}{label[0].upper()+label[1:]}'
        self.bindings.append(f'{name}: Bytes.Bytes = String.toUtf8({data_literal(raw)})\n')
        self.table_stats[machine][label]={'rawBytes':len(raw),'encodedBytes':len(raw)}
        return name

    def pooled_rows(self, rows, encode):
        offsets=bytearray();data=bytearray();known={}
        for row in rows:
            payload=bytes(encode(row))
            at=known.get(payload)
            if at is None:
                at=len(data);known[payload]=at;data.extend(payload)
            offsets.extend(little24(at))
        return bytes(offsets),bytes(data)

    def machine_value(self, value, mid):
        world=value['world'];spots=world['spots'];events=len(world['moves'])
        self.machines.append(value);self.table_stats.append({})
        transition_width=1 if len(spots)<128 else (2 if len(spots)<16384 else 3)
        transitions=bytearray(len(spots)*events*transition_width)
        any_details=any(step['names'] or step['limits'] or step['adds'] for spot in spots for step in spot['steps'])
        detail_offsets=bytearray(len(spots)*events*3) if any_details else bytearray()
        details=bytearray();detail_ids={};detail_cells=[]
        for at,spot in enumerate(spots):
            for step in spot['steps']:
                event=step['event'];assert 0 <= event < events
                slot=at*events+event;cell=slot*3;target=step['target']+1
                for digit in range(transition_width):transitions[slot*transition_width+digit]=(target>>(digit*7))&127
                if any_details and (step['names'] or step['limits'] or step['adds']):
                    payload=bytearray(unsigned(len(step['names'])))
                    for number in step['names']:payload.extend(signed(number))
                    payload.extend(unsigned(len(step['limits'])))
                    for said in step['limits']:payload.extend(unsigned(int(self.constant('Program.Said',said))))
                    payload.extend(unsigned(len(step['adds'])))
                    for add in step['adds']:
                        payload.extend(signed(add['sum']))
                        payload.extend(unsigned(int(self.constant('Program.Said',add['amount']))))
                    raw=bytes(payload);offset=detail_ids.get(raw)
                    if offset is None:
                        offset=len(details);detail_ids[raw]=offset;details.extend(raw)
                    detail_offsets[cell:cell+3]=little24(offset+1)
                    detail_cells.append((slot,offset+1))

        detail_sparse=bytearray();detail_key_width=0;detail_value_width=0
        if 0 < len(detail_cells) <= 16:
            def width(value):return 1 if value<128 else (2 if value<16384 else 3)
            detail_key_width=width(len(spots)*events);detail_value_width=width(len(details)+1)
            for key,detail_value in detail_cells:
                for digit in range(detail_key_width):detail_sparse.append((key>>(digit*7))&127)
                for digit in range(detail_value_width):detail_sparse.append((detail_value>>(digit*7))&127)
            detail_offsets=bytearray()

        questions=max((len(spot['answers']) for spot in spots),default=0)
        assert all(len(spot['answers'])==questions for spot in spots)
        def answer_row(answers):
            out=bytearray()
            for row in answers:
                out.extend(unsigned(len(row)))
                for said in row:out.extend(unsigned(int(self.constant('Program.Said',said))))
            return out
        answer_offsets,answers=self.pooled_rows([s['answers'] for s in spots],answer_row)

        def line_row(lines):
            out=bytearray(unsigned(len(lines)))
            for line in lines:
                out.extend(unsigned(len(line)))
                for cell in line:
                    out.extend(signed(cell['sum']));out.extend(signed(cell['part']));out.extend(signed(cell['times']))
            return out
        line_rows=value['lines']
        line_offsets,lines=self.pooled_rows(line_rows,line_row) if any(line_rows) else (b'',b'')

        def bound_row(bounds):
            out=bytearray(unsigned(len(bounds)))
            for slot,bound in bounds:
                out.extend(signed(slot));out.extend(signed(bound['threshold']));out.extend(signed(bound['ceiling']))
            return out
        bound_rows=value['bounds']
        bound_offsets,bounds=self.pooled_rows(bound_rows,bound_row) if any(bound_rows) else (b'',b'')

        def gone_row(gone):
            out=bytearray(unsigned(len(gone)))
            for place in gone:out.extend(signed(place))
            return out
        gone_rows=world['gone']
        gone_offsets,gone=self.pooled_rows(gone_rows,gone_row) if any(gone_rows) else (b'',b'')

        flags=max((len(s['flags']) for s in spots),default=0)
        flag_bits=bytearray((len(spots)*flags+7)//8)
        for at,spot in enumerate(spots):
            assert len(spot['flags']) in (0,flags)
            for flag,yes in enumerate(spot['flags']):
                if yes:flag_bits[(at*flags+flag)//8]|=1<<((at*flags+flag)%8)
        dead_bits=bytearray((len(spots)+7)//8)
        for at,yes in enumerate(world['dead']):
            if yes:dead_bits[at//8]|=1<<(at%8)

        fields={
            'detailOffsets':bytes(detail_offsets),'details':bytes(details),
            'answerOffsets':answer_offsets,'answers':answers,'lineOffsets':line_offsets,'lines':lines,
            'boundOffsets':bound_offsets,'bounds':bounds,'goneOffsets':gone_offsets,'gone':gone,
            'flagBits':bytes(flag_bits),'deadBits':bytes(dead_bits)}
        # Numeric coordinate equations are proved by the same exact build-time
        # reconstruction as before, but their plans are decoded by one runtime
        # function instead of becoming one large function per distinct plan.
        from mapped_updates import compact_numeric
        numeric,numeric_audit,numeric_default=compact_numeric(self,value,unsigned,signed,little24)
        fields.update(numeric);self.numeric_audits.append(numeric_audit)
        tables={name:self.table_binding(mid,name,raw) for name,raw in fields.items()}
        transitions_table=self.seven_binding(mid,'transitions',bytes(transitions))
        detail_sparse_table=self.seven_binding(mid,'detailSparse',bytes(detail_sparse))
        table='Machine_Table(spotCount = {spots}, eventCount = {events}, questionCount = {questions}, flagCount = {flags}, numericDefault = {numeric_default}, transitionWidth = {transition_width}, transitions = {transitions}, detailSparse = {detail_sparse}, detailSparseCount = {detail_sparse_count}, detailKeyWidth = {detail_key_width}, detailValueWidth = {detail_value_width}, {fields})'.format(
            spots=len(spots),events=events,questions=questions,flags=flags,numeric_default=numeric_default,transition_width=transition_width,transitions=transitions_table,
            detail_sparse=detail_sparse_table,detail_sparse_count=len(detail_cells) if detail_sparse else 0,detail_key_width=detail_key_width,detail_value_width=detail_value_width,
            fields=', '.join(f'{name} = {tables[name]}' for name in fields))
        page=self.constant('Program.Page',world['page'])
        moves=self.constant('Vector<Program.Move>',world['moves'])
        self.types.update(['Machine.Machine','Machine.World'])
        return f'machineTableMachine({mid}, {page}, {moves}, {table}, {value["start"]})'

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
        if t=='Machine.Machine':
            expr=self.machine_value(value,len(self.machines))
            self.fn(name,'',flat(t),expr)
            return name+'()'
        if kind in ('List','Vector','Map'):
            et=args[0] if kind!='Map' else 'Tuple<'+', '.join(args)+'>'
            vals=[self.constant(et,v) for v in value]
            expr=self.constant_list(vals,flat(et))
            if kind=='Vector': expr='Vector.fromList('+expr+')'
            if kind=='Map': expr='Map.fromList('+expr+')'
        else:
            self.types.add(t)
            expr=flat(t)+'('+', '.join(k+' = '+self.constant(typ,record_field(t,value,k)) for k,typ in RECORDS[t].items())+')'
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


COMPACT_DECLARATIONS='''record Machine_Table
    spotCount: Int
    eventCount: Int
    questionCount: Int
    flagCount: Int
    numericDefault: Int
    transitionWidth: Int
    transitions: Bytes.Bytes
    detailSparse: Bytes.Bytes
    detailSparseCount: Int
    detailKeyWidth: Int
    detailValueWidth: Int
    detailOffsets: AotBytes.Table
    details: AotBytes.Table
    answerOffsets: AotBytes.Table
    answers: AotBytes.Table
    lineOffsets: AotBytes.Table
    lines: AotBytes.Table
    boundOffsets: AotBytes.Table
    bounds: AotBytes.Table
    goneOffsets: AotBytes.Table
    gone: AotBytes.Table
    flagBits: AotBytes.Table
    deadBits: AotBytes.Table
    numericOffsets: AotBytes.Table
    numericPlans: AotBytes.Table

record Machine_TableInts
    values: List<Int>
    next: Int

record Machine_TableCells
    values: List<Machine_Cell>
    next: Int

record Machine_TableAdds
    values: List<Machine_Add>
    next: Int

record Machine_TableValues
    values: List<Int>
    next: Int

'''


COMPACT_RUNTIME='''fn machineTableMachine(id: Int, page: Program_Page, moves: Vector<Program_Move>, table: Machine_Table, start: Int) -> Machine_Machine
    Machine_Machine(id = id, world = machineTableWorld(page, moves, table), lines = machineTableCompileLines(table, 0, []), bounds = machineTableCompileBounds(table, 0, []), start = start)

fn machineTableWorld(page: Program_Page, moves: Vector<Program_Move>, table: Machine_Table) -> Machine_World
    Machine_World(page = page, moves = moves, spots = machineTableCompile(table), gone = machineTableCompileGone(table, 0, []), dead = machineTableCompileDead(table, 0, []), compiledEventCount = 0, compiledSteps = Vector.fromList([]), table = table)

fn machineTableCompile(table: Machine_Table) -> Vector<Machine_Spot>
    Vector.fromList(List.reverse(machineTableCompileSpots(table, 0, [])))

fn machineTableCompileSpots(table: Machine_Table, at: Int, done: List<Machine_Spot>) -> List<Machine_Spot>
    match at >= table.spotCount
        true -> done
        false -> machineTableCompileSpot(table, at, done)

fn machineTableCompileSpot(table: Machine_Table, at: Int, done: List<Machine_Spot>) -> List<Machine_Spot>
    steps = List.reverse(machineTableCompileEvents(table, at, 0, []))
    spot = Machine_Spot(made = false, answers = machineTableAnswersAt(table, at), steps = steps, flags = machineTableFlags(table, at, 0, []))
    machineTableCompileSpots(table, at + 1, List.prepend(spot, done))

fn machineTableFlags(table: Machine_Table, at: Int, flag: Int, done: List<Bool>) -> List<Bool>
    match flag >= table.flagCount
        true -> List.reverse(done)
        false -> machineTableFlags(table, at, flag + 1, List.prepend(AotBytes.bit(table.flagBits, at * table.flagCount + flag), done))

fn machineTableCompileGone(table: Machine_Table, at: Int, done: List<List<Int>>) -> Vector<List<Int>>
    match at >= table.spotCount
        true -> Vector.fromList(List.reverse(done))
        false -> machineTableCompileGone(table, at + 1, List.prepend(machineTableGoneAt(table, at), done))

fn machineTableCompileDead(table: Machine_Table, at: Int, done: List<Bool>) -> Vector<Bool>
    match at >= table.spotCount
        true -> Vector.fromList(List.reverse(done))
        false -> machineTableCompileDead(table, at + 1, List.prepend(AotBytes.bit(table.deadBits, at), done))

fn machineTableCompileEvents(table: Machine_Table, at: Int, event: Int, done: List<Machine_Step>) -> List<Machine_Step>
    match event >= table.eventCount
        true -> done
        false -> machineTableCompileEvent(table, at, event, done)

fn machineTableCompileEvent(table: Machine_Table, at: Int, event: Int, done: List<Machine_Step>) -> List<Machine_Step>
    slot = at * table.eventCount + event
    target = machineTableTarget(table, slot) - 1
    match target < 0
        true -> machineTableCompileEvents(table, at, event + 1, done)
        false -> machineTableCompileStep(table, at, event, done, machineTableStepDetails(table, slot, event, target))

fn machineTableCompileStep(table: Machine_Table, at: Int, event: Int, done: List<Machine_Step>, step: Option<Machine_Step>) -> List<Machine_Step>
    match step
        Option.None -> machineTableCompileEvents(table, at, event + 1, done)
        Option.Some(one) -> machineTableCompileEvents(table, at, event + 1, List.prepend(one, done))

fn machineTableNoStep() -> Machine_Step
    Machine_Step(event = -1, target = -1, names = [], limits = [], adds = [])

fn machineTableStep(world: Machine_World, at: Int, event: Int) -> Option<Machine_Step>
    machineTableStepAt(world, at, event)

fn machineTableStepAt(world: Machine_World, at: Int, event: Int) -> Option<Machine_Step>
    machineTableStepList(Option.withDefault(Vector.get(world.spots, at), Machine_Spot(made = false, answers = [], steps = [], flags = [])).steps, event)

fn machineTableKnownStep(world: Machine_World, at: Int, event: Int) -> Machine_Step
    Option.withDefault(machineTableStepAt(world, at, event), machineTableNoStep())

fn machineTableStepList(steps: List<Machine_Step>, event: Int) -> Option<Machine_Step>
    match steps
        [] -> Option.None
        [first, ..rest] -> match first.event == event
            true -> Option.Some(first)
            false -> machineTableStepList(rest, event)

fn machineTableTarget(table: Machine_Table, slot: Int) -> Int
    at = slot * table.transitionWidth
    low = Option.withDefault(Bytes.get(table.transitions, at), 0)
    match table.transitionWidth
        1 -> low
        2 -> low + Option.withDefault(Bytes.get(table.transitions, at + 1), 0) * 128
        _ -> low + Option.withDefault(Bytes.get(table.transitions, at + 1), 0) * 128 + Option.withDefault(Bytes.get(table.transitions, at + 2), 0) * 16384

fn machineTableStepDetails(table: Machine_Table, slot: Int, event: Int, target: Int) -> Option<Machine_Step>
    detail = machineTableDetail(table, slot)
    machineTableStepDetailAt(table, detail, event, target)

fn machineTableDetail(table: Machine_Table, slot: Int) -> Int
    match table.detailSparseCount > 0
        true -> machineTableSparseDetail(table, slot, 0)
        false -> match table.detailOffsets.size == 0
            true -> 0
            false -> AotBytes.u24(table.detailOffsets, slot * 3)

fn machineTableSparseDetail(table: Machine_Table, slot: Int, at: Int) -> Int
    match at >= table.detailSparseCount
        true -> 0
        false -> machineTableSparseDetailAt(table, slot, at)

fn machineTableSparseDetailAt(table: Machine_Table, slot: Int, at: Int) -> Int
    stride = table.detailKeyWidth + table.detailValueWidth
    place = at * stride
    key = machineTableSeven(table.detailSparse, place, table.detailKeyWidth)
    match key == slot
        true -> machineTableSeven(table.detailSparse, place + table.detailKeyWidth, table.detailValueWidth)
        false -> machineTableSparseDetail(table, slot, at + 1)

fn machineTableSeven(data: Bytes.Bytes, at: Int, width: Int) -> Int
    low = Option.withDefault(Bytes.get(data, at), 0)
    match width
        1 -> low
        2 -> low + Option.withDefault(Bytes.get(data, at + 1), 0) * 128
        _ -> low + Option.withDefault(Bytes.get(data, at + 1), 0) * 128 + Option.withDefault(Bytes.get(data, at + 2), 0) * 16384

fn machineTableStepDetailAt(table: Machine_Table, detail: Int, event: Int, target: Int) -> Option<Machine_Step>
    match detail == 0
        true -> Option.Some(Machine_Step(event = event, target = target, names = [], limits = [], adds = []))
        false -> Option.Some(machineTableDetailedStep(table.details, detail - 1, event, target))

fn machineTableDetailedStep(table: AotBytes.Table, at: Int, event: Int, target: Int) -> Machine_Step
    namesCount = AotBytes.var(table, at)
    names = machineTableInts(table, namesCount.next, namesCount.value, true, [])
    limitsCount = AotBytes.var(table, names.next)
    limits = machineTableInts(table, limitsCount.next, limitsCount.value, false, [])
    addsCount = AotBytes.var(table, limits.next)
    adds = machineTableAdds(table, addsCount.next, addsCount.value, [])
    Machine_Step(event = event, target = target, names = names.values, limits = limits.values, adds = adds.values)

fn machineTableInts(table: AotBytes.Table, at: Int, left: Int, isSigned: Bool, done: List<Int>) -> Machine_TableInts
    match left <= 0
        true -> Machine_TableInts(values = List.reverse(done), next = at)
        false -> match isSigned
            true -> machineTableSignedInt(table, at, left, done)
            false -> machineTableUnsignedInt(table, at, left, done)

fn machineTableSignedInt(table: AotBytes.Table, at: Int, left: Int, done: List<Int>) -> Machine_TableInts
    one = AotBytes.signed(table, at)
    machineTableInts(table, one.next, left - 1, true, List.prepend(one.value, done))

fn machineTableUnsignedInt(table: AotBytes.Table, at: Int, left: Int, done: List<Int>) -> Machine_TableInts
    one = AotBytes.var(table, at)
    machineTableInts(table, one.next, left - 1, false, List.prepend(one.value, done))

fn machineTableAdds(table: AotBytes.Table, at: Int, left: Int, done: List<Machine_Add>) -> Machine_TableAdds
    match left <= 0
        true -> Machine_TableAdds(values = List.reverse(done), next = at)
        false -> machineTableOneAdd(table, at, left, done)

fn machineTableOneAdd(table: AotBytes.Table, at: Int, left: Int, done: List<Machine_Add>) -> Machine_TableAdds
    sum = AotBytes.signed(table, at)
    amount = AotBytes.var(table, sum.next)
    machineTableAdds(table, amount.next, left - 1, List.prepend(Machine_Add(sum = sum.value, amount = amount.value), done))

fn machineTableAnswers(world: Machine_World, at: Int) -> List<List<Int>>
    machineTableAnswersAt(world.table, at)

fn machineTableAnswersAt(table: Machine_Table, at: Int) -> List<List<Int>>
    match Bool.or(table.questionCount <= 0, Bool.or(at < 0, at >= table.spotCount))
        true -> []
        false -> machineTableAnswerRows(table.answers, AotBytes.u24(table.answerOffsets, at * 3), table.questionCount, [])

fn machineTableAnswerRows(table: AotBytes.Table, at: Int, left: Int, done: List<List<Int>>) -> List<List<Int>>
    match left <= 0
        true -> List.reverse(done)
        false -> machineTableAnswerRow(table, at, left, done)

fn machineTableAnswerRow(table: AotBytes.Table, at: Int, left: Int, done: List<List<Int>>) -> List<List<Int>>
    count = AotBytes.var(table, at)
    row = machineTableInts(table, count.next, count.value, false, [])
    machineTableAnswerRows(table, row.next, left - 1, List.prepend(row.values, done))

fn machineTableCompileLines(table: Machine_Table, at: Int, done: List<List<List<Machine_Cell>>>) -> Vector<List<List<Machine_Cell>>>
    match at >= table.spotCount
        true -> Vector.fromList(List.reverse(done))
        false -> machineTableCompileLines(table, at + 1, List.prepend(machineTableLinesFromTable(table, at), done))

fn machineTableLinesFromTable(table: Machine_Table, at: Int) -> List<List<Machine_Cell>>
    match table.lineOffsets.size == 0
        true -> []
        false -> machineTableLinesStartAt(table, at)

fn machineTableLinesAt(machine: Machine_Machine, at: Int) -> List<List<Machine_Cell>>
    match Bool.or(machine.world.table.lineOffsets.size == 0, Bool.or(at < 0, at >= machine.world.table.spotCount))
        true -> []
        false -> machineTableLinesStartAt(machine.world.table, at)

fn machineTableLinesStartAt(table: Machine_Table, at: Int) -> List<List<Machine_Cell>>
    start = AotBytes.u24(table.lineOffsets, at * 3)
    count = AotBytes.var(table.lines, start)
    machineTableLineRows(table.lines, count.next, count.value, [])

fn machineTableLineRows(table: AotBytes.Table, at: Int, left: Int, done: List<List<Machine_Cell>>) -> List<List<Machine_Cell>>
    match left <= 0
        true -> List.reverse(done)
        false -> machineTableLineRow(table, at, left, done)

fn machineTableLineRow(table: AotBytes.Table, at: Int, left: Int, done: List<List<Machine_Cell>>) -> List<List<Machine_Cell>>
    count = AotBytes.var(table, at)
    row = machineTableCells(table, count.next, count.value, [])
    machineTableLineRows(table, row.next, left - 1, List.prepend(row.values, done))

fn machineTableCells(table: AotBytes.Table, at: Int, left: Int, done: List<Machine_Cell>) -> Machine_TableCells
    match left <= 0
        true -> Machine_TableCells(values = List.reverse(done), next = at)
        false -> machineTableCell(table, at, left, done)

fn machineTableCell(table: AotBytes.Table, at: Int, left: Int, done: List<Machine_Cell>) -> Machine_TableCells
    sum = AotBytes.signed(table, at)
    part = AotBytes.signed(table, sum.next)
    times = AotBytes.signed(table, part.next)
    cell = Machine_Cell(sum = sum.value, part = part.value, times = times.value)
    machineTableCells(table, times.next, left - 1, List.prepend(cell, done))

fn machineTableCompileBounds(table: Machine_Table, at: Int, done: List<Map<Int, Relative_Bound>>) -> Vector<Map<Int, Relative_Bound>>
    match at >= table.spotCount
        true -> Vector.fromList(List.reverse(done))
        false -> machineTableCompileBounds(table, at + 1, List.prepend(machineTableBoundsFromTable(table, at), done))

fn machineTableBoundsFromTable(table: Machine_Table, at: Int) -> Map<Int, Relative_Bound>
    match table.boundOffsets.size == 0
        true -> {}
        false -> machineTableBoundsStartAt(table, at)

fn machineTableBoundsAt(machine: Machine_Machine, at: Int) -> Map<Int, Relative_Bound>
    match Bool.or(machine.world.table.boundOffsets.size == 0, Bool.or(at < 0, at >= machine.world.table.spotCount))
        true -> {}
        false -> machineTableBoundsStartAt(machine.world.table, at)

fn machineTableBoundsStartAt(table: Machine_Table, at: Int) -> Map<Int, Relative_Bound>
    start = AotBytes.u24(table.boundOffsets, at * 3)
    count = AotBytes.var(table.bounds, start)
    machineTableBounds(table.bounds, count.next, count.value, {})

fn machineTableBounds(table: AotBytes.Table, at: Int, left: Int, done: Map<Int, Relative_Bound>) -> Map<Int, Relative_Bound>
    match left <= 0
        true -> done
        false -> machineTableBound(table, at, left, done)

fn machineTableBound(table: AotBytes.Table, at: Int, left: Int, done: Map<Int, Relative_Bound>) -> Map<Int, Relative_Bound>
    slot = AotBytes.signed(table, at)
    threshold = AotBytes.signed(table, slot.next)
    ceiling = AotBytes.signed(table, threshold.next)
    bound = Relative_Bound(threshold = threshold.value, ceiling = ceiling.value)
    machineTableBounds(table, ceiling.next, left - 1, Map.set(done, slot.value, bound))

fn machineTableGone(world: Machine_World, at: Int) -> List<Int>
    machineTableGoneAt(world.table, at)

fn machineTableGoneAt(table: Machine_Table, at: Int) -> List<Int>
    match Bool.or(table.goneOffsets.size == 0, Bool.or(at < 0, at >= table.spotCount))
        true -> []
        false -> machineTableGoneStart(table, at)

fn machineTableGoneStart(table: Machine_Table, at: Int) -> List<Int>
    start = AotBytes.u24(table.goneOffsets, at * 3)
    count = AotBytes.var(table.gone, start)
    machineTableInts(table.gone, count.next, count.value, true, []).values

fn machineTableFlag(world: Machine_World, at: Int, flag: Int) -> Bool
    match Bool.or(world.table.flagCount <= 0, Bool.or(at < 0, Bool.or(at >= world.table.spotCount, Bool.or(flag < 0, flag >= world.table.flagCount))))
        true -> false
        false -> AotBytes.bit(world.table.flagBits, at * world.table.flagCount + flag)

fn machineTableDead(world: Machine_World, at: Int) -> Bool
    match Bool.or(at < 0, at >= world.table.spotCount)
        true -> false
        false -> AotBytes.bit(world.table.deadBits, at)

fn machineTableAfter(machine: Machine_Machine, step: Machine_Step, at: Int, numbers: Map<Int, Int>, move: Program_Move, args: List<String>) -> Map<Int, Int>
    match machine.world.table.numericDefault < 0
        true -> {}
        false -> machineTableAfterNonempty(machine, step, at, numbers, move, args)

fn machineTableAfterNonempty(machine: Machine_Machine, step: Machine_Step, at: Int, numbers: Map<Int, Int>, move: Program_Move, args: List<String>) -> Map<Int, Int>
    match machine.world.table.numericDefault > 0
        true -> machineTableAfterPlan(machine.world.table.numericPlans, machine.world.table.numericDefault - 1, numbers, args)
        false -> machineTableAfterChecked(machine, step, at, numbers, move, args)

fn machineTableAfterChecked(machine: Machine_Machine, step: Machine_Step, at: Int, numbers: Map<Int, Int>, move: Program_Move, args: List<String>) -> Map<Int, Int>
    match Bool.or(machine.world.table.numericOffsets.size == 0, Bool.or(at < 0, Bool.or(at >= machine.world.table.spotCount, Bool.or(step.event < 0, step.event >= machine.world.table.eventCount))))
        true -> machine_afterGeneric(machine, step, at, numbers, move, args)
        false -> machineTableAfterOffset(machine, step, at, numbers, move, args)

fn machineTableAfterOffset(machine: Machine_Machine, step: Machine_Step, at: Int, numbers: Map<Int, Int>, move: Program_Move, args: List<String>) -> Map<Int, Int>
    cell = (at * machine.world.table.eventCount + step.event) * 3
    offset = AotBytes.u24(machine.world.table.numericOffsets, cell)
    match offset == 0
        true -> machine_afterGeneric(machine, step, at, numbers, move, args)
        false -> machineTableAfterPlan(machine.world.table.numericPlans, offset - 1, numbers, args)

fn machineTableAfterPlan(table: AotBytes.Table, at: Int, numbers: Map<Int, Int>, args: List<String>) -> Map<Int, Int>
    count = AotBytes.var(table, at)
    values = machineTableFormulas(table, count.next, count.value, numbers, args, [])
    machineTablePack(table, values.next, values.values, values.values, 0, {})

fn machineTableFormulas(table: AotBytes.Table, at: Int, left: Int, numbers: Map<Int, Int>, args: List<String>, done: List<Int>) -> Machine_TableValues
    match left <= 0
        true -> Machine_TableValues(values = List.reverse(done), next = at)
        false -> machineTableFormula(table, at, left, numbers, args, done)

fn machineTableFormula(table: AotBytes.Table, at: Int, left: Int, numbers: Map<Int, Int>, args: List<String>, done: List<Int>) -> Machine_TableValues
    denominator = AotBytes.var(table, at)
    count = AotBytes.var(table, denominator.next)
    terms = machineTableTerms(table, count.next, count.value, numbers, 0)
    base = Result.withDefault(Int.div(terms.value, denominator.value), 0)
    gains = machineTableGains(table, terms.next, args, base)
    cap = AotBytes.signed(table, gains.next)
    machineTableFormulas(table, cap.next, left - 1, numbers, args, List.prepend(AotStore.clip(gains.value, cap.value), done))

fn machineTableTerms(table: AotBytes.Table, at: Int, left: Int, numbers: Map<Int, Int>, total: Int) -> AotBytes.Read
    match left <= 0
        true -> AotBytes.Read(value = total, next = at)
        false -> machineTableTerm(table, at, left, numbers, total)

fn machineTableTerm(table: AotBytes.Table, at: Int, left: Int, numbers: Map<Int, Int>, total: Int) -> AotBytes.Read
    slot = AotBytes.var(table, at)
    coefficient = AotBytes.signed(table, slot.next)
    threshold = AotBytes.var(table, coefficient.next)
    match threshold.value == 0
        true -> machineTablePlainTerm(table, threshold.next, left, numbers, total, slot.value, coefficient.value)
        false -> machineTableRelativeTerm(table, threshold.next, left, numbers, total, slot.value, coefficient.value, threshold.value - 1)

fn machineTablePlainTerm(table: AotBytes.Table, at: Int, left: Int, numbers: Map<Int, Int>, total: Int, slot: Int, coefficient: Int) -> AotBytes.Read
    machineTableTerms(table, at, left - 1, numbers, total + coefficient * numeric_get(numbers, slot))

fn machineTableRelativeTerm(table: AotBytes.Table, at: Int, left: Int, numbers: Map<Int, Int>, total: Int, slot: Int, coefficient: Int, threshold: Int) -> AotBytes.Read
    ceiling = AotBytes.signed(table, at)
    value = AotStore.read(numbers, slot, threshold, ceiling.value)
    machineTableTerms(table, ceiling.next, left - 1, numbers, total + coefficient * value)

fn machineTableGains(table: AotBytes.Table, at: Int, args: List<String>, total: Int) -> AotBytes.Read
    count = AotBytes.var(table, at)
    machineTableGainItems(table, count.next, count.value, args, total)

fn machineTableGainItems(table: AotBytes.Table, at: Int, left: Int, args: List<String>, total: Int) -> AotBytes.Read
    match left <= 0
        true -> AotBytes.Read(value = total, next = at)
        false -> machineTableGain(table, at, left, args, total)

fn machineTableGain(table: AotBytes.Table, at: Int, left: Int, args: List<String>, total: Int) -> AotBytes.Read
    times = AotBytes.signed(table, at)
    said = AotBytes.var(table, times.next)
    machineTableGainItems(table, said.next, left - 1, args, total + times.value * machine_amount(said.value, args))

fn machineTablePack(table: AotBytes.Table, at: Int, left: List<Int>, all: List<Int>, slot: Int, done: Map<Int, Int>) -> Map<Int, Int>
    match left
        [] -> done
        [first, ..rest] -> machineTablePackOne(table, at, rest, all, slot, done, first)

fn machineTablePackOne(table: AotBytes.Table, at: Int, rest: List<Int>, all: List<Int>, slot: Int, done: Map<Int, Int>, value: Int) -> Map<Int, Int>
    threshold = AotBytes.var(table, at)
    match threshold.value == 0
        true -> machineTablePack(table, threshold.next, rest, all, slot + 1, numeric_put(done, slot, value))
        false -> machineTablePackRelative(table, threshold.next, rest, all, slot, done, value, threshold.value - 1)

fn machineTablePackRelative(table: AotBytes.Table, at: Int, rest: List<Int>, all: List<Int>, slot: Int, done: Map<Int, Int>, value: Int, threshold: Int) -> Map<Int, Int>
    ceiling = AotBytes.signed(table, at)
    packed = AotStore.relative(done, slot, value, machineTableIntAt(all, threshold), ceiling.value)
    machineTablePack(table, ceiling.next, rest, all, slot + 1, packed)

fn machineTableIntAt(values: List<Int>, at: Int) -> Int
    match values
        [] -> 0
        [first, ..rest] -> match at <= 0
            true -> first
            false -> machineTableIntAt(rest, at - 1)

'''


def runtime():
    funcs={k:room_code(v) for k,v in FUNCTIONS.items()}
    # Board.happen has already established that every part permits the event.
    # Re-entering Machine.happen would repeat names, arguments, predicates and
    # the transition lookup for every part. Keep the public path for other
    # callers, but use this proved path while applying the atomic board update.
    funcs['Machine.happenAllowed']='''fn Machine.happenAllowed(machine: Machine.Machine, memory: Machine.Memory, event: Int, args: List<String>) -> Machine.Memory
    move = Machine.moveAt(machine.world.moves, event)
    match move.makes
        true -> Machine.making(machine, memory, move, Machine.stepFrom(machine, memory.at, event), Machine.unnamed(machine, move, event, args), Machine.givenName(machine, move, event, args))
        false -> match move.about
            true -> Machine.touching(machine, memory, move, event, args)
            false -> Machine.sharing(machine, memory, move, Machine.stepFrom(machine, memory.at, event), args)

'''
    funcs['Board.happenAll']=funcs['Board.happenAll'].replace('Machine.happen(part.machine, mine, event, args)', 'Machine.happenAllowed(part.machine, mine, event, args)')
    # A one-part board can carry the already-found step from its permission
    # test directly into the update. This is the common finite-map shape and
    # avoids decoding/searching the same transition a second time.
    funcs['Machine.happenChecked']='''fn Machine.happenChecked(machine: Machine.Machine, memory: Machine.Memory, event: Int, args: List<String>) -> Machine.Memory
    move = Machine.moveAt(machine.world.moves, event)
    match Bool.and(move.about, Bool.not(move.makes))
        false -> Machine.happenCheckedShared(machine, memory, move, event, args)
        true -> Machine.happenCheckedThing(machine, memory, move, event, args)

fn Machine.happenCheckedShared(machine: Machine.Machine, memory: Machine.Memory, move: Program.Move, event: Int, args: List<String>) -> Machine.Memory
    given = Machine.unnamed(machine, move, event, args)
    step = machineTableKnownStep(machine.world, memory.at, event)
    match Machine.badName(machine, memory, move, event, args)
        "" -> Machine.happenCheckedSharedStep(machine, memory, move, event, args, given, step)
        _ -> memory

fn Machine.happenCheckedSharedStep(machine: Machine.Machine, memory: Machine.Memory, move: Program.Move, event: Int, args: List<String>, given: List<String>, step: Machine.Step) -> Machine.Memory
    match step.target < 0
        true -> memory
        false -> match Bool.and(Machine.enough(given, Machine.leastAt(machine.world.page, event)), Machine.met(step.limits, move.side, machine, memory, Option.None, given))
            false -> memory
            true -> match move.makes
                true -> Machine.making(machine, memory, move, step, given, Machine.givenName(machine, move, event, args))
                false -> Machine.sharing(machine, memory, move, step, given)

fn Machine.happenCheckedThing(machine: Machine.Machine, memory: Machine.Memory, move: Program.Move, event: Int, args: List<String>) -> Machine.Memory
    match args
        [] -> memory
        [name, ..rest] -> Machine.happenCheckedThingFind(machine, memory, move, event, name, rest, memory.things, [])

fn Machine.happenCheckedThingFind(machine: Machine.Machine, memory: Machine.Memory, move: Program.Move, event: Int, name: String, args: List<String>, left: List<Machine.One>, done: List<Machine.One>) -> Machine.Memory
    match left
        [] -> memory
        [first, ..rest] -> match first.name == name
            false -> Machine.happenCheckedThingFind(machine, memory, move, event, name, args, rest, List.prepend(first, done))
            true -> Machine.happenCheckedThingStep(machine, memory, move, event, args, first, List.reverse(done), rest, machineTableKnownStep(machine.world, first.at, event))

fn Machine.happenCheckedThingStep(machine: Machine.Machine, memory: Machine.Memory, move: Program.Move, event: Int, args: List<String>, one: Machine.One, older: List<Machine.One>, younger: List<Machine.One>, step: Machine.Step) -> Machine.Memory
    match step.target < 0
        true -> memory
        false -> match Bool.and(Machine.enough(args, Machine.leastAt(machine.world.page, event)), Machine.met(step.limits, move.side, machine, memory, Option.Some(one), args))
            false -> memory
            true -> Machine.touchedOne(machine, memory, move, step, one, args, older, younger)

fn Machine.touchingStep(machine: Machine.Machine, memory: Machine.Memory, move: Program.Move, step: Machine.Step, name: String, args: List<String>, left: List<Machine.One>, done: List<Machine.One>) -> Machine.Memory
    match left
        [] -> memory
        [first, ..rest] -> match first.name == name
            false -> Machine.touchingStep(machine, memory, move, step, name, args, rest, List.prepend(first, done))
            true -> Machine.touchedOne(machine, memory, move, step, first, args, List.reverse(done), rest)

'''
    funcs['Board.happen']='''fn Board.happen(board: Board.Board, memory: List<Machine.Memory>, event: Int, args: List<String>) -> List<Machine.Memory>
    match board.parts
        [part] -> match memory
            [] -> []
            [mine, .._] -> [Machine.happenChecked(part.machine, mine, event, args)]
        _ -> match Board.may(board, memory, event, args)
            true -> Board.happenAll(board.parts, memory, event, args, [])
            false -> memory

'''
    funcs['Machine.boundsAt']=room_code(FUNCTIONS['Machine.boundsAt'])
    funcs['Machine.linesAt']=room_code(FUNCTIONS['Machine.linesAt'])
    replacements={}
    for name,source in list(funcs.items()):
        for old,new in replacements.items():source=source.replace(old,new)
        funcs[name]=source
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
    # The compact payload is decoded once into the engine's native hot runtime
    # shape. Object access here is intentional; generated source still contains
    # no per-situation literals.
    types={t for t in re.findall(r'\b([A-Z]\w*\.[A-Z]\w*)\b',code) if t.split('.')[0] in MODULES}
    return flat(code)+COMPACT_RUNTIME,types,chosen


def records(types):
    done={};todo=sorted(types,reverse=True)
    while todo:
        t=todo.pop()
        if t in done or t in ('Program.Said','Program.Thing'): continue
        if t not in RECORDS: raise ValueError('unknown runtime type '+t)
        fields=RECORDS[t]
        extra='    id: Int\n' if t=='Machine.Machine' else ''
        tail='    table: Machine_Table\n' if t=='Machine.World' else ''
        done[t]='record '+flat(t)+'\n'+extra+''.join('    '+k+': '+flat(typ)+'\n' for k,typ in fields.items())+tail+'\n'
        for typ in fields.values():
            todo.extend(x for x in re.findall(r'\b[A-Z]\w*\.[A-Z]\w*',mapped_types(typ)) if x not in done)
    return 'type Program_Thing\n    Sum(Int)\n    Number(Int)\n    Given(Int)\n\n'+COMPACT_DECLARATIONS+''.join(done.values())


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
    intent = "Ahead-of-time finite maps in byte-backed data segments, compiled expressions and immutable collection memory."
    exposes [load, begin, may, whyNot, happen, answers, render, stored, stat, argsEmpty, argPush]
    depends [AotBytes, Bytes, MemoryJson, AotStore]
    effects []

'''
    out.mkdir(parents=True,exist_ok=True)
    (out/'compiled.av').write_text(header+declarations+''.join(emit.bindings)+'\n'+code+''.join(emit.code)+snapshot+api)
    (out/'memoryjson.av').write_text((ROOT/'aver/memoryjson.av').read_text())
    for helper in ['aotbytes.av','aotstore.av','aottables.av','numeric.av']:
        (out/helper).write_text((ROOT/'aver'/helper).read_text())
    (out/'manifest.json').write_text(json.dumps({'mode':'mapped','events':[b['name'] for b in model['page']['buttons']], 'expressions':len(emit.saids), 'numericUpdates':update_audit,
        'compactTables':emit.table_stats,'tableEncoding':'low seven bits plus packed high-bit plane in module-level UTF-8 Bytes bindings'},indent=2)+'\n')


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
