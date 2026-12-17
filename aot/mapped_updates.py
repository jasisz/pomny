"""Build-time numeric coordinate plans, including apart and retired objects.

Each proposed old-slot equation is reconstructed over raw (sum, participant)
coordinates with exact fractions. Unrepresentable plans keep the engine's
general coordinate operation; they never receive an approximate equation.
"""
from fractions import Fraction
from math import lcm
import json


def cells(line):
    result={}
    for cell in line:
        key=(cell['sum'],cell['part'])
        result[key]=result.get(key,0)+cell['times']
    return {k:v for k,v in result.items() if v}


def pull(line, at, step, machine):
    world=machine['world'];page=world['page'];move=world['moves'][step['event']]
    result={}
    def add(key,value):result[key]=result.get(key,0)+value
    for cell in line:
        s,p,w=cell['sum'],cell['part'],cell['times']
        if s>=page['sums']:
            for retired in world['gone'][at]:
                way=next((x for x in world['spots'][retired]['steps'] if x['event']==step['event']),None)
                if way is not None and page['sums']+way['target']==s:
                    add((page['sums']+retired,0),w)
        elif s in move['resets'] or (move['makes'] and s not in page['early']):
            continue
        elif page['apart'] and move['side']==0:
            if p==0:
                for participant in range(page['program']['people']+1):add((s,participant),w)
        else:add((s,p),w)
    return {k:v for k,v in result.items() if v}


def coefficients(wanted,layout):
    result=[];rebuilt={}
    for slot,line in enumerate(layout):
        if not line:continue
        lead=line[0]
        if not lead['times']:raise ValueError('zero numeric pivot')
        c=Fraction(wanted.get((lead['sum'],lead['part']),0),lead['times'])
        if not c:continue
        result.append((slot,c))
        for key,value in cells(line).items():rebuilt[key]=rebuilt.get(key,0)+c*value
    rebuilt={k:v for k,v in rebuilt.items() if v}
    if rebuilt!=wanted:raise ValueError('numeric coordinate reconstruction failed')
    return result


def bounds_at(machine,at):
    return dict(machine['bounds'][at]) if at<len(machine['bounds']) else {}


def read(slot,bounds):
    b=bounds.get(slot)
    return f'AotStore.read(numbers, {slot}, {b["threshold"]}, {b["ceiling"]})' if b else f'numeric_get(numbers, {slot})'


def linear(terms,bounds):
    denominator=lcm(*(c.denominator for _,c in terms)) if terms else 1
    expression=' + '.join(f'({int(c*denominator)} * {read(slot,bounds)})' for slot,c in terms) or '0'
    return expression if denominator==1 else f'Result.withDefault(Int.div({expression}, {denominator}), 0)'


def plan(machine,at,step,saids,solve):
    world=machine['world'];page=world['page'];move=world['moves'][step['event']]
    old=machine['lines'][at];new=machine['lines'][step['target']]
    before=bounds_at(machine,at);after=bounds_at(machine,step['target'])
    for bounds,size in [(before,len(old)),(after,len(new))]:
        if any(s<0 or s>=size or b['threshold']<0 or b['threshold']>=size or b['threshold'] in bounds for s,b in bounds.items()):
            raise ValueError('relative default chain')
    lines=[]
    for slot,line in enumerate(new):
        expression=linear(solve(pull(line,at,step,machine),old),before)
        raw=cells(line)
        for gain in step['adds']:
            times=raw.get((gain['sum'],move['side']),0)
            if times:
                expression+=f' + ({times} * amount{saids[json.dumps(gain["amount"],ensure_ascii=False)]}(args))'
        cap=-1
        if len(line)==1 and line[0]['part']==0 and line[0]['times']==1:
            s=line[0]['sum']
            if s<len(page['caps']):cap=page['caps'][s]
        lines.append(f'    v{slot} = AotStore.clip({expression}, {cap})')
    lines.append('    n0: Map<Int, Int> = {}')
    for slot in range(len(new)):
        b=after.get(slot)
        expression=(f'AotStore.relative(n{slot}, {slot}, v{slot}, v{b["threshold"]}, {b["ceiling"]})'
                    if b else f'numeric_put(n{slot}, {slot}, v{slot})')
        lines.append(f'    n{slot+1} = {expression}')
    lines.append(f'    n{len(new)}')
    return lines


def compact_plan(machine,at,step,emit,solve,unsigned,signed):
    """Encode the same proved equations as data instead of unrolled code."""
    world=machine['world'];page=world['page'];move=world['moves'][step['event']]
    old=machine['lines'][at];new=machine['lines'][step['target']]
    before=bounds_at(machine,at);after=bounds_at(machine,step['target'])
    for bounds,size in [(before,len(old)),(after,len(new))]:
        if any(s<0 or s>=size or b['threshold']<0 or b['threshold']>=size or b['threshold'] in bounds for s,b in bounds.items()):
            raise ValueError('relative default chain')
    formulas=[]
    for line in new:
        terms=solve(pull(line,at,step,machine),old)
        denominator=lcm(*(c.denominator for _,c in terms)) if terms else 1
        encoded_terms=[]
        for slot,coefficient in terms:
            bound=before.get(slot)
            encoded_terms.append((slot,int(coefficient*denominator),bound))
        raw=cells(line);gains=[]
        for gain in step['adds']:
            times=raw.get((gain['sum'],move['side']),0)
            if times:
                said=int(emit.constant('Program.Said',gain['amount']))
                gains.append((times,said))
        cap=-1
        if len(line)==1 and line[0]['part']==0 and line[0]['times']==1:
            sum_id=line[0]['sum']
            if sum_id<len(page['caps']):cap=page['caps'][sum_id]
        formulas.append((denominator,encoded_terms,gains,cap))
    out=bytearray(unsigned(len(formulas)))
    for denominator,terms,gains,cap in formulas:
        out.extend(unsigned(denominator));out.extend(unsigned(len(terms)))
        for slot,coefficient,bound in terms:
            out.extend(unsigned(slot));out.extend(signed(coefficient))
            out.extend(unsigned(0 if bound is None else bound['threshold']+1))
            if bound is not None:out.extend(signed(bound['ceiling']))
        out.extend(unsigned(len(gains)))
        for times,said in gains:
            out.extend(signed(times));out.extend(unsigned(said))
        out.extend(signed(cap))
    for slot in range(len(formulas)):
        bound=after.get(slot)
        out.extend(unsigned(0 if bound is None else bound['threshold']+1))
        if bound is not None:out.extend(signed(bound['ceiling']))
    return bytes(out)


def compact_numeric(emit,machine,unsigned,signed,little24):
    layout_ids={};layouts={};solutions={}
    for layout in machine['lines']:
        key=tuple(tuple((c['sum'],c['part'],c['times']) for c in line) for line in layout)
        layout_ids[id(layout)]=layouts.setdefault(key,len(layouts))
    def solve(wanted,layout):
        key=(layout_ids[id(layout)],tuple(sorted(wanted.items())))
        if key not in solutions:solutions[key]=coefficients(wanted,layout)
        return solutions[key]
    if all(not layout for layout in machine['lines']):
        return ({'numericOffsets':b'','numericPlans':b''},
                {'transitions':sum(len(s['steps']) for s in machine['world']['spots']),'uniqueFunctions':0,'uniquePlans':0,'fallbacks':0,'directEmpty':True},-1)
    events=len(machine['world']['moves']);spots=machine['world']['spots']
    offsets=bytearray(len(spots)*events*3);plans=bytearray();known={}
    count=0;fallbacks=0
    for at,spot in enumerate(spots):
        for step in spot['steps']:
            count+=1
            try:payload=compact_plan(machine,at,step,emit,solve,unsigned,signed)
            except ValueError:
                fallbacks+=1;continue
            offset=known.get(payload)
            if offset is None:
                offset=len(plans);known[payload]=offset;plans.extend(payload)
            cell=(at*events+step['event'])*3
            offsets[cell:cell+3]=little24(offset+1)
    direct_empty=fallbacks==0 and set(known)=={b'\0'}
    if direct_empty:
        offsets=bytearray();plans=bytearray();default=-1
    elif fallbacks==0 and len(known)==1:
        # A uniform machine needs neither per-transition dispatch nor a dense
        # offset table.  Decode its one plan directly.
        offsets=bytearray();default=next(iter(known.values()))+1
    else:default=0
    return ({'numericOffsets':bytes(offsets),'numericPlans':bytes(plans)},
            {'transitions':count,'uniqueFunctions':0,'uniquePlans':len(known),'fallbacks':fallbacks,'directEmpty':direct_empty},default)


def emit_updates(emit):
    if hasattr(emit,'numeric_audits'):
        body='{}' if emit.numeric_audits and all(x['directEmpty'] for x in emit.numeric_audits) else 'machineTableAfter(machine, step, at, numbers, move, args)'
        emit.fn('compiledAfter','machine: Machine_Machine, step: Machine_Step, at: Int, numbers: Map<Int, Int>, move: Program_Move, args: List<String>','Map<Int, Int>',
                body)
        return {'transitions':sum(x['transitions'] for x in emit.numeric_audits),
                'uniqueFunctions':0,'uniquePlans':sum(x['uniquePlans'] for x in emit.numeric_audits),
                'fallbacks':sum(x['fallbacks'] for x in emit.numeric_audits)}
    pool={};count=0;fallbacks=0;machine_calls=[]
    signature='machine: Machine_Machine, step: Machine_Step, at: Int, numbers: Map<Int, Int>, move: Program_Move, args: List<String>'
    fallback='machine_afterGeneric(machine, step, at, numbers, move, args)'
    for mid,machine in enumerate(emit.machines):
        # Many situations share the same coordinate basis. Prove each raw
        # equation once, retaining exact arithmetic and the generic fallback.
        layout_ids={};layouts={};solutions={}
        for layout in machine['lines']:
            key=tuple(tuple((c['sum'],c['part'],c['times']) for c in line) for line in layout)
            layout_ids[id(layout)]=layouts.setdefault(key,len(layouts))
        def solve(wanted,layout):
            key=(layout_ids[id(layout)],tuple(sorted(wanted.items())))
            if key not in solutions:solutions[key]=coefficients(wanted,layout)
            return solutions[key]
        if all(not layout for layout in machine['lines']):
            machine_calls.append('{}')
            count+=sum(len(s['steps']) for s in machine['world']['spots'])
            continue
        row_calls=[];all_calls=[];machine_fallbacks=0
        for at,spot in enumerate(machine['world']['spots']):
            calls={}
            for step in spot['steps']:
                try:body=plan(machine,at,step,emit.saids,solve)
                except ValueError:
                    fallbacks+=1;machine_fallbacks+=1;continue
                key='\n'.join(body)
                if key not in pool:
                    name='numericUpdate'+str(len(pool));pool[key]=name
                    emit.fn(name,'numbers: Map<Int, Int>, args: List<String>','Map<Int, Int>',body)
                call=pool[key]+'(numbers, args)'
                calls[step['event']]=call;all_calls.append(call);count+=1
            row_calls.append(calls)
        # A machine whose every transition has the same proved coordinate
        # update needs no situation/event dispatch.  Rows is the large case:
        # 35,842 transitions all have one body.
        if machine_fallbacks==0 and all_calls and len(set(all_calls))==1:
            machine_calls.append(all_calls[0]);continue
        rows=[]
        for at,calls in enumerate(row_calls):
            name=f'updateMachine{mid}At{at}'
            emit.fn(name,signature,'Map<Int, Int>',[
                '    match step.event',*[f'        {e} -> {v}' for e,v in sorted(calls.items())],f'        _ -> {fallback}'])
            rows.append(name+'(machine, step, at, numbers, move, args)')
        name=f'updateMachine{mid}'
        emit.dispatch(name,signature,'Map<Int, Int>','at',rows,fallback)
        machine_calls.append(name+'(machine, step, at, numbers, move, args)')
    emit.dispatch('compiledAfter',signature,'Map<Int, Int>','machine.id',machine_calls,fallback)
    return {'transitions':count,'uniqueFunctions':len(pool),'fallbacks':fallbacks}
