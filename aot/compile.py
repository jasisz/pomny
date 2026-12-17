#!/usr/bin/env python3
"""One offline compiler entry for Pomny sources: Aver module and Wasm.

Selection uses language IR and bounded finite derivation, never source filenames.
Use --exporter for a prebuilt native front end. Without it, Aver runs the same
exporters directly. Existing spike scripts remain compatible.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from scoped import ROOT, build as flight_build
from mapped import build as map_build


def run(command, log):
    with log.open('w') as stream:
        result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT,timeout=3500)
    if result.returncode:
        raise ValueError(log.read_text().strip() or f'command exited {result.returncode}')


def compile_source(source, out, aver, exporter=None, mode='auto', wasm=True):
    source=source.resolve();out=out.resolve();out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=out.name+'-compile-',dir=out.parent) as temp:
        stage=Path(temp)
        def export(kind,limit=6000):
            target=stage/(kind+'.json')
            if exporter:
                cmd=[str(exporter.resolve()),kind,str(source),str(target)]
                if kind=='map':cmd.append(str(limit))
            else:
                script='aotmapexport.av' if kind=='map' else 'aotscopeexport.av'
                cmd=[aver,'run',str(ROOT/'aver'/script),'--module-root',str(ROOT/'aver'),'--',str(source),str(target)]
                if kind=='map':cmd.append(str(limit))
            run(cmd,stage/(kind+'-export.log'))
            return json.loads(target.read_text())
        flight=None; flight_error='';map_error=''
        if mode!='mapped':
            try: flight=export('flight')
            except ValueError as e: flight_error=str(e)
        if mode=='scoped' and flight is None:
            raise ValueError('direct lowering: '+flight_error)
        model=None
        if mode=='mapped' or flight is None:
            model=export('map',200000)
        elif mode=='auto':
            # Use the same event-sensitive budget as Web's public opening policy.
            n=len(flight['buttons']);limit=6000 if n<=20 else max(500,120000//n)
            pages=[flight['shared']]+[v['page'] for v in flight['views']]
            # Recursive graphs are compiled directly; enumerating their fact
            # assignments buys nothing and can make build time exponential.
            def recursive(w, stack=(), lines=()):
                if not isinstance(w,list) or not w:return False
                if w[0]=='Fix':return recursive(['Line',w[1]],(),w[2])
                if w[0]=='Line':return w[1] in stack or recursive(lines[w[1]],(*stack,w[1]),lines)
                return any(recursive(x,stack,lines) for x in w[1:] if isinstance(x,list))
            cyclic=any(recursive(a['needs']) for p in pages for a in p['acts']) or any(recursive(q['word']) for p in pages for q in p['selectors'])
            if not cyclic:
                try:model=export('map',limit)
                except ValueError as e:
                    map_error=str(e)
                    if 'too many for this version' not in map_error:raise
        if model is not None:
            map_build(model,stage);selected='mapped';ir=stage/'map.json'
        else:
            if flight is None:raise ValueError(flight_error)
            try:
                flight_build(flight,stage);selected='scoped';ir=stage/'flight.json'
            except (AssertionError,ValueError) as direct_error:
                if mode=='scoped':raise ValueError('direct lowering: '+str(direct_error))
                # Apart and closed object templates can require a larger finite
                # map than the automatic opening budget. The main engine also
                # falls back to its 200000-situation limit in this case.
                try:model=export('map',200000)
                except ValueError as finite_error:
                    raise ValueError(f'finite derivation: {finite_error}; direct lowering: {direct_error}') from finite_error
                map_build(model,stage);selected='mapped';ir=stage/'map.json'
        shutil.copyfile(source,stage/'source.pomny')
        shutil.copyfile(ir,stage/'ir.json')
        meta=json.loads((stage/'manifest.json').read_text())
        meta.update(sourceSha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                    irSha256=hashlib.sha256(ir.read_bytes()).hexdigest(),
                    reference='Company.open(source, 200000)' if selected=='mapped' else 'Company.fly(source, 0)',
                    selection={'flightDiagnostic':flight_error,'mapDiagnostic':map_error})
        inputs=sorted((ROOT/'aot').glob('*.py'))+sorted((ROOT/'aver').glob('*.av'))
        digest=hashlib.sha256()
        for path in inputs:
            digest.update(str(path.relative_to(ROOT)).encode()+b'\0'+path.read_bytes()+b'\0')
        meta['compilerInputsSha256']=digest.hexdigest()
        meta['defaultEngineMemory']='same finite map' if selected=='mapped' else 'automatic landing is not reproduced; reference uses fly(source, 0)'
        if wasm:
            run([aver,'compile',str(stage/'compiled.av'),'--module-root',str(stage),'--target','wasm-gc','-o',str(stage)],stage/'wasm.log')
            meta['wasmBytes']=(stage/'compiled.wasm').stat().st_size
        meta['averBytes']=(stage/'compiled.av').stat().st_size
        (stage/'manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
        out.mkdir(parents=True,exist_ok=True)
        for path in stage.iterdir():
            if path.is_file():shutil.copyfile(path,out/path.name)
        return meta


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('--out',required=True,type=Path)
    p.add_argument('--aver',default=os.environ.get('AVER','aver'))
    p.add_argument('--exporter',type=Path)
    p.add_argument('--mode',choices=['auto','mapped','scoped'],default='auto')
    p.add_argument('--aver-only',action='store_true')
    a=p.parse_args()
    try:
        meta=compile_source(a.source,a.out,a.aver,a.exporter,a.mode,not a.aver_only)
        print(f'AOT {meta["mode"]}: {a.out}/compiled.av'+(' + compiled.wasm' if not a.aver_only else ''))
        if meta['mode']=='scoped':
            print('Memory reference: Company.fly(source, 0); Web.open automatic landing is not reproduced.')
    except (ValueError, AssertionError, OSError, RecursionError, subprocess.TimeoutExpired) as e:
        print('AOT refused: '+str(e),file=sys.stderr);return 1
    return 0


if __name__=='__main__':sys.exit(main())
