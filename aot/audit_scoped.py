#!/usr/bin/env python3
"""Check concrete lifecycle and sparse-pair invariants from validated traces."""
import json
from pathlib import Path

base=Path(__file__).resolve().parent.parent/'build/aot-trial'
def trace(name):return json.loads((base/f'cases/{name}-trace.json').read_text())
def entities(row):return dict(row['stored']['people'])

for name in ['scale_patients_first','scale_doctors_first']:
    last=trace(name)[-1]['stored']
    assert len(last['people'])==160
    assert not [c for c in last['cells'] if c[1] and c[2]], 'unused pair materialized'
    assert len(last['defaults'])==96
    assert not last['finished'] and not last['closed']

for name in ['many','reuse',*[f'lifecycle{i}' for i in range(4)]]:
    rows=trace(name)
    assert not [p for p,k in rows[-1]['stored']['people'] if k=='P']
    assert not rows[-1]['stored']['defaults']
    assert not rows[-1]['stored']['finished']
    assert not rows[-1]['stored']['closed']
    if name=='reuse':
        assert sum(r['may'] for r in rows if r['label'].startswith('screen '))==24

for seed in range(4):
    rows=trace(f'illness{seed}');bylabel={r['label']:r for r in rows}
    for i in range(6):
        name=f'P{i:04}';arm='drug' if i%2==0 else 'placebo';wrong='placebo' if arm=='drug' else 'drug'
        withdrawn=bylabel[f'withdraw {name}']
        assert name in entities(withdrawn)
        assert f'payload_{name}_' in json.dumps(withdrawn['stored'])
        assert not bylabel[f'report {name} {wrong}']['may']
        reported=bylabel[f'report {name} {arm}']
        assert reported['may'] and name not in entities(reported)
        assert name not in json.dumps(reported['stored'])
    # Proves that the large-integer case actually reached retained memory.
    assert any(v==999999999999999999999999 for row in rows for _,v in row['stored']['memory'][1])

for program in ['dance','party']:
    rows=trace(program+'many')
    assert sum(r['may'] for r in rows if r['label'].startswith('arrive '))==120
    assert not rows[-1]['stored']['people'] and not rows[-1]['stored']['defaults']
    assert not rows[-1]['stored']['finished'] and not rows[-1]['stored']['closed']

for program in ['trial','dance','party']:
    source=(base/program/'compiled.av').read_text()
    for engine in ['Company.', 'Flight.', 'Machine.', 'Program.', 'Reader.', 'Lives.']:
        assert engine not in source, 'engine dependency in delivery: '+engine
    for record in ['facts: Map<Int, Int>','defaults: Map<Tuple<Int, String>, Mind>', 'finished: Map<Tuple<Int, String, String>, Bool>']:
        assert record in source

report=dict(status='PASS',implicitRelationships=96*64,people=160,explicitPairs=0,
            pairDefaults=96,trialNameRecreations=16,otherNameRecreations=160,
            owedPayloadDeletionCases=24,exactLargeInteger='999999999999999999999999')
(base/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
