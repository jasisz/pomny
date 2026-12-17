#!/usr/bin/env python3
"""Offline reproduction of scoped Trial, Dance and Party compilation and checks."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--aver',required=True,help='Local Aver executable with wasm-gc support')
p.add_argument('--jsc',default='/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc')
p.add_argument('--existing',action='store_true',help='Revalidate existing Wasm and native reference traces')
a=p.parse_args()
root=Path(__file__).resolve().parent.parent
os.chdir(root)
base=Path('build/aot-trial');base.mkdir(exist_ok=True)
native=str(base/'witness/target/iteration/scope-witness')
environment=dict(os.environ,CARGO_NET_OFFLINE='true',RUSTC_WRAPPER='')

def run(label,command):
    print(label,flush=True)
    with (base/f'{label}.log').open('w') as log:
        subprocess.run(command,env=environment,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=3600)

if not a.existing:
    for script in ['export_schema.py','make_scope_witness.py']:
        run(script,[sys.executable,'aot/'+script])
    run('witness-emit',[a.aver,'compile','aver/aotscopewitness.av','--module-root','aver','--target','rust','--name','scope-witness','-o',str(base/'witness')])
    run('witness-build',['cargo','build','--offline','--profile','iteration','--manifest-path',str(base/'witness/Cargo.toml'),'--target-dir',str(base/'witness/target'),'-j','1'])
    run('engine-wasm',[a.aver,'compile','aver/aotscopeengine.av','--module-root','aver','--target','wasm-gc','-o',str(base/'engine')])
    run('cases',[sys.executable,'aot/scoped_cases.py'])
    for program in ['trial','dance','party']:
        run(program+'-compile',[sys.executable,'aot/compile_scoped.py',f'examples/{program}.pomny','--out',str(base/program),'--aver',a.aver,'--exporter',native,'--wasm'])
for program in ['trial','dance','party']:
    run(program+'-histories',[sys.executable,'aot/check_scoped.py','--program',program,'--native',native,'--jsc',a.jsc,*(['--existing'] if a.existing else [])])
run('lifecycle-audit',[sys.executable,'aot/audit_scoped.py'])
if not a.existing:
    for program in ['trial','dance','party']:
        run(program+'-verify',[a.aver,'verify',str(base/program/'compiled.av'),'--module-root',str(base/program),'-j','1'])
    run('witness-verify',[a.aver,'verify','aver/aotscopewitness.av','--module-root','aver','-j','1'])
# Keep timed work sequential and after verification.
for program,case in [('trial','demo'),('dance','dance0'),('party','party0')]:
    run(program+'-measurement',[sys.executable,'aot/measure_scoped.py','--program',program,'--case',case,'--jsc',a.jsc])
print('Scoped checks and measurements PASS; see build/aot-trial.')
