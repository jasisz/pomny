#!/usr/bin/env python3
"""Measure fresh-process cold start and equivalent AOT/engine event calls."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import statistics
import subprocess

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--program',default='trial')
p.add_argument('--case',default='demo')
p.add_argument('--jsc',default='/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc')
a=p.parse_args()
root=Path(__file__).resolve().parent.parent
base=root/'build/aot-trial';out=base/a.program
engine=out/'engine';engine.mkdir(exist_ok=True)
shutil.copyfile(base/'engine/aotscopeengine.wasm',engine/'compiled.wasm')
shutil.copyfile(root/f'examples/{a.program}.pomny',engine/'source.pomny')
trace=base/f'cases/{a.case}-trace.json'

def run(path,mode):
    r=subprocess.run([a.jsc,'--maxPerThreadStackUsage=250000',str(root/'aot/validate_scoped.js'),'--',str(path),str(trace),mode],capture_output=True,text=True,check=True,timeout=3600)
    data=json.loads(r.stdout);assert data['status']=='PASS',r.stdout
    return data

report={}
for name,path in [('aot',out),('engine',engine)]:
    print(name,flush=True)
    report[name]=run(path,'bench')
    report[name]['coldSamples']=[run(path,'cold')['cold'] for _ in range(7)]
    report[name]['coldMedianMs']=statistics.median(c['totalMs'] for c in report[name]['coldSamples'])
report['artifacts']={name:{'bytes':(out/name).stat().st_size,'sha256':hashlib.sha256((out/name).read_bytes()).hexdigest()}
                     for name in ['compiled.av','compiled.wasm','aotstore.av','aottables.av','numeric.av','memoryjson.av']}
report['stackBytes']=250000
report['case']=a.case
(base/f'{a.program}-measure.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({name:dict(coldMs=r['coldMedianMs'],eventNs=r['eventNs']) for name,r in report.items() if name in ('aot','engine')},indent=2))
