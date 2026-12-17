#!/usr/bin/env python3
"""Compile an unchanged Pomny source through scope IR to Aver and optional Wasm.

No network operations. Use a prebuilt native --exporter for faster expansion;
otherwise the local Aver interpreter runs the compile-time exporter.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from scoped import build

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('source',type=Path)
p.add_argument('--out',required=True,type=Path)
p.add_argument('--aver',default='aver')
p.add_argument('--exporter',type=Path)
p.add_argument('--wasm',action='store_true')
a=p.parse_args()
root=Path(__file__).resolve().parent.parent
source=a.source.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
ir=out/'ir.json'
command=([str(a.exporter.resolve()),'export',str(source),str(ir)] if a.exporter else
         [a.aver,'run',str(root/'aver/aotscopeexport.av'),'--module-root',str(root/'aver'),'--',str(source),str(ir)])
subprocess.run(command,check=True,timeout=3600)
build(json.loads(ir.read_text()),out)
shutil.copyfile(source,out/'source.pomny')
meta=json.loads((out/'manifest.json').read_text())
meta['sourceSha256']=hashlib.sha256(source.read_bytes()).hexdigest()
meta['irSha256']=hashlib.sha256(ir.read_bytes()).hexdigest()
(out/'manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
if a.wasm:
    subprocess.run([a.aver,'compile',str(out/'compiled.av'),'--module-root',str(out),'--target','wasm-gc','-o',str(out)],check=True,timeout=3600)
print(out/'compiled.av')
