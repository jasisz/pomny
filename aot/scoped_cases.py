#!/usr/bin/env python3
"""Deterministic creation, numeric, text, pair and forgetting histories."""
import json
from pathlib import Path
import random

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'build/aot-trial/cases'
OUT.mkdir(parents=True,exist_ok=True)
catalog=[]


def trial(line):
    words=line.split(' ');event,values=words[0],words[1:];came=[]
    if event in ('hire','screen'): button,given,came=event,values,values
    elif event=='deliver': button,given=f'{event} {values[0]} #N',values[1:]
    elif event in ('enrol','report'): button,given=f'{event} @ {values[1]}',values[:1]
    elif event=='measure': button,given=f'{event} @ @ {values[2]}',values[:2]
    elif event in ('confirm','object'): button,given=f'{event} @ @',values
    elif event in ('mild','severe'):
        values=[values[0],' '.join(values[1:])];button,given=f'{event} @ ##T',values
    elif values: button,given=f'{event} @',values
    else: button,given=event,[]
    return [line,button,'|'.join(given),event,'|'.join(values),'|'.join(came)]


def simple(line):
    values=line.split(' ');event=values.pop(0)
    button=event if event=='arrive' else event+' '+' '.join(['@']*len(values))
    return [line,button,'|'.join(values),event,'|'.join(values),'|'.join(values) if event=='arrive' else '']


def save(program,name,lines,cast,judge=True,fixture=None):
    fixture=fixture or (trial if program=='trial' else simple)
    (OUT/f'{name}.tsv').write_text('\n'.join('\t'.join(fixture(s)) for s in lines)+'\n')
    (OUT/f'{name}.cast').write_text('\n'.join(k+'\t'+'|'.join(v) for k,v in cast.items())+'\n')
    catalog.append(dict(program=program,name=name,attempts=len(lines),judge=judge))


demo=[s.strip() for s in (ROOT/'examples/trial.events').read_text().splitlines() if s.strip()]
save('trial','demo',demo,{'P':['Ola','Jan','Ewa'],'D':['Adam','Beata','Celina']})
# Keep the prior lifecycle regression verbatim, but use the current interpreter.
owed=(ROOT/'aot/fixtures/trial-owed.events').read_text().splitlines()
save('trial','owed',owed,{'P':['Ola','Jan','Ewa'],'D':['Adam','Beata','Celina']})


def lifecycle(seed,patients,doctors,rounds=1):
    rng=random.Random(seed)
    lines=[f'hire {d}' for d in doctors]+['approve','deliver drug 1000000000000','deliver placebo 1000000000000','start']
    for r in range(rounds):
        # All are simultaneously alive, then names are reused after deletion.
        for i,p in enumerate(patients):
            lines += [f'screen {p}',f'inform {p}',f'consent {p}',f'fit {p}',f'enrol {p} '+('drug' if i%2==0 else 'placebo')]
        if r==0:
            lines+=['amend']
            for p in patients: lines += [f'dose {p}',f'inform {p}',f'consent {p}']
        for day in range(3):
            for p in patients:
                lines += [f'dose {p}',f'dose {p}']
                if day==0:
                    lines += [f'mild {p} '+rng.choice(['no','none','hidden','yes','żółw 🐢 "quote" \\ slash {braces}','a'*300])]
            if day<2: lines+=['tomorrow']
        for i,p in enumerate(patients):
            d=doctors[i%len(doctors)];other=doctors[(i+1)%len(doctors)]
            lines += [f'measure {d} {p} '+rng.choice(['better','same','worse']),f'confirm {d} {p}']
            if i%3==0: lines += [f'object {other} {p}',f'measure {other} {p} better',f'confirm {d} {p}']
            else: lines += [f'confirm {other} {p}']
        for p in patients: lines += [f'withdraw {p}',f'dose {p}']
    lines+=['close','lock','reveal','tomorrow']
    return lines


for seed in range(4):
    ps=[f'P{i:04}' for i in range(6)];ds=[f'D{i:04}' for i in range(4)]
    # Judge has fixed names and keeps historical identities; reused names are
    # checked against Company instead, whose semantics explicitly permits reuse.
    save('trial',f'lifecycle{seed}',lifecycle(seed,ps,ds),{'P':ps,'D':ds})
ps=[f'P{i:04}' for i in range(16)];ds=[f'D{i:04}' for i in range(12)]
save('trial','many',lifecycle(42,ps,ds),{'P':ps,'D':ds},False)
save('trial','reuse',lifecycle(43,ps[:8],ds[:6],3),{'P':ps[:8],'D':ds[:6]},False)

# Withdrawal with an owed safety report must retain the patient and payload,
# and a correct report must remove all occurrences of their identity and text.
for seed in range(4):
    rng=random.Random(seed);ps=[f'P{i:04}' for i in range(6)];ds=[f'D{i:04}' for i in range(3)]
    lines=[f'hire {d}' for d in ds]+['approve','deliver drug 999999999999999999999999','deliver placebo 999999999999999999999999','start']
    for i,p in enumerate(ps):
        arm='drug' if i%2==0 else 'placebo';wrong='placebo' if arm=='drug' else 'drug'
        lines += [f'screen {p}',f'inform {p}',f'consent {p}',f'fit {p}',f'enrol {p} {arm}',f'dose {p}',f'severe {p} payload_{p}_żółw',f'envelope {p}',f'withdraw {p}',f'report {p} {wrong}',f'report {p} {arm}']
    lines+=['close','lock','reveal'];save('trial',f'illness{seed}',lines,{'P':ps,'D':ds})

for seed in range(6):
    rng=random.Random(seed);ps=[f'P{i:04}' for i in range(6)];ds=[f'D{i:04}' for i in range(4)]
    lines=[f'hire {d}' for d in ds]+['approve','deliver drug 50','deliver placebo 50','start']+[f'screen {p}' for p in ps]
    choices=['inform','consent','fit','unfit','dose','recover','envelope','lose']
    for _ in range(200):
        p=rng.choice(ps);d=rng.choice(ds);event=rng.randrange(16)
        if event<8: lines.append(f'{choices[event]} {p}')
        elif event==8: lines.append(f'enrol {p} '+rng.choice(['drug','placebo']))
        elif event==9: lines.append(f'measure {d} {p} '+rng.choice(['better','same','worse']))
        elif event==10: lines.append(f'{rng.choice(["confirm","object"])} {d} {p}')
        elif event==11: lines.append(f'{rng.choice(["mild","severe"])} {p} '+rng.choice(['no','hidden','a long note 🐢']))
        elif event==12: lines.append(f'report {p} '+rng.choice(['drug','placebo']))
        else: lines.append(rng.choice(['tomorrow','halt','resume','amend']))
    lines += ['stop']+[f'withdraw {p}' for p in ps]+['close','lock','reveal']
    save('trial',f'random{seed}',lines,{'P':ps,'D':ds})

# Invalid argument shapes and automatic naming are engine-only checks.
rows=[]
def invalid(button,args):
    return ['api '+repr((button,args)),button,'|'.join(args),'invalid','','']
for button,args in [('hire',[]),('hire',[]),('hire',['n1']),('hire',['bad name']),('hire',['bad__name']),('hire',['world']),('hire',['żółw']),('hire',['x','y']),('nonsense',[]),('deliver drug #N',[]),('deliver drug #N',['NaN']),('approve',[]),('deliver drug #N',['0']),('deliver drug #N',['-1']),('deliver drug #N',['1','2']),('confirm @ @',['n1']),('confirm @ @',['missing','n1']),('hire',[''])]:rows.append(invalid(button,args))
save('trial','invalid',rows,{},False,fixture=lambda x:x)

for program in ['dance','party']:
    for seed in range(6):
        rng=random.Random(seed);names=[f'U{i:04}' for i in range(12)]
        lines=[f'arrive {n}' for n in names]
        for _ in range(150):
            a,b=rng.sample(names,2)
            lines.append(f'wave {a} {b}' if program=='dance' else f'{rng.choice(["drink","rest"])} {a}')
        lines += [f'leave {n}' for n in names]
        save(program,f'{program}{seed}',lines,{'U':names})
    names=[f'U{i:04}' for i in range(40)]
    lines=[]
    for _ in range(3):
        lines += [f'arrive {n}' for n in names]
        if program=='dance':
            for i,n in enumerate(names):lines += [f'wave {n} {names[(i+1)%len(names)]}',f'wave {names[(i+1)%len(names)]} {n}']
        else:
            for n in names: lines += [f'drink {n}']*5+[f'rest {n}']*2
        lines += [f'leave {n}' for n in reversed(names)]
    save(program,program+'many',lines,{'U':names},False)

# Many unused relationships must stay implicit, including both arrival orders.
for suffix,reverse in [('patients_first',True),('doctors_first',False)]:
    ps=[f'P{i:04}' for i in range(96)];ds=[f'D{i:04}' for i in range(64)]
    lines=['approve','start']
    groups=([f'screen {p}' for p in ps],[f'hire {d}' for d in ds])
    if not reverse:groups=groups[::-1]
    for group in groups:lines+=group
    save('trial','scale_'+suffix,lines,{'P':ps,'D':ds},False)

(OUT/'catalog.json').write_text(json.dumps(catalog,indent=2)+'\n')
print(f'{len(catalog)} histories, {sum(c["attempts"] for c in catalog)} attempts')
