#!/usr/bin/env python3
"""Write the final table only when every example has measured, validated bytes."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from scoped import ROOT


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    base=ROOT/'build/aot-all'
    cases=[]
    totals={}
    for source in sorted((ROOT/'examples').rglob('*.pomny')):
        out=base/source.stem
        manifest=json.loads((out/'manifest.json').read_text())
        result=json.loads((out/'checks.json').read_text())
        assert result['status']=='PASS',source
        assert result['sourceSha256']==sha(source)==manifest['sourceSha256'],source
        assert result['wasmSha256']==sha(out/'compiled.wasm'),source
        if source.with_suffix('.events').exists():
            assert result['histories']['demo']['independentJudge'],source
        for key in ['aot','engine']:
            assert result['measurements'][key]['eventAndAnswersNs']>0,source
        for phase,check in result['histories'].items():
            subtotal=totals.setdefault(phase,dict(histories=0,attempts=0,accepted=0,refused=0))
            for key in subtotal:subtotal[key]+=check[key]
        cases.append(dict(program=source.stem,mode=manifest['mode'],
                          wasmBytes=(out/'compiled.wasm').stat().st_size,
                          sourceSha256=sha(source),wasmSha256=result['wasmSha256'],
                          benchmarkTrace=result['benchmarkTrace'],
                          measurements=result['measurements']))
    summary=dict(timestamp=datetime.now(timezone.utc).isoformat(),
                 engineWasmBytes=(base/'engine/aotallengine.wasm').stat().st_size,
                 engineWasmSha256=sha(base/'engine/aotallengine.wasm'),
                 validatorSha256=sha(ROOT/'aot/validate_all.js'),stackLimit=250000,
                 totals=totals,examples=cases)
    (base/'final-results.json').write_text(json.dumps(summary,indent=2)+'\n')
    faster_cold=sum(c['measurements']['aot']['coldMs']<c['measurements']['engine']['coldMs'] for c in cases)
    faster_full=sum(c['measurements']['aot']['eventAndAnswersNs']<c['measurements']['engine']['eventAndAnswersNs'] for c in cases)
    method=f'''## Measurements

Measured on macOS 27.0 with the system JavaScriptCore and local Aver 0.40.0-dev.
All runs use stack limit 250,000. The generic interpreter Wasm is
{summary['engineWasmBytes']:,} bytes. Cold time is the median of seven fresh JSC
processes and includes Wasm compile, instantiate, load and begin. File reading,
process launch and source transfer are excluded. Both sides use the reference
engine mode specified above; this is not a timing of default `Web.open`.

Event timings are medians of five warmed rounds over the same prepared input
states and arguments. The runner uses the first legal-play history where present,
otherwise the supplied event file or first judge history. Update time measures
`happen` plus a result consumer. The final column adds answer rendering inside
Wasm. Argument transfer and JavaScript decoding are excluded; returned results
remain observable in a bounded ring. The final measurements ran sequentially
after validation/build jobs finished. Samples and corpus paths are preserved in
`build/aot-all/final-results.json` and each program's `checks.json`.

Direct AOT defers some answer work that the flight engine performs during an
update, so update-only speedups are not end-to-end speedups. The event-plus-answer
column accounts for that work. Cold starts are faster in {faster_cold}/{len(cases)} cases;
event-plus-answer medians are faster in {faster_full}/{len(cases)}. Small timing differences
should not be treated as robust speedups.

In every timing pair, **AOT / engine**. “Yes*” means compiled and checked against
`fly(source, 0)`; default-engine automatic memory landing remains unimplemented.
“Yes” means compiled and checked against the finite-map engine.

| Example | AOT | Wasm bytes | Cold ms | Update µs | Update + answers µs |
|---|---|---:|---:|---:|---:|
'''
    def pair(case,key,scale=1):
        m=case['measurements']
        return f'{m["aot"][key]/scale:,.3f} / {m["engine"][key]/scale:,.3f}'
    rows=[]
    for c in cases:
        yes='Yes*' if c['mode']=='scoped' else 'Yes'
        rows.append(f'| {c["program"]} | {yes} | {c["wasmBytes"]:,} | {pair(c,"coldMs")} | {pair(c,"eventNs",1000)} | {pair(c,"eventAndAnswersNs",1000)} |')
    report=ROOT/'aot/all-report.md'
    report.write_text(report.read_text().split('## Measurements')[0]+method+'\n'.join(rows)+'\n')
    print(f'{len(cases)} exact-hash measured examples; report written to {report}')


if __name__=='__main__':main()
