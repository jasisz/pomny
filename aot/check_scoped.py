#!/usr/bin/env python3
"""Run reference histories and check actual scoped Wasm under the small stack."""
import argparse
import json
from pathlib import Path
import subprocess
import time

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--program',default='trial')
p.add_argument('--native',default='build/aot-trial/witness/target/iteration/scope-witness')
p.add_argument('--jsc',default='/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc')
p.add_argument('--case')
p.add_argument('--existing',action='store_true')
a=p.parse_args()
root=Path(__file__).resolve().parent.parent
out=root/'build/aot-trial';cases=out/'cases'
reportpath=out/f'{a.program}-checks.json'
reports=json.loads(reportpath.read_text()) if reportpath.exists() else []
for case in json.loads((cases/'catalog.json').read_text()):
    if case['program']!=a.program or (a.case and case['name']!=a.case):continue
    name=case['name'];trace=cases/f'{name}-trace.json'
    print(name,flush=True)
    started=time.perf_counter()
    if not a.existing:
        with (cases/f'{name}-reference.log').open('w') as log:
            subprocess.run([a.native,'trace',f'examples/{a.program}.pomny',str(cases/f'{name}.tsv'),str(cases/f'{name}.cast') if case['judge'] else '-',str(trace)],cwd=root,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=3600)
    refseconds=None if a.existing else time.perf_counter()-started
    data=json.loads(trace.read_text());assert len(data)==case['attempts']+1
    for row in data:
        assert row['stored']['memory'] is not None, 'engine landed unexpectedly'
    result=subprocess.run([a.jsc,'--maxPerThreadStackUsage=250000','aot/validate_scoped.js','--',str(out/a.program),str(trace)],cwd=root,capture_output=True,text=True,check=True,timeout=3600)
    (cases/f'{name}-wasm.log').write_text(result.stdout+result.stderr)
    report=json.loads(result.stdout);assert report['status']=='PASS',report
    report.update(name=name,judge=case['judge'],referenceSeconds=refseconds,traceReused=a.existing)
    reports=[r for r in reports if r['name']!=name]+[report]
    (out/f'{a.program}-checks.json').write_text(json.dumps(reports,indent=2)+'\n')
    with (out/'PROGRESS.md').open('a') as log:log.write(f"\n{a.program}/{name} PASS: {report['attempts']} attempts; accepted {report['accepted']}, refused {report['refused']}; max entities {report['maxPeople']}, explicit pairs {report['maxPairs']}, defaults {report['maxDefaults']}; judge {case['judge']}.\n")
print(json.dumps(dict(status='PASS',histories=len(reports),attempts=sum(r['attempts'] for r in reports))))
