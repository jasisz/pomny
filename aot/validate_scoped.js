// jsc --maxPerThreadStackUsage=250000 aot/validate_scoped.js -- OUT TRACE [cold|bench]
const [dir, tracePath, mode] = arguments;
const time = () => preciseTime() * 1000;
const equal = (a,b) => JSON.stringify(a) === JSON.stringify(b);
function assert(ok, message) { if (!ok) throw Error(message); }
function enc(s) { return Uint8Array.from(unescape(encodeURIComponent(s)), c => c.charCodeAt(0)); }
function dec(b) { let s=''; for (const n of b) s+=String.fromCharCode(n); return decodeURIComponent(escape(s)); }
// Store integers as decimal strings before JSON.parse can round them. Quoted
// text is one whole token, so digits and escapes inside payloads stay untouched.
function exact(text) {
    return JSON.parse(text.replace(/"(?:\\[\s\S]|[^"\\])*"|(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)/g, (token, n) => {
        if (n === undefined) return token;
        assert(/^-?\d+$/.test(n), 'non-integer in reference state');
        return JSON.stringify(n);
    }));
}
assert(equal(exact('[999999999999999999999999,-7,"text 123 \\"x\\""]'), ['999999999999999999999999','-7','text 123 "x"']), 'lossless JSON check');
try {
    const bytes=read(dir+'/compiled.wasm','binary');
    const t0=time(), module=new WebAssembly.Module(bytes), t1=time();
    assert(WebAssembly.Module.imports(module).length===0,'host imports');
    const x=new WebAssembly.Instance(module,{}).exports,t2=time();
    const integer=n=>x.__rt_aint_from_i64(BigInt(n));
    const number=n=>Number(x.__rt_aint_to_i64_checked(n));
    const put=s=>{const b=enc(s); if(b.length>x.memory.buffer.byteLength)x.__rt_memory_grow(Math.ceil((b.length-x.memory.buffer.byteLength)/65536));new Uint8Array(x.memory.buffer).set(b);return x.__rt_string_from_lm(b.length);};
    const get=s=>{const n=x.__rt_string_to_lm(s);return dec(new Uint8Array(x.memory.buffer,0,n));};
    const args=ss=>{let v=x.argsEmpty();for(let i=ss.length-1;i>=0;i--)v=x.argPush(put(ss[i]),v);return v;};
    const engine=dir.endsWith('/engine');
    const source=engine?put(read(dir+'/source.pomny')):null;
    const tOpen=time(), tables=engine?x.load(source):x.load(), initial=x.begin(tables), t3=time();
    const cold={compileMs:t1-t0,instantiateMs:t2-t1,loadAndBeginMs:t3-tOpen,totalMs:(t1-t0)+(t2-t1)+(t3-tOpen)};
    const kept=s=>exact(get(x.stored(s)));
    const answers=s=>JSON.parse(get(x.render(tables,s)));
    if(mode==='cold') {
        assert(number(x.stat(initial))===0,'cold start contains entities');
        print(JSON.stringify({status:'PASS',cold}));
    } else {
        const trace=exact(read(tracePath));
        let state=initial, accepted=0, refused=0, maxPeople=0, maxPairs=0,maxDefaults=0;
        const states=[],events=[],values=[],permissions=[];
        const start=time();
        for(let i=0;i<trace.length;i++) {
            const row=trace[i];
            if(i) {
                const e=integer(row.event),a=args(row.args);
                const permission=Boolean(x.may(tables,state,e,a));
                assert(permission===row.may,`permission ${i} ${row.label}`);
                const why=get(x.whyNot(tables,state,e,a));
                assert(why===row.why,`refusal ${i} ${row.label}: ${why} != ${row.why}`);
                if(states.length<2048) {states.push(state);events.push(e);values.push(a);permissions.push(permission);}
                state=x.happen(tables,state,e,a);
                if(permission) accepted++;else refused++;
            }
            const memory=kept(state),said=answers(state);
            assert(equal(memory,row.stored),`memory ${i} ${row.label}\nactual ${JSON.stringify(memory)}\nexpected ${JSON.stringify(row.stored)}`);
            assert(equal(said,row.answers),`answers ${i} ${row.label}\nactual ${JSON.stringify(said)}\nexpected ${JSON.stringify(row.answers)}`);
            maxPeople=Math.max(maxPeople,memory.people.length);
            maxPairs=Math.max(maxPairs,number(x.pairs(tables,state)));
            maxDefaults=Math.max(maxDefaults,memory.defaults.length);
        }
        const result={status:'PASS',attempts:trace.length-1,accepted,refused,maxPeople,maxPairs,maxDefaults,validationMs:time()-start,cold};
        if(mode==='bench') {
            const ring=new Array(64);
            let sink=0;
            function bench(indices,n) {
                const t=time();
                for(let i=0;i<n;i++) {
                    const j=indices[i%indices.length];
                    const s=x.happen(tables,states[j],events[j],values[j]);
                    ring[i%64]=s; sink+=number(x.stat(s));
                }
                return (time()-t)*1e6/n;
            }
            const groups={mixed:permissions.map((_,i)=>i),accepted:permissions.flatMap((p,i)=>p?[i]:[]),refused:permissions.flatMap((p,i)=>!p?[i]:[])};
            result.eventNs={};result.samples={};
            for(const name of Object.keys(groups)) {
                const indices=groups[name];if(!indices.length)continue;
                bench(indices,engine?100:1000);
                const ns=[];for(let r=0;r<5;r++)ns.push(bench(indices,engine?300:3000));
                result.samples[name]=ns;result.eventNs[name]=ns.slice().sort((a,b)=>a-b)[2];
            }
            result.sink=sink;
        }
        print(JSON.stringify(result));
    }
} catch(e) {print(JSON.stringify({status:'FAIL',message:String(e),stack:e.stack}));quit(1);}
