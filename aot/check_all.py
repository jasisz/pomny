#!/usr/bin/env python3
"""Reproducible all-example histories, small-stack checks and paired measurements.

Run one program at a time; successful phases and histories are durable. Every
child has a 3500-second timeout. Inputs and compilers are local; no networking.
"""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
from scoped import ROOT


def run(cmd,log):
    with log.open('w') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=3500)
    text=log.read_text()
    if r.returncode:raise RuntimeError(' '.join(cmd[:2])+': '+text[-6000:])
    return text


def record(message):
    print(message,flush=True)
    with (ROOT/'build/aot-trial/PROGRESS.md').open('a') as f:f.write('\n'+message+'\n')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('program',nargs='*')
    p.add_argument('--base',type=Path,default=ROOT/'build/aot-all')
    p.add_argument('--sources',type=Path,default=ROOT/'examples')
    p.add_argument('--native',type=Path,default=ROOT/'build/aot-all/exporter/target/iteration/all-witness')
    p.add_argument('--jsc',default='/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc')
    p.add_argument('--histories',type=int,default=32)
    p.add_argument('--long-histories',type=int,default=8)
    p.add_argument('--long-steps',type=int,default=100)
    p.add_argument('--existing',action='store_true')
    p.add_argument('--measure',action='store_true')
    p.add_argument('--measure-only',action='store_true',help='time already validated artifacts; requires matching PASS hashes')
    p.add_argument('--demos-only',action='store_true')
    a=p.parse_args()
    a.measure=a.measure or a.measure_only
    sources=[a.sources/(name+'.pomny') for name in a.program] if a.program else sorted(a.sources.glob('*.pomny'))
    for source in sources:
        out=a.base/source.stem;meta=json.loads((out/'manifest.json').read_text());traces=out/'traces';traces.mkdir(exist_ok=True)
        statefile=out/'checks.json'
        state={'sourceSha256':hashlib.sha256(source.read_bytes()).hexdigest(),'wasmSha256':hashlib.sha256((out/'compiled.wasm').read_bytes()).hexdigest(),'histories':{}}
        if a.measure_only:
            previous=json.loads(statefile.read_text())
            if previous.get('status')!='PASS' or any(previous.get(k)!=state[k] for k in ['sourceSha256','wasmSha256']):
                raise ValueError(f'{source.stem}: measurement requires a PASS for these exact source/Wasm hashes')
            state=previous
        def persist():statefile.write_text(json.dumps(state,indent=2)+'\n')
        def trace(label,cmd,judge=False):
            path=traces/(label+'.json')
            if not (a.existing and path.exists()):run([str(a.native),*cmd,str(path)] if cmd[0] in ('events','judge-events') else [str(a.native),*cmd[:3],str(path),*cmd[3:]],traces/(label+'-reference.log'))
            return path
        def validate(paths,label,mode='check',engine=False):
            listing=traces/(label+'.list');listing.write_text('\n'.join(str(x.resolve()) for x in paths)+'\n')
            cmd=[a.jsc,'--maxPerThreadStackUsage=250000',str(ROOT/'aot/validate_all.js'),'--',str(out),str(listing),mode]
            if engine:cmd.append(str(a.base/'engine/aotallengine.wasm'))
            text=run(cmd,out/(label+('-engine' if engine else '')+'-wasm.log'))
            return json.loads(text.strip().splitlines()[-1])
        paths=[];judgepaths=[]
        try:
            demo=source.with_suffix('.events')
            if demo.exists() and not a.measure_only:
                path=trace('demo-judge',['judge-events',str(source),meta['mode'],str(demo)])
                result=validate([path],'demo');result['independentJudge']=True;state['histories']['demo']=result;paths.append(path);persist()
                record(f'{source.stem}/demo PASS: {result["attempts"]} attempts, {result["accepted"]} accepted, exact memory/answers/refusals, JSC stack 250000.')
            if not a.demos_only and not a.measure_only:
                ir=json.loads((out/'ir.json').read_text())
                apart=ir['page']['apart'] if meta['mode']=='mapped' else ir['shared']['apart']
                steps=7 if apart else 20
                for i in range(a.histories):
                    path=trace('judge'+str(i),['random',str(source),meta['mode'],str(17+i*104729),str(steps)],True)
                    judgepaths.append(path)
                result=validate(judgepaths,'judge');state['histories']['judge']=result;paths.extend(judgepaths);persist()
                record(f'{source.stem}/Judge PASS: {result["histories"]} histories, {result["attempts"]} attempts, {result["accepted"]} accepted, exact AOT-to-engine state and independent Judge permissions/answers, JSC stack 250000.')
                longpaths=[]
                for i in range(a.long_histories):
                    longpaths.append(trace('long'+str(i),['history',str(source),meta['mode'],str(1237+i*131071),str(a.long_steps)]))
                if longpaths:
                    result=validate(longpaths,'long');state['histories']['long']=result;paths.extend(longpaths);persist()
                    record(f'{source.stem}/long PASS: {result["histories"]} histories, {result["attempts"]} attempts, {result["accepted"]} accepted, exact engine comparison, JSC stack 250000.')
            if a.measure:
                # Timed event corpus is the same for the AOT and the interpreter.
                corpus=[next(p for p in [traces/'legal0.json',traces/'demo-judge.json',traces/'demo.json',traces/'judge0.json'] if p.exists())]
                measures={}
                for engine in [False,True]:
                    key='engine' if engine else 'aot'
                    cold=[]
                    for i in range(7):
                        cmd=[a.jsc,'--maxPerThreadStackUsage=250000',str(ROOT/'aot/validate_all.js'),'--',str(out),'-','cold']
                        if engine:cmd.append(str(a.base/'engine/aotallengine.wasm'))
                        r=json.loads(run(cmd,out/(key+f'-cold{i}.log')).strip().splitlines()[-1]);cold.append(r['cold']['totalMs'])
                    bench=validate(corpus,'bench','bench',engine)
                    measures[key]={'coldMs':statistics.median(cold),'coldSamples':cold,'eventNs':bench.get('eventNs'),'eventAndAnswersNs':bench.get('eventAndAnswersNs'),'benchmark':bench}
                state['benchmarkTrace']=str(corpus[0]);state['measurements']=measures;persist()
                record(f'{source.stem}/measure COMPLETE: cold AOT/engine {measures["aot"]["coldMs"]:.3f}/{measures["engine"]["coldMs"]:.3f} ms; events {measures["aot"]["eventNs"]/1000:.3f}/{measures["engine"]["eventNs"]/1000:.3f} us; events+answers {measures["aot"]["eventAndAnswersNs"]/1000:.3f}/{measures["engine"]["eventAndAnswersNs"]/1000:.3f} us.')
            state['status']='PASS';persist()
        except Exception as e:
            state['status']='FAIL';state['error']=str(e);persist();record(source.stem+'/FAIL: '+str(e)[-2000:]);return 1
    return 0


if __name__=='__main__':sys.exit(main())
