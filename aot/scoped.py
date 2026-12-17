#!/usr/bin/env python3
"""Lower an exported Company flight model to ordinary Aver functions.

Collection mechanics are specialized from Company; rule ASTs, parsing, map
construction and the flight interpreter are compile-time dependencies only.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

if not __debug__:
    raise RuntimeError('scoped compiler validation requires Python without -O')

ROOT = Path(__file__).resolve().parent.parent


def lit(s):
    return json.dumps(s, ensure_ascii=False).replace('{', '\\{')


def seq(xs):
    return '[' + ', '.join(xs) + ']'


def strs(xs):
    return seq(map(lit, xs))


def boolean(v):
    return str(v).lower()


def both(op, xs):
    xs = list(xs)
    if not xs:
        return 'true' if op == 'and' else 'false'
    while len(xs) > 1:
        xs = [f'Bool.{op}({xs[i]}, {xs[i+1]})' if i+1 < len(xs) else xs[i]
              for i in range(0, len(xs), 2)]
    return xs[0]


def blocks(path):
    return {m[1]: m[0].rstrip() + '\n\n' for m in re.finditer(
        r'^fn (\w+)\([^\n]*\n(?:(?:[ \t].*|)\n)*', path.read_text(), re.M)}


def closure(all_functions, roots):
    selected = set()
    todo = list(roots)
    while todo:
        name = todo.pop()
        if name in selected:
            continue
        selected.add(name)
        todo.extend(n for n in re.findall(r'(?<![.\w])([a-zA-Z]\w*)\(', all_functions[name])
                    if n in all_functions and n not in selected)
    return ''.join(v for k, v in all_functions.items() if k in selected)


def runtime():
    company = ROOT / 'aver/company.av'
    source = company.read_text()
    functions = blocks(company)
    code = closure(functions, ['begin', 'may', 'whyNot', 'happen', 'answers', 'pairs'])
    records = ''.join(m[0] for m in re.finditer(r'^record (\w+)\n(?:    .*\n)+\n', source, re.M)
                      if m[1] in {'View','Act','Company','Cell','Person','Now','Call','Deciding','Hearing'})
    records = re.sub(r'^    (dead|goneMe|goneYou):.*\n', '', records, flags=re.M)
    code = re.sub(r'Room\.board\(([^()]+)\)\.page\.buttons', r'\1.buttons', code)
    code = re.sub(r', view\.(goneMe|goneYou|dead), view\.own', '', code)
    code = code.replace('Room.Mind.Known([])', 'emptyMind()')
    code = code.replace('Grammar.isOther(', 'isOther(').replace('Program.knows(', 'reservedName(')
    code = code.replace('Text.firstOf(', 'firstOf(').replace('Text.isName(', 'isName(')
    for old,new in {'Room.begin':'scopeBegin','Room.may':'scopeMay','Room.happen':'scopeHappen',
                    'Room.whyNot':'scopeWhy','Room.answers':'scopeAnswers','Room.isOver':'scopeOver'}.items():
        code = code.replace(old, new)
    code = records + code
    for old,new in {'Room.Room':'Scope','Room.Mind':'Mind','Program.Page':'Page',
                    'Program.Button':'Button','Machine.Seen':'AotTables.Seen'}.items():
        code = code.replace(old, new)
    assert not re.search(r'\b(?:Room|Program|Grammar|Text|Machine)\.', code)
    code += closure(blocks(ROOT / 'aver/text.av'), ['firstOf', 'isName'])
    code += '''record Button
    name: String
    needs: String
    least: List<Option<Int>>
    counts: List<String>

record Page
    buttons: List<Button>
    reserved: List<String>

record Scope
    id: Int
    buttons: List<Button>

record Mind
    facts: Map<Int, Int>
    numbers: Map<Int, Int>
    texts: List<String>

fn argsEmpty() -> List<String>
    []

fn argPush(value: String, rest: List<String>) -> List<String>
    List.prepend(value, rest)

fn emptyMind() -> Mind
    Mind(facts = {}, numbers = {}, texts = [])

fn isOther(s: String) -> Bool
    String.startsWith(s, "else__")

fn reservedName(page: Page, name: String) -> Bool
    List.contains(page.reserved, name)

fn whole(s: String) -> Int
    Result.withDefault(Int.fromString(s), -1)

fn argument(args: List<String>, at: Int) -> String
    match at < 0
        true -> ""
        false -> firstOf(List.drop(args, at))

fn quoted(text: String) -> String
    match List.contains(["yes", "no", "none", "hidden"], text)
        true -> "\\\"{text}\\\""
        false -> text

fn yesNo(so: Bool) -> String
    match so
        true -> "yes"
        false -> "no"

fn include(who: String, label: String, values: List<String>, rest: List<AotTables.Seen>) -> List<AotTables.Seen>
    match values
        [] -> rest
        _ -> List.prepend(AotTables.Seen(who = who, label = label, answers = values), rest)

fn needing(words: List<String>) -> String
    match words
        [] -> "not now"
        _ -> "needs " + String.join(words, " and ")

fn render(tables: Company, state: Now) -> String
    AotTables.view(answers(tables, state))

fn stat(state: Now) -> Int
    List.len(state.people)

'''
    return code


class Emitter:
    def __init__(self):
        self.code = []
        self.pool = {}
        self.list_id = 0
        self.fixed_graphs = {}
        self.fixed_roots = set()

    def fixed(self, root, definitions):
        """Least fixed point of compiled Boolean functions; negative edges are sealed.

        This follows Lives.fixed/lineValue: only positive reachable lines grow,
        and a line beneath not is solved separately before it is read.
        """
        key = json.dumps(definitions, separators=(',', ':'))
        if key not in self.fixed_graphs:
            self.fixed_graphs[key] = len(self.fixed_graphs)
        gid = self.fixed_graphs[key]
        prefix = f'fix{gid}Root{root}'
        if (gid, root) in self.fixed_roots:
            return prefix+'(m)'
        self.fixed_roots.add((gid, root))
        reached = set()

        def sealed(w):
            tag, *a = w
            if tag == 'Line': return self.fixed(a[0], definitions)
            if tag == 'Not': return 'Bool.not('+sealed(a[0])+')'
            if tag in ('And', 'Or'): return both(tag.lower(), map(sealed, a))
            return self.word(w)

        def expression(w):
            tag, *a = w
            if tag == 'Line':
                reached.add(a[0])
                return f'Map.has(values, {a[0]})'
            if tag in ('And', 'Or'): return both(tag.lower(), map(expression, a))
            return sealed(w)

        reached.add(root)
        expressions = {}
        while reached - expressions.keys():
            n = min(reached - expressions.keys())
            expressions[n] = expression(definitions[n])
        for n, body in expressions.items():
            self.fn(prefix+f'Line{n}', 'm: Mind, values: Map<Int, Bool>', 'Map<Int, Bool>', [
                f'    match {body}', f'        true -> Map.set(values, {n}, true)',
                '        false -> values'])
        loop = ['    v0 = values']
        for i,n in enumerate(sorted(expressions)):
            loop.append(f'    v{i+1} = {prefix}Line{n}(m, v{i})')
        loop += [f'    match Map.len(v{len(expressions)}) == Map.len(values)',
                 f'        true -> Map.has(values, {root})',
                 f'        false -> {prefix}Grow(m, v{len(expressions)})']
        self.fn(prefix+'Grow', 'm: Mind, values: Map<Int, Bool>', 'Bool', loop)
        self.fn(prefix, 'm: Mind', 'Bool', prefix+'Grow(m, {})')
        return prefix+'(m)'

    def fn(self, name, args, typ, body):
        if isinstance(body, str):
            body = ['    ' + body]
        self.code.append(f'fn {name}({args}) -> {typ}\n' + '\n'.join(body) + '\n\n')

    def constant_list(self, values, typ):
        # Bounded construction, also for metadata containing many events.
        n = self.list_id
        self.list_id += 1
        lines = ['    a0: List<' + typ + '> = []']
        chunks = [values[i:i+16] for i in range(0, len(values), 16)]
        for i,chunk in enumerate(reversed(chunks)):
            lines.append(f'    chunk{i}: List<{typ}> = {seq(chunk)}')
            lines.append(f'    a{i+1} = List.concat(chunk{i}, a{i})')
        lines.append(f'    a{len(chunks)}')
        self.fn(f'constant{n}', '', f'List<{typ}>', lines)
        return f'constant{n}()'

    def word(self, w, lines=(), visiting=(), could=False, wanted=True):
        tag, *a = w
        if could:
            if tag == 'Is':
                body = f'Bool.or(Map.has(loose, {a[0]}), (Numeric.get(m.facts, {a[0]}) == {a[1]}) == {boolean(wanted)})'
            elif tag == 'Known':
                body = boolean(a[0] == wanted)
            elif tag == 'Not':
                return self.word(a[0], could=True, wanted=not wanted)
            elif tag in ('And', 'Or'):
                op = 'and' if (tag == 'And') == wanted else 'or'
                body = both(op, [self.word(x, could=True, wanted=wanted) for x in a])
            else:
                # Flight.could deliberately treats Fix, Line and modal wrappers as unknown.
                body = 'true'
        else:
            if tag == 'Is': body = f'Numeric.get(m.facts, {a[0]}) == {a[1]}'
            elif tag == 'Known': body = boolean(a[0])
            elif tag == 'Not': body = f'Bool.not({self.word(a[0], lines, visiting)})'
            elif tag in ('And', 'Or'):
                body = both(tag.lower(), [self.word(x, lines, visiting) for x in a])
            elif tag in ('Surely', 'Maybe'): return self.word(a[0], lines, visiting)
            elif tag == 'Fix':
                try:
                    return self.word(['Line', a[0]], a[1], ())
                except RecursionError:
                    return self.fixed(a[0], a[1])
            elif tag == 'Line':
                assert 0 <= a[0] < len(lines), 'missing named definition'
                if a[0] in visiting:
                    raise RecursionError('recursive word')
                return self.word(lines[a[0]], lines, (*visiting, a[0]))
            else: raise ValueError(tag)
        key = (could, body)
        if key not in self.pool:
            name = 'word' + str(len(self.pool))
            self.pool[key] = name
            self.fn(name, 'm: Mind' + (', loose: Map<Int, Bool>' if could else ''), 'Bool', body)
        return self.pool[key] + ('(m, loose)' if could else '(m)')

    def parts(self, parts, known, gain=False):
        terms = [str(known)]
        for p in parts:
            tag, n = p['what']
            if tag == 'Given': value = f'whole(argument(args, {n}))'
            elif tag == 'Sum' and not gain: value = f'Numeric.get(m.numbers, {n})'
            else: raise ValueError(f'unsupported numeric term {p}')
            terms.append(f'({p["times"]} * {value})')
        return '(' + ' + '.join(terms) + ')'

    def met(self, s):
        tag,*a=s
        if tag == 'Check':
            assert a[0] in ('>', '>=', '<', '<=', '==', '!=', '=')
            sign = '==' if a[0] == '=' else a[0]
            return f'{self.parts(a[1], a[2])} {sign} 0'
        if tag in ('All','Any'):
            return both('and' if tag == 'All' else 'or', map(self.met,a[0]))
        return 'true'

    def spoken(self, s):
        tag,*a=s
        if tag == 'Word': return lit(a[0])
        if tag == 'Count': return f'String.fromInt({self.parts(a[0],a[1])})'
        if tag in ('Check','All','Any'): return f'yesNo({self.met(s)})'
        if tag == 'Carried': return f'quoted(argument(m.texts, {2*a[0] + (0 if a[1] else 1)}))'
        raise ValueError(s)

    def amount(self, s):
        tag,*a=s
        if tag == 'Word':
            return str(int(a[0]))
        if tag == 'Count': return self.parts(a[0], a[1], gain=True)
        raise ValueError(f'unsupported increment {s}')

    def scope(self, p, sid, own):
        assert not p['apart'] and not p['thing'], 'apart/closed entity lowering required'
        assert p['flags'] == 0, 'closed entity flags require a separate lowering'
        assert all(x['who'] == 0 for x in p['acts']), 'separate participant histories are unsupported'
        assert len(p['acts']) == len(p['buttons']) == len(p['moves'])
        selectors = iter([x['word'] for x in p['selectors']])
        selected = lambda values: [(s, ['Known',True] if len(values)==1 else next(selectors)) for s in values]
        questions=[]
        for q in p['asked']:
            assert not q['about'] and q['side']==0
            options=[selected(q['answers']) for _ in range(2**len(q['ahead']))]
            closed = next(selectors) if q['closes'] else ['Known',False]
            questions.append((q, options, closed))
        moves=[]
        for move in p['moves']:
            assert not move['makes'] and not move['about'] and move['side']==0
            limits=[selected(x) for x in move['limits']]
            gains=[(g['sum'],selected(g['amounts'])) for g in move['gains']]
            moves.append((move,limits,gains))
        assert next(selectors,None) is None, 'unconsumed selectors'
        prefix=f's{sid}'
        textslots = 2*max([x[0]+1 for m in p['moves'] for x in m['carries']]+[0])
        self.fn(prefix+'Begin','','Mind',f'Mind(facts = {{}}, numbers = {{}}, texts = {strs([""]*textslots)})')
        whycalls=[];changecalls=[]
        for e,(act,button,(move,limits,gains)) in enumerate(zip(p['acts'],p['buttons'],moves)):
            # A limit becomes a runtime check only when its selected alternative is unique.
            checks=[]
            for options in limits:
                checks.append(both('and', [f'Bool.or(Bool.not({self.word(w)}), {self.met(s)})'
                    for s,w in options if s[0] in ('Check','All','Any')]))
            enough=[f'List.len(args) == {len(button["least"])}']
            enough.extend(f'whole(argument(args, {i})) >= {n}' for i,n in enumerate(button['least']) if n is not None)
            may=both('and',[self.word(act['needs']),*enough,*checks])
            self.fn(prefix+f'May{e}', 'm: Mind, args: List<String>', 'Bool', may)
            lines=[f'    match {prefix}May{e}(m, args)', '        true -> ""',
                   f'        false -> match {self.word(act["needs"])}',
                   f'            false -> needing({strs(button["words"])})',
                   f'            true -> needing({prefix}Missing{e}(m, args))']
            self.fn(prefix+f'Why{e}', 'm: Mind, args: List<String>', 'String', lines)
            lines=['    a0: List<String> = []']
            for i,(check,label) in enumerate(reversed(list(zip(checks,button['limits'])))):
                lines += [f'    a{i+1} = AotStore.choose(Bool.not({check}), {lit(label)}, a{i})']
            lines.append(f'    a{len(checks)}')
            self.fn(prefix+f'Missing{e}', 'm: Mind, args: List<String>', 'List<String>', lines)
            whycalls.append(f'{prefix}Why{e}(m, args)')
            lines=['    f0 = m.facts']
            for i,w in enumerate(act['writes']):
                assert 0 <= w['place'] < p['places']
                lines.append(f'    f{i+1} = AotStore.fact(f{i}, {w["place"]}, {w["value"]})')
            lines.append('    n0: Map<Int, Int> = {}')
            for n in range(p['sums']):
                old='0' if n in move['resets'] else f'Numeric.get(m.numbers, {n})'
                terms=[old]
                for slot,opts in gains:
                    if slot != n: continue
                    for j,(s,w) in enumerate(opts):
                        name=prefix+f'Gain{e}Slot{n}Alt{j}'
                        self.fn(name,'m: Mind, args: List<String>','Int',[
                            f'    match {self.word(w)}',f'        true -> {self.amount(s)}','        false -> 0'])
                        terms.append(name+'(m, args)')
                value=' + '.join(terms)
                cap=p['caps'][n] if n<len(p['caps']) else -1
                lines.append(f'    n{n+1} = AotStore.fact(n{n}, {n}, AotStore.clip({value}, {cap}))')
            carried=dict(move['carries'])
            texts=[f'argument(args, {carried[i//2]})' if i%2==0 and i//2 in carried else f'argument(m.texts, {i})' for i in range(textslots)]
            lines.append(f'    Mind(facts = f{len(act["writes"])}, numbers = n{p["sums"]}, texts = {seq(texts)})')
            self.fn(prefix+f'Change{e}','m: Mind, args: List<String>','Mind',lines)
            changecalls.append(prefix+f'Change{e}(m, args)')
        self.dispatch(prefix+'Why','event: Int, m: Mind, args: List<String>', 'String', 'event', whycalls, '"not now"')
        self.dispatch(prefix+'Change','event: Int, m: Mind, args: List<String>', 'Mind', 'event',changecalls,'m')
        answerlines=['    args: List<String> = []','    a0: List<AotTables.Seen> = []']
        for i,(q,alternatives,closed) in enumerate(questions):
            lines=['    args: List<String> = []','    a0: List<String> = []']
            opts=[]
            for branch, values in enumerate(alternatives):
                conditions=[]
                for bit,group in enumerate(q['ahead']):
                    mask=sum(1 << e for e in p['aheads'][group])
                    conditions.append(f'Bits.and(future, {mask}) '+('==' if branch & (1 << (len(q['ahead'])-1-bit)) else '!=')+' 0')
                opts.extend((s,w,both('and',conditions)) for s,w in values)
            # The non-apart raw machine presents ordinary alternatives before texts.
            opts=sorted(opts,key=lambda x:x[0][0]=='Carried')
            for j,(s,w,condition) in enumerate(reversed(opts)):
                lines.append(f'    a{j+1} = AotStore.choose(Bool.and({condition}, {self.word(w)}), {self.spoken(s)}, a{j})')
            lines += [f'    match {self.word(closed)}','        true -> []',f'        false -> AotStore.unique(a{len(opts)})']
            self.fn(prefix+f'Answer{i}','m: Mind, future: Int','List<String>',lines)
        answerlines.insert(0, f'    future = {prefix}Future(m)' if p['future'] else '    future = 0')
        for j,(i,(q,_,_)) in enumerate(reversed(list(enumerate(questions)))):
            answerlines.append(f'    a{j+1} = include({lit(q["who"])}, {lit(q["text"])}, {prefix}Answer{i}(m, future), a{j})')
        answerlines.append(f'    a{len(questions)}')
        self.fn(prefix+'Answers','m: Mind','List<AotTables.Seen>',answerlines)
        # Compile Flight.loosened/could and Room.onlySilence without a rule evaluator.
        lines=['    l0 = loose']
        for i,act in enumerate(p['acts']):
            step=[f'    match {self.word(act["needs"],could=True)}','        false -> loose','        true -> '+prefix+f'LooseWrites{i}(m, loose)']
            self.fn(prefix+f'LooseAct{i}','m: Mind, loose: Map<Int, Bool>','Map<Int, Bool>',step)
            writes=['    l0 = loose']
            for j,w in enumerate(act['writes']):
                writes += [f'    l{j+1} = match Numeric.get(m.facts, {w["place"]}) == {w["value"]}',f'        true -> l{j}',f'        false -> Map.set(l{j}, {w["place"]}, true)']
            writes.append(f'    l{len(act["writes"])}')
            self.fn(prefix+f'LooseWrites{i}','m: Mind, loose: Map<Int, Bool>','Map<Int, Bool>',writes)
            lines.append(f'    l{i+1} = {prefix}LooseAct{i}(m, l{i})')
        lines += [f'    match Map.len(l{len(p["acts"])}) == Map.len(loose)', '        true -> loose',f'        false -> {prefix}Loose(m, l{len(p["acts"])})']
        self.fn(prefix+'Loose','m: Mind, loose: Map<Int, Bool>','Map<Int, Bool>',lines)
        # mightSay ignores closing selectors, matching the interpreter's conservative analysis.
        silence=[f'Bool.not({self.word(p["acts"][e]["needs"],could=True)})' for e in own]
        for q,alternatives,_ in questions:
            for s,w in [pair for opts in alternatives for pair in opts]:
                if s[0]=='Word' and s[1] in ('none','hidden'): continue
                could=self.word(w,could=True)
                if s==['Word','no'] and q['who'].startswith('#'):
                    silence.append(f'Bool.or({lit(q["who"])} != asker, Bool.not({could}))')
                else: silence.append(f'Bool.not({could})')
        self.fn(prefix+'Over','m: Mind, asker: String','Bool',[
            f'    loose = {prefix}Loose(m, {{}})',f'    {both("and",silence)}'])
        if p['future']:
            assert not any(m['limits'] for m in p['moves']), 'future queries with numeric limits require mapped lowering'
            self.future(p, prefix)

    def future(self, p, prefix):
        # Compiled successor functions, breadth-first reachability and the same
        # early-positive stopping rule as Flight.walked with near=0.
        total=(1 << len(p['acts']))-1
        known=both('and',[f'Bits.and(can, {sum(1 << e for e in group)}) != 0' for group in p['aheads']])
        self.dispatch(prefix+'FutureMay','m: Mind, event: Int','Bool','event',
                      [self.word(a['needs']) for a in p['acts']],'false')
        for e,a in enumerate(p['acts']):
            lines=['    f0 = facts']
            for i,w in enumerate(a['writes']):
                lines.append(f'    f{i+1} = AotStore.fact(f{i}, {w["place"]}, {w["value"]})')
            lines.append(f'    f{len(a["writes"])}')
            self.fn(prefix+f'FutureStep{e}','facts: Map<Int, Int>','Map<Int, Int>',lines)
        self.dispatch(prefix+'FutureStep','facts: Map<Int, Int>, event: Int','Map<Int, Int>','event',
                      [prefix+f'FutureStep{e}(facts)' for e in range(len(p['acts']))],'facts')
        self.fn(prefix+'Future','m: Mind','Int',f'{prefix}Walk([m.facts], [], {{}}, 0)')
        self.fn(prefix+'Walk','wave: List<Map<Int, Int>>, next: List<Map<Int, Int>>, seen: Map<List<Tuple<Int, Int>>, Bool>, can: Int','Int',[
            f'    match {known}',f'        true -> {total}',
            '        false -> match wave','            [] -> match next','                [] -> can',
            f'                _ -> {prefix}Walk(List.reverse(next), [], seen, can)',
            f'            [first, ..rest] -> {prefix}Around(Mind(facts = first, numbers = {{}}, texts = []), 0, rest, next, seen, can)'])
        self.fn(prefix+'Around','m: Mind, event: Int, wave: List<Map<Int, Int>>, next: List<Map<Int, Int>>, seen: Map<List<Tuple<Int, Int>>, Bool>, can: Int','Int',[
            f'    match event >= {len(p["acts"])}',f'        true -> {prefix}Walk(wave, next, seen, can)',
            f'        false -> match {prefix}FutureMay(m, event)',
            f'            false -> {prefix}Around(m, event + 1, wave, next, seen, can)',
            f'            true -> {prefix}Met(m, event, wave, next, seen, can)'])
        self.fn(prefix+'Met','m: Mind, event: Int, wave: List<Map<Int, Int>>, next: List<Map<Int, Int>>, seen: Map<List<Tuple<Int, Int>>, Bool>, can: Int','Int',[
            f'    fresh = {prefix}FutureStep(m.facts, event)',
            '    key = Map.entries(fresh)',
            '    flags = Bits.or(can, Result.withDefault(Bits.shiftLeft(1, event), 0))',
            '    match Map.has(seen, key)',
            f'        true -> {prefix}Around(m, event + 1, wave, next, seen, flags)',
            f'        false -> {prefix}Around(m, event + 1, wave, List.prepend(fresh, next), Map.set(seen, key, true), flags)'])

    def dispatch(self,name,args,typ,on,calls,default):
        self.fn(name,args,typ,[f'    match {on}', *[f'        {i} -> {v}' for i,v in enumerate(calls)],f'        _ -> {default}'])

    def metadata(self, model):
        def buttons(bs):
            return self.constant_list([f'Button(name = {lit(b["name"])}, needs = {lit(b["needs"])}, least = {seq("Option.None" if n is None else f"Option.Some({n})" for n in b["least"])}, counts = {strs(b["counts"])})' for b in bs], 'Button')
        scopes=[model['shared']]+[v['page'] for v in model['views']]
        scopevals=[f'Scope(id = {i}, buttons = {buttons(p["buttons"])})' for i,p in enumerate(scopes)]
        views=[]
        for i,v in enumerate(model['views']):
            # Maps of >64 entries also need sequential construction.
            lines=['    m0: Map<String, Int> = {}']
            for e,b in enumerate(v['page']['buttons']): lines.append(f'    m{e+1} = Map.set(m{e}, {lit(b["name"])}, {e})')
            lines.append(f'    m{len(v["page"]["buttons"])}')
            self.fn(f'eventIndex{i}','','Map<String, Int>',lines)
            views.append(f'View(kinds = {strs(v["kinds"])}, board = {scopevals[i+1]}, at = eventIndex{i}(), own = {seq(map(str,v["own"]))})')
        reserved=model['people']+[name for k in model['kinds'] for name in k['values']]
        acts=[f'Act(event = {lit(a["event"])}, values = {strs(a["values"])}, new = {a["new"]})' for a in model['acts']]
        self.fn('load','','Company',f'Company(page = Page(buttons = {buttons(model["buttons"])}, reserved = {strs(reserved)}), board = {scopevals[0]}, views = {seq(views)}, acts = {self.constant_list(acts,"Act")})')
        self.dispatch('scopeBegin','board: Scope','Mind','board.id',[f's{i}Begin()' for i in range(len(scopes))],'emptyMind()')
        self.dispatch('scopeWhy','board: Scope, m: Mind, event: Int, args: List<String>','String','board.id',[f's{i}Why(event, m, args)' for i in range(len(scopes))],'"not now"')
        self.fn('scopeMay','board: Scope, m: Mind, event: Int, args: List<String>','Bool','scopeWhy(board, m, event, args) == ""')
        self.fn('scopeHappen','board: Scope, m: Mind, event: Int, args: List<String>','Mind',['    match scopeMay(board, m, event, args)','        false -> m','        true -> scopeChange(board, m, event, args)'])
        self.dispatch('scopeChange','board: Scope, m: Mind, event: Int, args: List<String>','Mind','board.id',[f's{i}Change(event, m, args)' for i in range(len(scopes))],'m')
        self.dispatch('scopeAnswers','board: Scope, m: Mind','List<AotTables.Seen>','board.id',[f's{i}Answers(m)' for i in range(len(scopes))],'[]')
        self.dispatch('scopeOver','board: Scope, m: Mind, asker: String','Bool','board.id',[f's{i}Over(m, asker)' for i in range(len(scopes))],'false')


def build(model, out):
    emit=Emitter()
    for i,p in enumerate([model['shared']]+[v['page'] for v in model['views']]):
        emit.scope(p,i,[] if i==0 else model['views'][i-1]['own'])
    emit.metadata(model)
    header='''module Compiled
    intent = "Generated scoped flight functions with shared pair defaults and sparse exceptions."
    exposes [Company, Now, load, begin, may, whyNot, happen, answers, render, stored, pairs, stat, argsEmpty, argPush]
    depends [AotStore, AotTables, Numeric, MemoryJson]
    effects []

'''
    out.mkdir(parents=True,exist_ok=True)
    (out/'compiled.av').write_text(header+runtime()+''.join(emit.code)+(ROOT/'aot/scoped_snapshot.av').read_text())
    for name in ['aotstore.av','aottables.av','numeric.av','memoryjson.av']:
        shutil.copyfile(ROOT/'aver'/name,out/name)
    (out/'manifest.json').write_text(json.dumps({'mode':'scoped','events':[b['name'] for b in model['buttons']],
        'companySha256':hashlib.sha256((ROOT/'aver/company.av').read_bytes()).hexdigest(),
        'scopes':[{'kinds':[],'facts':model['shared']['places']}] + [{'kinds':v['kinds'],'facts':v['page']['places']} for v in model['views']]},indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ir',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    build(json.loads(args.ir.read_text()),args.out)
