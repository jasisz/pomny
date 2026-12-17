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


class LandingEmitter(Emitter):
    """Rebuild expanded runtime values, then use the engine's landing path.

    Reader/Program construction remains a build-time concern.  The delivered
    value starts at Company/Room/Flight, so Find.from and Machine.landing are
    exactly the same implementation as Web.open's flight fallback.
    """
    def __init__(self):
        super().__init__()
        self.data = {}
        self.indexes = 0

    def cached(self, kind, value, make):
        key=(kind,json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')))
        if key in self.data:
            return self.data[key]+'()'
        name='landingData'+str(len(self.data));self.data[key]=name
        self.fn(name,'',kind,make())
        return name+'()'

    def values(self, values, typ):
        return self.constant_list(list(values),typ)

    def strings(self, values):
        return self.values([lit(x) for x in values],'String')

    def ints(self, values):
        return self.values([str(x) for x in values],'Int')

    def options(self, values):
        return self.values(['Option.None' if x is None else f'Option.Some({x})' for x in values],'Option<Int>')

    def word_value(self, value):
        def make():
            tag,*a=value
            if tag=='Is': return f'Lives.Word.Is({a[0]}, {a[1]})'
            if tag=='Known': return f'Lives.Word.Known({boolean(a[0])})'
            if tag=='Not': return f'Lives.Word.Not({self.word_value(a[0])})'
            if tag in ('And','Or'): return f'Lives.Word.{tag}({self.word_value(a[0])}, {self.word_value(a[1])})'
            if tag in ('Surely','Maybe'): return f'Lives.Word.{tag}({self.word_value(a[0])})'
            if tag=='Line': return f'Lives.Word.Line({a[0]})'
            if tag=='Fix':
                lines=self.values([self.word_value(x) for x in a[1]],'Lives.Word')
                return f'Lives.Word.Fix({a[0]}, Vector.fromList({lines}), {boolean(a[2])})'
            raise ValueError('unknown Lives.Word '+tag)
        return self.cached('Lives.Word',value,make)

    def thing(self, value):
        return f'Program.Thing.{value[0]}({value[1]})'

    def part(self, value):
        return f'Program.Part(what = {self.thing(value["what"])}, times = {value["times"]})'

    def said(self, value):
        def make():
            tag,*a=value
            if tag=='Word': return f'Program.Said.Word({lit(a[0])})'
            if tag=='Count': return f'Program.Said.Count({self.values([self.part(x) for x in a[0]],"Program.Part")}, {a[1]})'
            if tag=='Check': return f'Program.Said.Check({lit(a[0])}, {self.values([self.part(x) for x in a[1]],"Program.Part")}, {a[2]})'
            if tag in ('All','Any'): return f'Program.Said.{tag}({self.values([self.said(x) for x in a[0]],"Program.Said")})'
            if tag=='Carried': return f'Program.Said.Carried({a[0]}, {boolean(a[1])})'
            raise ValueError('unknown Program.Said '+tag)
        return self.cached('Program.Said',value,make)

    def button(self, value):
        return self.cached('Program.Button',value,lambda:
            f'Program.Button(name = {lit(value["name"])}, who = {lit(value["who"])}, needs = {lit(value["needs"])}, words = {self.strings(value["words"])}, limits = {self.strings(value["limits"])}, least = {self.options(value["least"])}, counts = {self.strings(value["counts"])}, named = {boolean(value["named"])})')

    def asked(self, value):
        return self.cached('Program.Asked',value,lambda:
            f'Program.Asked(who = {lit(value["who"])}, text = {lit(value["text"])}, side = {value["side"]}, answers = {self.values([self.said(x) for x in value["answers"]],"Program.Said")}, ahead = {self.ints(value["ahead"])}, closes = {boolean(value["closes"])}, about = {boolean(value["about"])}, hides = {boolean(value["hides"])})')

    def move(self, value):
        def make():
            limits=self.values([self.values([self.said(x) for x in row],'Program.Said') for row in value['limits']],'List<Program.Said>')
            gains=self.values([f'Program.Gain(sum = {g["sum"]}, weight = {lit(g["weight"])}, amounts = {self.values([self.said(x) for x in g["amounts"]],"Program.Said")})' for g in value['gains']],'Program.Gain')
            carries=self.values([f'({x[0]}, {x[1]})' for x in value['carries']],'Tuple<Int, Int>')
            return f'Program.Move(side = {value["side"]}, limits = {limits}, gains = {gains}, resets = {self.ints(value["resets"])}, makes = {boolean(value["makes"])}, about = {boolean(value["about"])}, carries = {carries})'
        return self.cached('Program.Move',value,make)

    def act(self, value):
        who='Lives.Who.Together' if value['who']==0 else f'Lives.Who.Person({value["who"]-1})'
        writes=self.values([f'Apart.Write(place = {x["place"]}, value = {x["value"]})' for x in value['writes']],'Apart.Write')
        return f'Lives.Act(who = {who}, needs = {self.word_value(value["needs"])}, writes = {writes})'

    def question(self, value):
        who='Lives.Who.Together' if value['who']==0 else f'Lives.Who.Person({value["who"]-1})'
        return f'Lives.Question(who = {who}, word = {self.word_value(value["word"])})'

    def kind(self, value):
        least='Option.None' if value['least'] is None else f'Option.Some({value["least"]})'
        return f'Grammar.Kind(name = {lit(value["name"])}, values = {self.strings(value["values"])}, least = {least})'

    def comer(self, value):
        return f'Grammar.Comer(kind = {lit(value["kind"])}, maker = {lit(value["maker"])}, place = {value["place"]})'

    def page(self, value):
        def make():
            acts=self.values([self.act(x) for x in value['acts']],'Lives.Act')
            questions=self.values([self.question(x) for x in value['selectors']],'Lives.Question')
            program=f'Lives.Program(people = {value["programPeople"]}, places = {value["places"]}, acts = {acts}, asked = {questions})'
            buttons=self.values([self.button(x) for x in value['buttons']],'Program.Button')
            asked=self.values([self.asked(x) for x in value['asked']],'Program.Asked')
            moves=self.values([self.move(x) for x in value['moves']],'Program.Move')
            flags=self.values([f'Program.Flag(sum = {x["sum"]}, side = {x["side"]})' for x in value['flags']],'Program.Flag')
            kinds=self.values([self.kind(x) for x in value['kinds']],'Grammar.Kind')
            comers=self.values([self.comer(x) for x in value['comers']],'Grammar.Comer')
            maker=value['comers'][0]['maker'] if value['comers'] else ''
            book=f'Grammar.Book(kinds = {kinds}, events = [], words = [], endings = [], people = [], thing = {lit(value["thing"])}, maker = {lit(maker)}, comers = {comers}, everyone = false, circular = [], pool = [])'
            places='Program.Places(at = [], names = [], lines = [], pool = Lives.Word.Known(false))'
            aheads=self.values([self.ints(x) for x in value['aheads']],'List<Int>')
            return f'Program.Page(program = {program}, buttons = {buttons}, asked = {asked}, moves = {moves}, people = {self.strings(value["people"])}, aheads = {aheads}, apart = {boolean(value["apart"])}, own = {self.ints(value["own"])}, early = {self.ints(value["early"])}, sums = {value["sums"]}, flags = {flags}, book = {book}, places = {places}, carried = [], added = [], caps = Vector.fromList({self.ints(value["caps"])}) )'
        return self.cached('Program.Page',value,make)

    def room(self, page):
        return f'Room.Room.Aloft(Flight.Flight(page = {self.page(page)}, near = 40))'

    def index(self, buttons):
        name='landingIndex'+str(self.indexes);self.indexes+=1
        lines=['    m0: Map<String, Int> = {}']
        for at,button in enumerate(buttons):
            lines.append(f'    m{at+1} = Map.set(m{at}, {lit(button["name"])}, {at})')
        lines.append(f'    m{len(buttons)}')
        self.fn(name,'','Map<String, Int>',lines)
        return name+'()'

    def company(self, model):
        shared=self.room(model['shared'])
        views=[]
        for value in model['views']:
            views.append(f'Company.View(kinds = {self.strings(value["kinds"])}, board = {self.room(value["page"])}, at = {self.index(value["page"]["buttons"])}, dead = [], goneMe = [], goneYou = [], own = {self.ints(value["own"])})')
        acts=self.values([f'Company.Act(event = {lit(x["event"])}, values = {self.strings(x["values"])}, new = {x["new"]})' for x in model['acts']],'Company.Act')
        page=self.page(model.get('page',model['shared']))
        return f'Company.Company(page = {page}, board = {shared}, views = {self.values(views,"Company.View")}, acts = {acts})'


def packed7(raw):
    high=bytearray((len(raw)+6)//7);low=bytearray()
    for at,value in enumerate(raw):
        low.append(value&127)
        if value&128:high[at//7]|=1<<(at%7)
    return bytes(low+high)


def data_literal(raw):
    named={8:r'\b',12:r'\f',10:r'\n',13:r'\r',9:r'\t',34:r'\"',92:r'\\',123:'{{',125:'}}'}
    return '"'+''.join(named.get(value,chr(value)) for value in raw)+'"'


class LandingBinary:
    """Intern the expanded flight model into one fixed-width reference graph."""
    def __init__(self):
        self.data=bytearray();self.cache={};self.pending=set()

    def u(self,value):
        assert 0<=value<16777216,value
        return bytes((value&255,(value>>8)&255,(value>>16)&255))

    def s(self,value):
        return self.u(value*2 if value>=0 else -value*2-1)

    def b(self,value):return bytes((1 if value else 0,))

    def intern(self,kind,value,make):
        key=(kind,json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')))
        if key in self.cache:return self.cache[key]
        assert key not in self.pending,'recursive compact value'
        self.pending.add(key);payload=make();self.pending.remove(key)
        at=len(self.data);self.data.extend(payload);self.cache[key]=at
        assert len(self.data)<16777216,'expanded program is larger than compact 24-bit table'
        return at

    def refs(self,kind,values,one):
        return self.intern(kind,values,lambda:self.u(len(values))+b''.join(self.u(one(x)) for x in values))

    def string(self,value):
        return self.intern('string',value,lambda:self.u(len(value.encode()))+value.encode())

    def ints(self,values):
        return self.intern('ints',values,lambda:self.u(len(values))+b''.join(self.s(x) for x in values))

    def strings(self,values):return self.refs('strings',values,self.string)
    def int_rows(self,values):return self.refs('intRows',values,self.ints)

    def word(self,value):
        def make():
            tag,*a=value;tags={'Is':0,'Known':1,'Not':2,'And':3,'Or':4,'Surely':5,'Maybe':6,'Line':7,'Fix':8}
            out=bytes((tags[tag],))
            if tag=='Is':return out+self.s(a[0])+self.s(a[1])
            if tag=='Known':return out+self.b(a[0])
            if tag in ('Not','Surely','Maybe'):return out+self.u(self.word(a[0]))
            if tag in ('And','Or'):return out+self.u(self.word(a[0]))+self.u(self.word(a[1]))
            if tag=='Line':return out+self.s(a[0])
            return out+self.s(a[0])+self.u(self.words(a[1]))+self.b(a[2])
        return self.intern('word',value,make)

    def words(self,values):return self.refs('words',values,self.word)

    def writes(self,values):
        return self.intern('writes',values,lambda:self.u(len(values))+b''.join(self.s(x['place'])+self.s(x['value']) for x in values))

    def acts(self,values):
        return self.intern('acts',values,lambda:self.u(len(values))+b''.join(self.s(x['who'])+self.u(self.word(x['needs']))+self.u(self.writes(x['writes'])) for x in values))

    def questions(self,values):
        return self.intern('questions',values,lambda:self.u(len(values))+b''.join(self.s(x['who'])+self.u(self.word(x['word'])) for x in values))

    def parts(self,values):
        tags={'Sum':0,'Number':1,'Given':2}
        return self.intern('parts',values,lambda:self.u(len(values))+b''.join(bytes((tags[x['what'][0]],))+self.s(x['what'][1])+self.s(x['times']) for x in values))

    def said(self,value):
        def make():
            tag,*a=value;tags={'Word':0,'Count':1,'Check':2,'All':3,'Any':4,'Carried':5};out=bytes((tags[tag],))
            if tag=='Word':return out+self.u(self.string(a[0]))
            if tag=='Count':return out+self.u(self.parts(a[0]))+self.s(a[1])
            if tag=='Check':return out+self.u(self.string(a[0]))+self.u(self.parts(a[1]))+self.s(a[2])
            if tag in ('All','Any'):return out+self.u(self.saids(a[0]))
            return out+self.s(a[0])+self.b(a[1])
        return self.intern('said',value,make)

    def saids(self,values):return self.refs('saids',values,self.said)
    def said_rows(self,values):return self.refs('saidRows',values,self.saids)

    def options(self,values):
        def make():
            out=bytearray(self.u(len(values)))
            for value in values:
                out.extend(self.b(value is not None))
                if value is not None:out.extend(self.s(value))
            return bytes(out)
        return self.intern('options',values,make)

    def button(self,value):
        return self.intern('button',value,lambda:b''.join([
            self.u(self.string(value['name'])),self.u(self.string(value['who'])),self.u(self.string(value['needs'])),
            self.u(self.strings(value['words'])),self.u(self.strings(value['limits'])),self.u(self.options(value['least'])),
            self.u(self.strings(value['counts'])),self.b(value['named'])]))

    def buttons(self,values):return self.refs('buttons',values,self.button)

    def one_asked(self,value):
        return self.intern('asked',value,lambda:b''.join([
            self.u(self.string(value['who'])),self.u(self.string(value['text'])),self.s(value['side']),
            self.u(self.saids(value['answers'])),self.u(self.ints(value['ahead'])),self.b(value['closes']),
            self.b(value['about']),self.b(value['hides'])]))

    def asked(self,values):return self.refs('askedList',values,self.one_asked)

    def gains(self,values):
        return self.intern('gains',values,lambda:self.u(len(values))+b''.join(self.s(x['sum'])+self.u(self.string(x['weight']))+self.u(self.saids(x['amounts'])) for x in values))

    def pairs(self,values):
        return self.intern('pairs',values,lambda:self.u(len(values))+b''.join(self.s(x[0])+self.s(x[1]) for x in values))

    def move(self,value):
        return self.intern('move',value,lambda:b''.join([
            self.s(value['side']),self.u(self.said_rows(value['limits'])),self.u(self.gains(value['gains'])),
            self.u(self.ints(value['resets'])),self.b(value['makes']),self.b(value['about']),self.u(self.pairs(value['carries']))]))

    def moves(self,values):return self.refs('moves',values,self.move)

    def flags(self,values):
        return self.intern('flags',values,lambda:self.u(len(values))+b''.join(self.s(x['sum'])+self.s(x['side']) for x in values))

    def kinds(self,values):
        return self.intern('kinds',values,lambda:self.u(len(values))+b''.join(self.u(self.string(x['name']))+self.u(self.strings(x['values']))+self.s(-1 if x['least'] is None else x['least']) for x in values))

    def comers(self,values):
        return self.intern('comers',values,lambda:self.u(len(values))+b''.join(self.u(self.string(x['kind']))+self.u(self.string(x['maker']))+self.s(x['place']) for x in values))

    def page(self,value):
        def make():
            maker=value['comers'][0]['maker'] if value['comers'] else ''
            return b''.join([
                self.s(value['programPeople']),self.s(value['places']),self.u(self.acts(value['acts'])),self.u(self.questions(value['selectors'])),
                self.u(self.buttons(value['buttons'])),self.u(self.asked(value['asked'])),self.u(self.moves(value['moves'])),
                self.u(self.strings(value['people'])),self.u(self.int_rows(value['aheads'])),self.b(value['apart']),
                self.u(self.ints(value['own'])),self.u(self.ints(value['early'])),self.s(value['sums']),self.u(self.flags(value['flags'])),
                self.u(self.kinds(value['kinds'])),self.u(self.string(value['thing'])),self.u(self.string(maker)),
                self.u(self.comers(value['comers'])),self.u(self.ints(value['caps']))])
        return self.intern('page',value,make)

    def company_acts(self,values):
        return self.intern('companyActs',values,lambda:self.u(len(values))+b''.join(self.u(self.string(x['event']))+self.u(self.strings(x['values']))+self.s(x['new']) for x in values))

    def company(self,model):
        main=self.page(model.get('page',model['shared']));shared=self.page(model['shared'])
        view_data=b''.join(self.u(self.strings(x['kinds']))+self.u(self.page(x['page']))+self.u(self.ints(x['own'])) for x in model['views'])
        payload=self.u(main)+self.u(shared)+self.u(len(model['views']))+view_data+self.u(self.company_acts(model['acts']))
        at=len(self.data);self.data.extend(payload);return at


def compiled_landing_machine(source):
    """Give a landed Machine one dense transition table built exactly once.

    This transformation is applied only to the copied AOT runtime module.  The
    oracle engine remains untouched.  Flight/Find/Machine.landing still derive
    the same spots and migrate the same memory; `finished` merely indexes those
    already-derived steps so later events do not interpret a per-spot list.
    """
    source=source.replace('''    endings: Map<Int, List<String>>
''','''    endings: Map<Int, List<String>>
    compiledEventCount: Int
    compiledSteps: Vector<Option<Step>>
''',1)
    old='''    world = World(page = Program.lean(page), moves = moves, spots = Vector.fromList([Spot.update(plain, answers = rawTexts(plain.answers, keeps, inAnswers(plain.answers, keeps, upTo(List.len(keeps), []), []), []))]), gone = Vector.fromList([goneIn(none().world, 0)]), dead = Vector.fromList([false]), endings = {})'''
    new='''    ready = Spot.update(plain, answers = rawTexts(plain.answers, keeps, inAnswers(plain.answers, keeps, upTo(List.len(keeps), []), []), []))
    readySpots = [ready]
    eventCount = List.len(page.buttons)
    world = World(page = Program.lean(page), moves = moves, spots = Vector.fromList(readySpots), gone = Vector.fromList([goneIn(none().world, 0)]), dead = Vector.fromList([false]), endings = {}, compiledEventCount = eventCount, compiledSteps = compileSteps(readySpots, eventCount))'''
    assert old in source
    source=source.replace(old,new,1)
    old='''    world = World(page = lean, moves = moves, spots = at, dead = lost, gone = Vector.fromList(goneAt(pairs, lost, size, 0, [])), endings = MemorySituations.cache(page.asked, endings(spots, 0, [])))'''
    new='''    eventCount = List.len(lean.buttons)
    world = World(page = lean, moves = moves, spots = at, dead = lost, gone = Vector.fromList(goneAt(pairs, lost, size, 0, [])), endings = MemorySituations.cache(page.asked, endings(spots, 0, [])), compiledEventCount = eventCount, compiledSteps = compileSteps(spots, eventCount))'''
    assert old in source
    source=source.replace(old,new,1)
    marker='''fn stepsAt(spots: Vector<Spot>, at: Int) -> List<Step>
'''
    compiled='''fn compileSteps(spots: List<Spot>, eventCount: Int) -> Vector<Option<Step>>
    ? "A compact dense transition index, constructed once when landing finishes."
    Vector.fromList(List.reverse(compileStepSpots(spots, eventCount, [])))

fn compileStepSpots(spots: List<Spot>, eventCount: Int, done: List<Option<Step>>) -> List<Option<Step>>
    match spots
        [] -> done
        [first, ..rest] -> compileStepRow(rest, first.steps, eventCount, 0, done)

fn compileStepRow(rest: List<Spot>, steps: List<Step>, eventCount: Int, event: Int, done: List<Option<Step>>) -> List<Option<Step>>
    match event >= eventCount
        true -> compileStepSpots(rest, eventCount, done)
        false -> compileStepRow(rest, steps, eventCount, event + 1, List.prepend(stepAt(steps, event), done))

fn compiledStep(world: World, at: Int, event: Int) -> Option<Step>
    match Bool.or(at < 0, Bool.or(at >= Vector.len(world.spots), Bool.or(event < 0, event >= world.compiledEventCount)))
        true -> Option.None
        false -> Option.withDefault(Vector.get(world.compiledSteps, at * world.compiledEventCount + event), Option.None)

'''
    assert marker in source
    source=source.replace(marker,compiled+marker,1)
    replacements={
        'stepAt(stepsAt(world.spots, first), event)':'compiledStep(world, first, event)',
        'stepAt(stepsAt(machine.world.spots, at), event)':'compiledStep(machine.world, at, event)',
    }
    for old,new in replacements.items():
        assert old in source
        source=source.replace(old,new)
    assert 'stepAt(stepsAt(' not in source
    return source


def copy_runtime_modules(out, roots):
    modules={}
    for path in (ROOT/'aver').glob('*.av'):
        match=re.search(r'^module (\w+)',path.read_text(),re.M)
        if match:modules[match[1]]=path
    todo=list(roots);copied=set()
    while todo:
        module=todo.pop()
        if module in copied:continue
        path=modules.get(module)
        # Standard-library modules (Bytes, List, Map, ...) have no source file
        # in this repository and are resolved by Aver itself.
        if path is None:continue
        copied.add(module);source=path.read_text()
        if module=='Machine':source=compiled_landing_machine(source)
        match=re.search(r'\bdepends\s*\[([^]]*)\]',source,re.S)
        if match:todo.extend(re.findall(r'\b[A-Z]\w*\b',match[1]))
        (out/path.name).write_text(source)
    return sorted(copied)


def build(model, out):
    binary=LandingBinary();root=binary.company(model);raw=bytes(binary.data);encoded=packed7(raw)
    binding='landingProgram: Bytes.Bytes = String.toUtf8('+data_literal(encoded)+')\n\n'
    company=f'AotLandingData.company(AotBytes.Table(data = landingProgram, size = {len(raw)}), {root})'
    header='''module Compiled
    intent = "Byte-backed expanded program using Web.open's shared flight landing runtime."
    exposes [load, begin, may, whyNot, happen, answers, render, stored, pairs, stat, argsEmpty, argPush]
    depends [AotBytes, AotData, AotLandingData, AotScopeMemory, Apart, Bytes, Company, Flight, Grammar, Lives, Machine, Program, Room]
    effects []

record State
    now: Company.Now
    seen: List<Machine.Seen>

fn cached(tables: Company.Company, now: Company.Now) -> State
    State(now = now, seen = Company.answers(tables, now))

fn load() -> Company.Company
    COMPANY

fn begin(tables: Company.Company) -> State
    cached(tables, Company.begin(tables))

fn may(tables: Company.Company, state: State, event: Int, args: List<String>) -> Bool
    Company.may(tables, state.now, event, args)

fn whyNot(tables: Company.Company, state: State, event: Int, args: List<String>) -> String
    Company.whyNot(tables, state.now, event, args)

fn happen(tables: Company.Company, state: State, event: Int, args: List<String>) -> State
    cached(tables, Company.happen(tables, state.now, event, args))

fn answers(tables: Company.Company, state: State) -> List<Machine.Seen>
    state.seen

fn render(tables: Company.Company, state: State) -> String
    AotData.seen(state.seen)

fn stored(state: State) -> String
    AotScopeMemory.stored(state.now)

fn pairs(tables: Company.Company, state: State) -> Int
    Company.pairs(state.now)

fn stat(state: State) -> Int
    List.len(state.now.people) + List.len(Room.things(state.now.memory))

fn argsEmpty() -> List<String>
    []

fn argPush(value: String, rest: List<String>) -> List<String>
    List.prepend(value, rest)

'''.replace('COMPANY',company)
    out.mkdir(parents=True,exist_ok=True)
    (out/'compiled.av').write_text(header+binding)
    copied=copy_runtime_modules(out,['AotBytes','AotData','AotLandingData','AotScopeMemory','Apart','Bytes','Company','Flight','Grammar','Lives','Machine','Program','Room'])
    (out/'manifest.json').write_text(json.dumps({'mode':'scoped','events':[b['name'] for b in model['buttons']],
        'companySha256':hashlib.sha256((ROOT/'aver/company.av').read_bytes()).hexdigest(),
        'landing':'Flight.landed/Find.from/Machine.landing near=40','answers':'cached after begin/happen',
        'landedExecution':'dense state-by-event step table constructed once by Machine.finished',
        'compactProgram':{'rawBytes':len(raw),'encodedBytes':len(encoded),'rootOffset':root,
                          'encoding':'fixed-width 24-bit interned graph; low seven bits plus packed high-bit plane'},
        'runtimeModules':copied,
        'scopes':[{'kinds':[],'facts':model['shared']['places']}] + [{'kinds':v['kinds'],'facts':v['page']['places']} for v in model['views']]},indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ir',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    build(json.loads(args.ir.read_text()),args.out)
