// Exhaustive one-part Boolean correspondence through the unified public API.
// Every state is reached from begin; no unchecked state-construction backdoor.
const [dir,referencePath]=arguments;
const ref=JSON.parse(read(referencePath)),meta=JSON.parse(read(dir+'/manifest.json'));
function assert(ok,msg){if(!ok)throw Error(msg);}
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function dec(b){let s='';for(const n of b)s+=String.fromCharCode(n);return decodeURIComponent(escape(s));}
try {
    assert(ref.parts.length===1,'one part required');
    assert(equal(meta.events,ref.events),'event ordering differs');
    const x=new WebAssembly.Instance(new WebAssembly.Module(read(dir+'/compiled.wasm','binary')),{}).exports;
    const get=s=>{const n=x.__rt_string_to_lm(s);return dec(new Uint8Array(x.memory.buffer,0,n));};
    const events=ref.events.map((_,i)=>x.__rt_aint_from_i64(BigInt(i)));
    const table=x.load(),args=x.argsEmpty(),start=x.begin(table);
    function at(state) {
        const now=JSON.parse(get(x.stored(state)));
        assert(now.memory.length===1,'memory parts');
        const m=now.memory[0];
        assert(equal([m.numbers,m.texts,m.things,m.made,now.cells,now.people,now.made,now.tally,now.defaults,now.finished,now.closed],[[],[],[],0,[],[],0,[],[],[],[]]),'extra retained memory');
        return m.at;
    }
    assert(at(start)===ref.start[0],'initial state');
    assert(equal(JSON.parse(get(x.render(table,start))),ref.startAnswers),'initial answers');
    const rows=ref.parts[0],states=new Map([[at(start),start]]),todo=[at(start)];let attempts=0;
    for(let i=0;i<todo.length;i++) {
        const id=todo[i],state=states.get(id),row=rows[id];
        assert(equal(JSON.parse(get(x.render(table,state))),row.answers),'answers '+id);
        for(let event=0;event<events.length;event++) {
            const [may,target]=row.attempts[event];
            assert(Boolean(x.may(table,state,events[event],args))===may,`permission ${id}/${event}`);
            const next=x.happen(table,state,events[event],args);
            assert(at(next)===target,`target ${id}/${event}`);
            assert(equal(JSON.parse(get(x.render(table,next))),rows[target].answers),`successor answers ${id}/${event}`);
            if(!states.has(target)){states.set(target,next);todo.push(target);}
            attempts++;
        }
    }
    assert(states.size===rows.length,'unreached reference rows');
    print(JSON.stringify({status:'PASS',states:states.size,attempts}));
} catch(e){print(JSON.stringify({status:'FAIL',message:String(e),stack:e.stack}));quit(1);}
