// jsc --maxPerThreadStackUsage=250000 aot/validate_all.js -- OUT TRACE [check|cold|bench] [ENGINE.wasm]
const [dir, tracePath, mode='check', enginePath] = arguments;
const time=()=>preciseTime()*1000;
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function assert(ok,msg) {if(!ok)throw Error(msg);}
function exact(text) {
    return JSON.parse(text.replace(/"(?:\\[\s\S]|[^"\\])*"|(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)/g,(token,n)=>n===undefined?token:JSON.stringify(n)));
}
function enc(s){return Uint8Array.from(unescape(encodeURIComponent(s)),c=>c.charCodeAt(0));}
function dec(b){let s='';for(const n of b)s+=String.fromCharCode(n);return decodeURIComponent(escape(s));}
try {
    const meta=JSON.parse(read(dir+'/manifest.json'));
    const bytes=read(enginePath||dir+'/compiled.wasm','binary');
    const t0=time(),module=new WebAssembly.Module(bytes),t1=time();
    assert(WebAssembly.Module.imports(module).length===0,'host imports');
    const x=new WebAssembly.Instance(module,{}).exports,t2=time();
    const integer=n=>x.__rt_aint_from_i64(BigInt(n));
    const number=n=>Number(x.__rt_aint_to_i64_checked(n));
    const put=s=>{const b=enc(s);if(b.length>x.memory.buffer.byteLength)x.__rt_memory_grow(Math.ceil((b.length-x.memory.buffer.byteLength)/65536));new Uint8Array(x.memory.buffer).set(b);return x.__rt_string_from_lm(b.length);};
    const get=s=>{const n=x.__rt_string_to_lm(s);return dec(new Uint8Array(x.memory.buffer,0,n));};
    const args=ss=>{let v=x.argsEmpty();for(let i=ss.length-1;i>=0;i--)v=x.argPush(put(ss[i]),v);return v;};
    const src=enginePath?put(read(dir+'/source.pomny')):null,kind=enginePath?put(meta.mode):null;
    const tOpen=time(),tables=enginePath?x.load(src,kind):x.load(),initial=x.begin(tables),t3=time();
    const cold={compileMs:t1-t0,instantiateMs:t2-t1,loadAndBeginMs:t3-tOpen,totalMs:(t1-t0)+(t2-t1)+(t3-tOpen)};
    if(mode==='cold') {
        print(JSON.stringify({status:'PASS',cold}));
    } else {
        const traces=tracePath.endsWith('.list')?read(tracePath).trim().split('\n'):[tracePath];
        let accepted=0,refused=0,attempts=0;
        const states=[],events=[],values=[];
        const tStart=time();
        for(const path of traces) {
            const trace=exact(read(path));let state=initial;
            for(let i=0;i<trace.length;i++) {
                const row=trace[i];
                if(i) {
                    const e=integer(row.event),a=args(row.args),permission=Boolean(x.may(tables,state,e,a));
                    assert(permission===row.may,`permission ${path}:${i} ${row.label}`);
                    const why=get(x.whyNot(tables,state,e,a));
                    assert(why===row.why,`refusal ${path}:${i}: ${why} != ${row.why}`);
                    if(states.length<2048){states.push(state);events.push(e);values.push(a);}
                    state=x.happen(tables,state,e,a);attempts++;
                    if(permission)accepted++;else refused++;
                }
                const memory=exact(get(x.stored(state))),answers=JSON.parse(get(x.render(tables,state)));
                assert(equal(memory,row.stored),`memory ${path}:${i} ${row.label}\nactual ${JSON.stringify(memory)}\nexpected ${JSON.stringify(row.stored)}`);
                assert(equal(answers,row.answers),`answers ${path}:${i} ${row.label}\nactual ${JSON.stringify(answers)}\nexpected ${JSON.stringify(row.answers)}`);
            }
        }
        const result={status:'PASS',histories:traces.length,attempts,accepted,refused,validationMs:time()-tStart,cold};
        if(mode==='bench'&&states.length) {
            const ring=new Array(64);let sink=0;
            function bench(n,full){const t=time();for(let i=0;i<n;i++){const j=i%states.length;const s=x.happen(tables,states[j],events[j],values[j]);ring[i%64]=full?x.render(tables,s):s;sink+=number(x.stat(s));}return (time()-t)*1e6/n;}
            function measure(full){
                const warm=bench(100,full);
                const n=Math.max(100,Math.min(20000,Math.floor(150000000/warm)));
                bench(n,full);const samples=[];for(let i=0;i<5;i++)samples.push(bench(n,full));
                return {medianNs:samples.slice().sort((a,b)=>a-b)[2],samples,callsPerRound:n};
            }
            const update=measure(false),full=measure(true);
            result.eventNs=update.medianNs;result.samples=update.samples;result.callsPerRound=update.callsPerRound;
            result.eventAndAnswersNs=full.medianNs;result.fullSamples=full.samples;result.fullCallsPerRound=full.callsPerRound;result.sink=sink;
        }
        print(JSON.stringify(result));
    }
} catch(e) {print(JSON.stringify({status:'FAIL',message:String(e),stack:e.stack}));quit(1);}
